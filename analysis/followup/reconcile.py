"""Build private case files from the frozen evidence without decoding exposure."""
from base import *
import hashlib, re, json, html, itertools
import numpy as np
import pandas as pd
from delivery import configuration


def get(text,pattern):
    match=re.search(pattern,text,re.I)
    return float(match.group(1)) if match else np.nan


def main():
    verify()
    src=load('master_manifest.csv')
    hashes=dict(zip(src.source_file,src.sha256))
    v=load('visits.csv')
    b=load('behavior/manifest.csv')
    excluded=load("behavior/exclusion_log.csv")
    assert set(excluded.source_file)==set(b.loc[~b.selected,'source_file'])
    active=b.query("phase=='active' and cohort=='experimental_candidate'")
    chosen=active.query('selected')
    d=load('run_delivery.csv')
    p=load('protocol_history.csv')
    # The configuration reader expects literal XML strings including "0".
    for col in ['rampUp','rampDown','stimulationTime']:
        p[col]=p[col].fillna('').astype(str)
    eeg=load('eeg_quality.csv')
    meta={x['source_file']:x for x in json.loads((OUT/'device_metadata.json').read_text())}
    cases=[]
    def case(n,kind,r,paths,trigger,hypothesis,result,need,owner,status='OPEN',anchor=''):
        files=sorted(set(x for x in paths if isinstance(x,str) and x))
        key='|'.join(str(r.get(k,'')) for k in RUN)
        uid=hashlib.sha256((kind+key+str(files)+anchor).encode()).hexdigest()[:12]
        evidence='\n'.join(f'{f} [{hashes.get(f,"see history blob")}]' for f in files)
        cases.append(dict(case_id=uid,priority=n,category=kind,**{k:r.get(k,'') for k in RUN},
                          evidence=evidence,trigger=trigger,possible=hypothesis,finding=result,
                          outstanding=need,owner=owner,computed_status=status))
    def subset(frame,r,cols=VISIT):
        return frame[np.logical_and.reduce([frame[k]==r[k] for k in cols])]
    def overlap(g,lo,hi):
        return (np.minimum(g.end_unix_s,hi)-np.maximum(g.start_unix_s,lo)).clip(lower=0)
    ext=[]
    for r in d.to_dict('records'):
        path=r['source_file']
        t=(ROOT/path).read_text(errors='replace')
        assert sha(ROOT/path)==r['sha256']
        lo=get(t,r'firstEEGtimestamp\):\s*(\d+)')/1000
        hi=lo+get(t,r'Number of records of EEG:\s*(\d+)')/get(t,r'EEG sampling rate:\s*(\d+)')
        raw=eeg[eeg['info']==path].iloc[0]
        if pd.notna(raw.first_ms) and raw.rows:
            lo,hi=raw.first_ms/1000,raw.last_ms/1000
        g=subset(chosen,r,RUN)
        seconds=overlap(g,lo,hi).max()
        other=chosen[overlap(chosen,lo,hi)>30].drop(index=g.index,errors='ignore')
        ramp=get(t,r'Sham ramp duration \(s\):\s*([\d.]+)')
        step=get(t,r'Step type:\s*(\d+)')
        def extended(z):
            old=configuration(z,meta[path])
            if old in ['no_stimulation_block','program_unresolved']:return old
            errors=[] if old=='fields_agree' else [old]
            for name,x in [('rampSham',ramp),('stepType',step)]:
                if pd.notna(x) and float(z[name])!=x:errors.append(name)
            return '+'.join(errors) or 'fields_agree'
        pool=p[p.source_file==r['program']]
        z=pool[pool.current].iloc[0] if len(pool[pool.current])==1 else None
        assert configuration(z,meta[path])==r['comparison']
        match=extended(z)
        older=[f"{a.git_blob}@{a.commit_date}" for _,a in pool[~pool.current].iterrows() if extended(a)=='fields_agree']
        row=dict(r,intended_randomization='sealed or unavailable',recorded_nic=path,
                 programmed_xml=r['program'],xml_step=z.stepType if z is not None else None,
                 xml_sham=z.rampSham if z is not None else None,nic_step_type=step,nic_sham=ramp,
                 extended=match,earlier_extended='|'.join(older),execution='EEG only mode, execution unknown' if 'EEG only mode' in t
                 else 'zero sample counter, execution unknown',verified_delivery='unverified',
                 eeg_file=raw.source_file,clock_start=lo,clock_end=hi,eeg_seconds=hi-lo,
                 behavior='|'.join(g.source_file),overlap_seconds=seconds,other_time_candidates='|'.join(other.source_file))
        ext.append(row)
        if match=='no_stimulation_block':assert 'EEG only mode' in t
        if match not in ['fields_agree','no_stimulation_block']:
            case(1,'NIC vs XML',r,[path,r['program']],r['comparison']+' → '+match,
                 'Earlier build, regenerated file, alternate load or changed settings',
                 'NIC / XML sham ramp seconds %s / %s. Earlier compatible blobs %s. No delivery inference.'%
                 (ramp,row['xml_sham'],older or 'none'),'Verify loaded copy, build and actual session log','Jacob + Avi')
        if len(g)!=1 or not seconds>=.9*float(g.duration_s.iloc[0]):
            case(2,'Active pairing',r,[path,raw.source_file,*g.source_file,*other.source_file],
                 'No unique selected behavior or <90% temporal coverage','Start offset, aborted recording, competing attempt or mislabel',
                 f'{seconds:.1f} s intersect selected run. Other timestamp candidates are leads only.',
                 'Check restart times and retained attempt against session log','Ryan + Avi')
    runs=pd.DataFrame(ext)
    runs.to_csv(PRIVATE/'delivery_crosscheck.csv',index=False)
    assert len(runs)==194 and len(runs.query("comparison not in ['fields_agree','no_stimulation_block']"))==29
    for keys,g in runs.groupby(RUN):
        if len(g)<2:continue
        hit=g[g.overlap_seconds>0]
        case(1,'Extra numbered recording',g.iloc[0],list(g.source_file)+list(g.behavior),
             f'{len(g)} NIC records for one slot','Restart, parallel or mislabeled export',
             'Durations / overlap (s) in file order '+str(list(zip(g.eeg_seconds.round(1),g.overlap_seconds.round(1))))+
             ('. Only overlap '+hit.source_file.iloc[0] if len(hit)==1 else '. No unique match'),
             'Confirm interruption and which attempt completed','Avi + Ryan','PARTIAL' if len(hit)==1 else 'OPEN')
    # Independent candidates even when discovery quarantined both behavioral attempts.
    alternatives=active[~active.exclusion_reason.fillna('').str.startswith('duplicate_export_of:')]
    for r in runs.to_dict('records'):
        g=alternatives[alternatives.collection_date==r['collection_date']]
        time=overlap(g,r['clock_start'],r['clock_end'])
        for ix,sec in time[time>30].items():
            a=g.loc[ix]
            if all(r[k]==a[k] for k in RUN) and a.selected:continue
            case(1 if sec>300 else 2,'Time candidate',r,[r['source_file'],a.source_file],
                 f"{sec:.1f} s overlap with {a.task} run {a.run:g} ({a.participant})",
                 'Wrong task/run label, unconfirmed alias or restart',
                 f"{100*sec/(a.end_unix_s-a.start_unix_s):.1f}% covered. No correction to raw labels or frozen selections.",
                 'Confirm run order and crosswalk from independent session sheet','Ryan + Jacob')
    dates=load('visit_delivery.csv')
    dates['delivery_verified']='unknown'
    dates['recorded_nic']=dates.apply(lambda r:'|'.join(subset(runs,r).source_file),axis=1)
    dates['programmed_xml']=dates.apply(lambda r:'|'.join(subset(runs,r).program.dropna().unique()),axis=1)
    dates.to_csv(PRIVATE/'visit_crosscheck.csv',index=False)
    for r in dates.to_dict('records'):
        rr=subset(runs,r)
        files=subset(src,r)
        raw=files[files.kind.isin(['behavior','device_record'])]
        case(1,'Execution records',r,list(rr.source_file) or list(raw.source_file),
             f"{r['configured_blocks']} configuration blocks, {r['zero_sample_blocks']} zero counters, {r['numbered_info']} numbered files",
             'Recording mode, missing export or interruption','No positive sample evidence. See delivery_crosscheck by filename.',
             'Link native timeline, actual delivered trace, interruptions and deployed build per run','Avi + Jacob')
        for task,num in itertools.product(['bandit','sst'],[1,2]):
            x=dict(r,task=task,run=num)
            z=subset(active,x,RUN)
            h=subset(rr,x,RUN)
            missing=[]
            if not z.selected.any():missing.append('usable behavior')
            if not len(h):missing.append('NIC file')
            elif h.samples.isna().all():missing.append('stim block')
            if missing:
                case(1 if 'usable behavior' in missing else 2,'Missing run evidence',x,
                     list(z.source_file)+list(h.source_file) or list(raw.source_file),'Missing '+', '.join(missing),
                     'Uncollected, incomplete, export mode, unmatched or upload gap',
                     f'{len(z)} behavioral exports, {len(h)} NIC files. No reassignment.',
                     'Compare expected task log with original export or record reason','Ryan + Avi')
    for _,g in v[v.date_conflict].groupby(['participant','session']):
        r=g.iloc[0]
        case(1,'Repeated nominal visit',r,subset(active,r,VISIT[:2]).source_file,', '.join(g.collection_date),
             'Rescheduled, repeated or mislabeled','Both dates quarantined','Verify dispositions, dated order and allocation link','Ryan + Avi')
    for _,g in v.groupby('participant'):
        g=g.sort_values('collection_date')
        for i in range(1,len(g)):
            r=g.iloc[i]
            if r.interval_days<7:
                case(1,'Short interval',r,list(subset(chosen,r).source_file)+list(subset(chosen,g.iloc[i-1]).source_file),
                     f"{g.iloc[i-1].collection_date} to {r.collection_date}, {r.interval_days:g} days",
                     'Schedule or ID error, possible deviation','Date gap confirmed, no exclusion added','Check actual dates and deviation record','Ryan')
        if not str(g.iloc[0].participant).startswith('G'):
            r=g.iloc[0]
            pair=active[active.participant.isin([r.participant,'G'+r.participant])]
            case(1,'Alias candidate',dict(participant=r.participant),pair.source_file,'Matching numeric suffix with G prefix',
                 'Same person or different enrollee','Kept separate, no inferred identity','Provide approved deidentified crosswalk','Ryan')
    for pid,g in chosen.groupby('participant'):
        case(2,'Enrollment link',dict(participant=pid),g.source_file,'Recorded label only',
             'Unconfirmed enrollment or disposition','Kept within exact recorded namespace',
             'Confirm enrollment and disposition against approved roster','Ryan')
    for _,r in b[(b.cohort.isin(['experimental_candidate','unverified_identity']))&(~b.selected|(b.cohort=='unverified_identity'))].iterrows():
        why=str(r.exclusion_reason)
        dup=why.startswith('duplicate_export_of:')
        paths=[r.source_file]
        if dup:paths.append(why.split(':',1)[1])
        else:paths+=list(subset(b,r,VISIT+['task','phase','run']).source_file)
        case(4 if dup else 2,'Export copy' if dup else 'Behavior / identity',r,paths,why if not r.selected else 'unverified identity',
             'Repeated export' if dup else 'Restart, truncated, body/filename conflict or ambiguous ID',
             f'{r.trial_count} trials. '+('Counted once by semantic hash' if dup else 'Not promoted'),
             'No further review' if dup else 'Confirm attempt, original label and disposition','Ryan','RESOLVED' if dup else 'OPEN',r.source_file)
    links=load('recording_links.csv')
    clock=load('clock_review.csv')
    car=load('carriers.csv').query("method=='v14'")
    for _,r in links.iterrows():
        c=clock[clock.recording==r.recording]
        hh=car[car.recording==r.recording]
        files=[r.source_file,*c.events]
        if r.status!='one_recorded_match' or pd.notna(r.input_error) or hh.error.notna().any():
            case(2 if r.participant in set(v.participant) else 3,'EEG pairing',r,files,
                 f"{r.status}, {r.input_error}, {list(hh.error.dropna().unique())}",
                 'Restart, mismatch, missing event column, pilot or no active visit',
                 'Kept separate. Check recording_links and carriers by '+r.recording,
                 'Confirm experiment versus pilot and exact original onset export','Ryan + Jacob')
        bad=c[c.selected&((c.before+c.after>0)|(c.max_residual>.02)|~c.monotonic|c.max_residual.isna())]
        if len(bad):
            case(2,'Event clock',r,files,'Outside samples, nonmonotonic or missing / >20 ms dual-clock residual',
                 'Late start, early end, software clock drift, absent markers',
                 bad[['column','before','after','max_residual','monotonic']].round(4).to_string(index=False),
                 'Retrieve independent trigger log or flag timing uncertainty','Jacob')
    flagged=read('spatial_modes.csv').query('opposed')
    checks=read('channel1.csv')
    for _,a in flagged.iterrows():
        r=links[links.recording==a.recording].iloc[0]
        y=eeg[eeg.source_file==r.source_file].iloc[0]
        same=checks[(checks.participant==r.participant)&(checks.day==r.collection_date)]
        case(1,'Opposed F3 signal',r,[r.source_file,y['info'],*same.source_file],
             f"F3 SD ratio {a.f3_relative:.2f}, median r {a.f3_link:.3f} against five other channels",
             'Reference, contact, common contamination, wiring or device/export processing',
             f"{int(same.ever.sum())} of {len(same)} same-label, same-date checks flagged. Physical pairing unknown.",
             'Review native traces, lead and reference map, changes and original records with vendor','Avi + Jacob')
    for _,r in eeg[eeg.status!='checked'].iterrows():
        case(2,'EEG technical',r,[r.source_file,r['info']],r.status,'Truncation, missing metadata or format change',
             f'{r.rows} rows','Check original export and recording stop reason','Avi')
    for _,r in v.iterrows():
        for task,phase in itertools.product(['bandit','sst'],['pre','post']):
            frame=subset(links,dict(r,task=task,phase=phase),VISIT+['task','phase'])
            if not len(frame):
                files=subset(src,dict(r,task=task),VISIT+['task'])
                case(2,'Unpaired '+phase,dict(r,task=task),files[files.kind.isin(['behavior','eeg'])].source_file,
                     'No matching EEG job','Uncollected, mislabeled or missing raw','No synthetic pairing','Check pre/post upload','Ryan')
    hist=load('asset_history.csv')
    versions=hist[hist.source_file.str.contains('TEMPLATE|generator|exe$',case=False)&~hist.source_file.str.contains('generated')]
    versions.to_csv(PRIVATE/'builds.csv',index=False)
    for _,r in versions.iterrows():
        case(2,'Version history',{},[r.source_file],r.commit_date+' '+r.action,'Source, template and lab installation may diverge',
             f'{r["commit"]}: {r.old_blob} → {r.git_blob}. Git presence only.',
             'Check workstation build hashes and deployment dates once per change','Avi + Jacob','PARTIAL',r['commit'])
    for name in ['bandit_visits','sst_runs']:
        excluded=load(name+'.csv')
        for _,r in excluded[excluded.reasons.notna()].iterrows():
            case(3,'Scoring exclusion',dict(r,task=name.split('_')[0]),subset(chosen,dict(r,task=name.split('_')[0]),RUN if name=='sst_runs' else VISIT+['task']).source_file,
                 r.reasons,'Technical or performance criterion','Retained in collection totals','Review technical exclusions only','Jacob','DOCUMENTED')
    for _,r in load('mood.csv').query('not panas_ok').iterrows():
        case(2,'Mood gap',r,subset(chosen,r,RUN).source_file,'Incomplete or inconsistent ten-item set',
             'Missing response or schema','No inferred administration time or score','Check original record','Ryan')
    cases=pd.DataFrame(cases).sort_values(['priority','category','collection_date'])
    assert cases.case_id.is_unique
    overlay=PRIVATE/'case_updates.csv'
    if not overlay.exists():
        pd.DataFrame(columns=['case_id','status','evidence_reference','reviewer','review_date']).to_csv(overlay,index=False)
    changes=pd.read_csv(overlay,dtype=str)
    if not changes.case_id.isin(cases.case_id).all() or changes.isna().any().any(): raise ValueError('Review incomplete or unmatched case updates')
    cases=cases.merge(changes,how='left',on='case_id',validate='one_to_one')
    cases.status=cases.status.fillna(cases.computed_status)
    cases.to_csv(PRIVATE/'tracker.csv',index=False)
    # One retrieval per dated folder. Keep technical rows for independent review.
    queue=[]
    for rec in dates.to_dict('records'):
        g=subset(cases,rec)
        tallies=g.category.value_counts()
        flags={c:int(tallies.get(c,0)) for c in ['NIC vs XML','Extra numbered recording','Time candidate','Short interval','Repeated nominal visit','Opposed F3 signal','Missing run evidence','EEG pairing','Event clock','Mood gap']}
        rank=1 if any(list(flags.values())[:6]) else 2 if rec['numbered_info']!=4 or rec['configured_blocks']!=4 else 3
        queue.append(dict(priority=rank,**{k:rec[k] for k in VISIT},**flags,blocks=rec['configured_blocks'],
                          numbers=rec['numbered_info'],assignment='unverified',execution='unverified',
                          open_cases=' | '.join(g.loc[~g.status.isin(['RESOLVED','DOCUMENTED']),'case_id'])))
    queue=pd.DataFrame(queue).sort_values(['priority','collection_date'])
    queue.to_csv(PRIVATE/'retrieval_queue.csv',index=False)
    (PRIVATE/'queue.html').write_text("""<!doctype html><meta charset=utf-8><title>Restricted visit queue</title>
    <style>body{font:15px system-ui;margin:2%}table{border-collapse:collapse}th{position:sticky;top:0;background:#14415c;color:white}th,td{padding:8px;border-bottom:1px solid #ddd}tr:nth-child(even){background:#edf6f8}</style>
    <h1>Restricted • Dec 11 snapshot • Delivery unverified</h1><p>Retrieve each dated folder once. Start with label, configuration, F3 and timing conflicts (1), then incomplete device evidence (2), then execution confirmation (3). Counts may overlap. Numbers gives the count of numbered NIC files. Blocks gives the count with recorded settings.</p>
    <p>Use the exact date and label to filter the <a href="tracker.html">case tracker</a>. Also review undated alias, enrollment and software cases. This queue summarizes original evidence. See the tracker for updated decisions.</p>"""+queue.drop(columns='open_cases').to_html(index=False,border=0),encoding='utf8')
    (PRIVATE/'tracker.html').write_text("""<!doctype html><meta charset=utf-8><title>Restricted reconciliation</title>
    <style>body{font:15px system-ui;margin:2em}td{vertical-align:top;white-space:pre-wrap;max-width:25em;min-width:7em;overflow-wrap:anywhere;border-bottom:1px solid #bbb;padding:8px}th{position:sticky;top:0;background:#16394d;color:white}input{width:30em;padding:10px}</style>
    <h1>Restricted • Earlier snapshot through Dec 11 • Incomplete evidence</h1>
    <p>1 = priority for authorization and exposure review. 2 = acquisition. 3 = analysis. 4 = duplicates. Full hashes follow filenames. Historical versions use the commit and blob in the finding. Add one row per reviewed case to case_updates.csv then rerun.</p>
    <input placeholder="Filter by ID, date, owner, category or status" oninput="for(let r of document.querySelectorAll('tbody tr'))r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase())">"""+
    cases.to_html(index=False,border=0,na_rep='',max_cols=None),encoding='utf8')
    print(cases.category.value_counts())
    print(runs.groupby(['comparison','extended']).size(),runs.nic_step_type.count(),runs.nic_sham.count(),runs.earlier_extended.ne('').sum())
    print(runs[runs.duplicated(RUN,False)][['eeg_seconds','overlap_seconds']].round(1))


if __name__=='__main__':main()
