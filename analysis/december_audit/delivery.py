"""Read-only XML, NIC and impedance evidence. No execution or treatment decoding."""
from collections import Counter
from pathlib import Path
import hashlib
import re
import sys
import json
import numpy as np
import pandas as pd
from common import ROOT, OUT, BASE, VISIT, git, load, write_json
from inventory import parse, stream_blobs
sys.path.insert(0,str(OUT/'imp'))
import core as impedance


def revisions():
    log=git('log','--full-history','-m','--raw','--no-abbrev','--no-renames','--format=%H %cs',
            BASE,'--','*.neprot','*_IMP.txt','*_ImpVal.txt','*protocol_generator*.py','*.exe',
            'code/bandit_main.py','code/sst_main.py','code/bandit_eeg.py','code/sst_eeg.py').decode()
    rows=[]
    for line in log.splitlines():
        if not line: continue
        if not line.startswith(':'):
            commit,date=line.split()
            continue
        h,p=line.split('\t',1)
        _,_,old,new,action=h.split()
        rows.append(dict(commit=commit,commit_date=date,source_file=p,old_blob=old,git_blob=new,action=action))
    result=pd.DataFrame(rows).drop_duplicates()
    result.to_csv(OUT/'asset_history.csv',index=False)
    return result


def protocols(inv,history):
    subset=history[history.source_file.str.endswith('.neprot') & (history.action!='D')]
    keys=['source_file','git_blob']
    versions=subset.drop_duplicates(keys,keep='last')
    current=inv[inv.kind=='protocol']
    versions=versions.merge(current[keys].assign(current=True),on=keys,how='outer')
    all_rows=[]
    for (path,oid,blob),v in zip(stream_blobs(versions[keys].itertuples(index=False,name=None)),versions.itertuples()):
        meta=impedance.metadata_record(ROOT/path,ROOT,data=blob)
        row=dict(parse(path),source_file=path,sha256=meta['sha256'],git_blob=oid,
                 introduced=v.commit,commit_date=v.commit_date,current=v.current==True,
                 generated='/generated/' in path,issue=meta['parse_issue'])
        for step in meta.get('step_details',[]) or [{}]:
            channels=[x for x in meta['channels'] if x['step']==step.get('stepName')]
            all_rows.append(dict(row,**step,channels=json.dumps(channels),
                 montage='|'.join(x['location'] for x in channels),
                 roles='|'.join(x['electrode_type'] for x in channels),
                 programmed_signature=json.dumps([[x[k] for k in ('index','atacsValue','ftacsValue','ptacsValue')] for x in channels])))
    frame=pd.DataFrame(all_rows)
    frame.to_csv(OUT/'protocol_history.csv',index=False)
    return frame


def configuration(program,info):
    if not info.get('stimulation_channel_count'): return 'no_stimulation_block'
    if program is None:return 'program_unresolved'
    ch=json.loads(program['channels'])
    if not ch or len(ch)!=len(info['channels']):return 'layout_incomparable'
    differences=set()
    for x in ch:
        actual=info['channels'].get(x['index'])
        if not actual: return 'layout_incomparable'
        if x['location']!=actual['location']: differences.add('location')
        # Empirical XML-to-NIC role correspondence, retained as a separate check.
        role={'2':'Stimulation','1':'EEG Recording'}.get(x['electrode_type'])
        if role and actual['configured_role']!=role: differences.add('role')
        for tag in ['atacs','atdcs','atrns','ptacs','ftacs']:
            value=actual.get(tag)
            if value is None or not x[tag+'Value']: return 'incomplete_fields'
            if abs(value-float(x[tag+'Value']))>.005: differences.add(tag)
    for tag,field in [('stimulationTime','configured_duration_s'),('rampUp','ramp_up_s'),('rampDown','ramp_down_s')]:
        if info.get(field) is None or not program[tag]:return 'incomplete_fields'
        if float(program[tag])!=info[field]: differences.add(tag)
    return '+'.join(sorted(differences)) or 'fields_agree'


