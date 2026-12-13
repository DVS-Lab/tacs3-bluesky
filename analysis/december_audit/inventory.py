"""One row per tracked source occurrence. Never join by numeric participant suffix."""
import re
import hashlib
import subprocess
from pathlib import Path
from collections import Counter
import pandas as pd
from common import ROOT, BASE, OUT, git, load, write_json, VISIT


def parse(path):
    p=Path(path)
    s=p.stem
    ext=p.suffix.lower()
    kind={'.easy':'eeg','.info':'device_record','.neprot':'protocol','.exe':'executable'}.get(ext,'other')
    if re.search(r'_task-(?:bandit|sst)_',s,re.I) and ext in {'.csv','.tsv'}:
        kind='behavior'
    elif s.lower().endswith('_impval'):
        kind='standalone_impedance'
    elif s.lower().endswith('_imp'):
        kind='continuous_impedance'
    elif path.startswith('stimulation/calculated-theta-beta/') or 'theta-beta' in s.lower() or 'frequency-estimation/' in path or 'batch_theta_beta' in s:
        kind='frequency_report'
    elif 'redcap_upload' in s:
        kind='upload_receipt'
    elif 'bonus' in s.lower() and ext=='.txt':
        kind='bonus'
    match=re.match(r'(\d{14})_([^_]+)(?:_(.*))?$',s)
    date=subject=session=run=task=phase=''
    if match:
        date='-'.join([match[1][:4],match[1][4:6],match[1][6:8]])
        who=re.fullmatch(r'(.+?)-(\d+)',match[2])
        subject,session=who.groups() if who else (match[2],'')
        step=match[3] or ''
        named=re.match(r'(SST|Bandit)(?:_(pre|post)-stim|-(\d+))',step,re.I)
        if named:
            task=named[1].lower()
            phase=named[2].lower() if named[2] else 'numbered'
            run=named[3] or ''
    else:
        for pattern in [r'(.+?)_visit(\d+)_(SST|bandit)_run(\d+)',r'(?:sub-)?(.+?)-(\d+)_pre-stim_theta-beta',
                        r'sub-([^_]+)_ses-(\d+)(?:_run-(\d+))?',r'sub-([^_]+)-(\d+)_task-']:
            m=re.match(pattern,s,re.I)
            if m:
                subject,session=m[1],m[2]
                if len(m.groups())==4:
                    task,run,phase=m[3].lower(),m[4],'numbered'
                elif len(m.groups())==3:
                    run=m[3] or ''
                break
        m=re.search(r'(\d{4}-\d\d-\d\d)',s)
        if m: date=m[1]
    if session: session=str(int(session))
    if 'pilot' in path.lower():
        cohort='pilot_archive'
    elif re.fullmatch(r'[GR]?1\d{4}',subject):
        cohort='candidate'
    else:
        cohort='unclassified'
    return dict(kind=kind,participant=subject,session=session,collection_date=date,task=task,
                phase=phase,run=run,source_context=cohort)