def execution(inv,programs):
    paths=inv.query('kind=="device_record"').source_file
    records=[impedance.metadata_record(ROOT/p,ROOT) for p in paths]
    for info in records: info.pop('device_id',None)
    write_json(OUT/'device_metadata.json',records)
    current=programs[programs.current&programs.generated]
    visits=load('visits.csv')
    details=[]
    summary=[]
    for v in visits.to_dict('records'):
        key={k:v[k] for k in VISIT}
        select=(current.participant==v['participant'])&(current.session==v['session'])
        p=current[select]
        files=[r for r in records if r['participant']==v['participant'] and r['visit']==v['session']
               and r['timestamp'][:10]==v['collection_date']]
        active=[r for r in files if parse(r['source_file'])['phase']=='numbered']
        states=[]
        for r in active:
            tags=parse(r['source_file'])
            subset=p[(p.task==tags['task'])&(p.run==tags['run'])]
            program=subset.iloc[0] if len(subset)==1 and not v['date_conflict'] else None
            match=configuration(program,r)
            prior=[]
            if program is not None and match not in ('fields_agree','no_stimulation_block'):
                versions=programs[(programs.source_file==program.source_file)&~programs.current]
                prior=[z.git_blob for _,z in versions.iterrows() if configuration(z,r)=='fields_agree']
            states.append(match)
            details.append(dict(key,task=tags['task'],run=tags['run'],source_file=r['source_file'],
                         sha256=r['sha256'],program=program['source_file'] if program is not None else '',
                         program_sha256=program['sha256'] if program is not None else '',comparison=match,earlier_matching_blobs='|'.join(prior),
                         nic_step=r['step_name'],samples=r['stim_record_count'],duration=r['configured_duration_s'],
                         ramp_up=r['ramp_up_s'],ramp_down=r['ramp_down_s'],nic_version=r['nic_version'],
                         firmware=r['firmware'],evidence=r['execution_evidence']))
        matches=sum(x=='fields_agree' for x in states)
        mentioned=sum(bool(x['stimulation_channel_count']) for x in active)
        repeats=len(active)-len({(parse(x['source_file'])['task'],parse(x['source_file'])['run']) for x in active})
        freq=inv[(inv.kind=='frequency_report')&(inv.participant==v['participant'])&(inv.session==v['session'])]
        summary.append(dict(key,date_conflict=v['date_conflict'],nominal_programs=p.source_file.nunique(),
                       nominal_reports=len(freq),info_files=len(files),numbered_info=len(active),extra_numbered=repeats,
                       configured_blocks=mentioned,matching_fields=matches,
                       zero_sample_blocks=sum(r['stim_record_count']==0 for r in active),
                       positive_sample_blocks=sum((r['stim_record_count'] or 0)>0 for r in active),
                       configuration_status='conflict_or_restart' if v['date_conflict'] or repeats else
                       'recorded_fields_agree' if matches==4 and len(active)==4 else
                       'review_differences' if mentioned and matches!=mentioned else 'partial_or_no_block',
                       intended='sealed_or_absent',execution='metadata_only' if active else 'unknown',
                       delivered_current='unverified',missing='approved assignment, deployed build and protocol hash, device delivery log, interruptions'))
    pd.DataFrame(summary).to_csv(OUT/'visit_delivery.csv',index=False)
    pd.DataFrame(details).to_csv(OUT/'run_delivery.csv',index=False)
    return records


def exports(inv,history,records):
    listed=inv[inv.kind.isin(['standalone_impedance','continuous_impedance'])]
    targets=history[history.source_file.str.lower().str.endswith(('_impval.txt','_imp.txt'))&(history.action!='D')]
    columns=['source_file','git_blob']
    todo=pd.concat([listed[columns].assign(current=True),targets[columns].assign(current=False)]).drop_duplicates(columns)
    rows=[]
    for (p,oid,blob),v in zip(stream_blobs(todo[columns].itertuples(index=False,name=None)),todo.itertuples()):
        meta,data,errors=impedance.parse_export(ROOT/p,ROOT,data=blob)
        link,info=impedance.link_export(meta,records,{}) if v.current else ({'info_file':'','info_link_status':'historical'},None)
        valid=[x for x in data if x['structurally_valid']]
        all_bad=Counter(x['row_number'] for x in valid if x['value']==150000)
        date=meta['timestamp'][:10]
        period='unknown' if not date else ('pre-Oct' if date<'2026-10-01' else date[:7])
        for i in range(1,9):
            channel=info['channels'].get(str(i),{}) if info else {}
            values=[x for x in valid if x['physical_channel']==i]
            flagged=[x for x in values if x['value']==150000]
            rows.append(dict(meta,period=period,current=v.current,git_blob=oid,channel=i,
                info_file=link['info_file'],link_status=link['info_link_status'],location=channel.get('location'),
                configured_role=channel.get('configured_role'),connected='unknown',lead='unknown',observations=len(values),
                exact_150000=len(flagged),alone=sum(all_bad[x['row_number']]==1 for x in flagged),
                zeros=sum(x['value']==0 for x in values),high_other=sum(x['category']=='above_threshold_other' for x in values),
                ever=bool(flagged),persistent=bool(values) and len(flagged)==len(values)))
    q=pd.DataFrame(rows)
    q.to_csv(OUT/'impedance.csv',index=False)
    current=q[q.current & (q.observations>0)].copy()
    blocks=[]
    for name,x in [('all_paths',current),('unique_bytes',current.drop_duplicates(['export_type','period','channel','sha256']))]:
        a=x.groupby(['period','export_type','channel']).agg(files=('export_id','size'),any_flag=('ever','sum'),
             persistent=('persistent','sum'),n=('observations','sum'),flags=('exact_150000','sum'),isolated=('alone','sum'),
             zero=('zeros','sum'),high_other=('high_other','sum')).reset_index()
        blocks.append(a.assign(denominator=name))
    pd.concat(blocks).to_csv(OUT/'impedance_summary.csv',index=False)
    print(blocks[0].query('channel==1').to_string(index=False))


if __name__=='__main__':
    inv=load('sources.csv')
    history=revisions()
    progs=protocols(inv,history)
    records=execution(inv,progs)
    exports(inv,history,records)