def stream_blobs(entries):
    with subprocess.Popen(['git','cat-file','--batch'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        for path,oid in entries:
            proc.stdin.write((oid+'\n').encode())
            proc.stdin.flush()
            header=proc.stdout.readline().split()
            if len(header)!=3 or header[0].decode()!=oid or header[1]!=b'blob':
                raise ValueError('Unexpected git object')
            data=proc.stdout.read(int(header[2]))
            if proc.stdout.read(1)!=b'\n':
                raise ValueError('Incomplete git object')
            yield path,oid,data
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('Could not read source snapshot')


def snapshot():
    indexed=[]
    for entry in git('ls-tree','-r','-z',BASE).decode().split('\0')[:-1]:
        header,path=entry.split('\t',1)
        if path.startswith(('data/','stimulation/','pilot_data/','code/','analysis/','validation_outputs/')) or path.endswith('.exe'):
            indexed.append((path,header.split()[2]))
    rows=[]
    for path,oid,data in stream_blobs(indexed):
        row=parse(path)
        if row['kind']=='other' and 'theta_beta_frequencies' in path:
            row['kind']='frequency_report'
        row.update(source_file=path,git_blob=oid,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
        if path.startswith('validation_outputs/'):
            row['kind']='archived_derivative'
        rows.append(row)
    d=pd.DataFrame(rows)
    d['identical_copy']=d.duplicated(['kind','sha256'])
    d['copy_count']=d.groupby(['kind','sha256']).sha256.transform('size')
    d['file_id']=d.index+1
    d.to_csv(OUT/'sources.csv',index=False)
    print(d.groupby('kind').agg(files=('file_id','size'),contents=('sha256','nunique')))


def reconcile():
    d=load('sources.csv').fillna('')
    m=load('behavior/manifest.csv').fillna('')
    fields=VISIT+['task','phase','run']
    m=m.set_index('source_file')
    for k in fields:
        d[k]=d.source_file.map(m[k]).fillna(d[k])
    d['behavior_cohort']=d.source_file.map(m.cohort)
    d['semantic_sha256']=d.source_file.map(m.semantic_sha256)
    d['selection']=d.source_file.map(m.exclusion_reason).fillna('')
    d.loc[d.source_file.isin(m[m.selected==True].index),'selection']='selected'
    d['analyzable_behavior']=d.selection.eq('selected')
    d['identity']='recorded_only'
    d['namespace']=d.participant.str.extract(r'^([GR])',expand=False).fillna('unprefixed_or_unknown')
    d['date_conflict']=False
    active=d[(d.behavior_cohort=='experimental_candidate') & (d.phase=='active') & d.analyzable_behavior]
    dates=active.groupby(['participant','session']).collection_date.nunique()
    conflicts=set(dates[dates>1].index)
    d['date_conflict']=[key in conflicts for key in zip(d.participant,d.session)]
    d['intended_assignment']='unavailable'
    d['delivery_verified']='unverified'
    d['phase']=d.phase.replace({'pre-stim':'pre','post-stim':'post','active':'numbered'})
    d['run']=d.run.astype(str).str.replace(r'\.0$','',regex=True).str.lstrip('0')
    d['nominal_visit']=d.participant+'|'+d.session.astype(str)
    d['visit_id']=d.nominal_visit+'|'+d.collection_date
    d['run_id']=d.visit_id+'|'+d.task+'|'+d.phase+'|'+d.run.where(d.phase.eq('numbered'),'')
    d.loc[(d.participant=='')|(d.session.astype(str)=='')|(d.collection_date=='')|(d.task==''),'run_id']=''
    d['match_status']='unresolved_or_auxiliary'
    good=d.run_id.ne('')
    d.loc[good,'match_status']='recorded_run_group_only'
    d.loc[d.kind.eq('protocol') & d.session.ne(''),'match_status']='undated_program_only'
    archived=set(d[d.source_context=='pilot_archive'].sha256)
    d['pilot_content_overlap']=d.sha256.isin(archived)
    d.to_csv(OUT/'master_manifest.csv',index=False)
    run=d[good].groupby(fields,dropna=False).agg(paths=('source_file',list),hashes=('sha256',list),
         evidence=('kind',list),behavior_selected=('analyzable_behavior','any'),pilot_overlap=('pilot_content_overlap','any'),
         eeg_count=('kind',lambda x:(x=='eeg').sum())).reset_index()
    run.to_csv(OUT/'visit_runs.csv',index=False)
    visits=d[d.participant.ne('') & d.session.ne('') & d.collection_date.ne('')].copy()
    visits.groupby(VISIT+['kind']).size().unstack(fill_value=0).to_csv(OUT/'all_visits.csv')
    summary=dict(snapshot=BASE,files=len(d),kinds=d.kind.value_counts().to_dict(),
                 behavioral_files_without_discovery=int(((d.kind=='behavior')&~d.source_file.isin(m.index)).sum()),
                 all_eeg_contents=d[d.kind=='eeg'].sha256.nunique(), conflicting_nominal_visits=len(conflicts))
    write_json(OUT/'coverage.json',summary)


if __name__=='__main__':
    snapshot()
    reconcile()
