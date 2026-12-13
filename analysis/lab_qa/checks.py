"""Read current files. Import the established scorers without starting a historical audit."""
from pathlib import Path
import hashlib, json, re, shutil, sys, tempfile
from datetime import date
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'analysis/december_audit'))
from common import sha
from inventory import parse
from behavioral_analysis import bandit,sst,metadata
from behavioral_analysis.discovery import load_recording,select_records,epoch_seconds
from behavioral_analysis.identity import participant_id
from behavior import sst_run,bandit_visit,mood
import signals

CFG=json.loads((ROOT/'analysis/behavioral_analysis/config.json').read_text())
PASS='PASS'
CHECK='REVIEW REQUIRED'
MISS='MISSING'
PEND='NOT YET EVALUABLE'
SLOTS=['pre-stim','run 1','run 2','post-stim']


def slot(m):
    return 'run '+str(m['run']) if m['phase']=='active' else m['phase']


def snapshot(root,pid,visit,day,task,quick):
    # Only this recorded label. Read cross-task behavior for visit conflicts.
    found={}
    for area in ('data','stimulation/pre-stimulation-participant-responses','stimulation/stimulation-data'):
        for f in sorted((root/area).rglob('*')):
            if not f.is_file() or f.name.startswith('.') or 'pilot_data' in f.parts:continue
            rel=f.relative_to(root).as_posix()
            if area.endswith('stimulation-data'):
                m=parse(rel)
                if participant_id(m['participant'])!=pid or m['collection_date']!=day or m['session']!=str(visit):continue
                if m['kind'] not in ('eeg','device_record') or m['task']!=task:continue
                if quick and m['kind']=='eeg':continue
            else:
                if not re.match(r'sub-'+re.escape(pid)+r'(?:-\d+)?_(?:ses-|task-)',f.name,re.I):continue
                if f.suffix.lower() not in ['.tsv','.csv'] or not re.search('_task-(bandit|sst)_',f.name,re.I):continue
            found[rel]=sha(f)
    return found


def clock(frame,task):
    columns=['choice_onset_unix_time','feedback_onset_unix_time'] if task=='bandit' else ['stim_onset_unix_time','stop_onset_unix_time']
    result=[]
    for col in columns:
        expected=pd.Series(True,index=frame.index)
        if col.startswith('stop'):expected=frame.stop.astype(str).str.lower().isin(['1','1.0','true'])&pd.to_numeric(frame.stop_onset,errors='coerce').notna()
        if col.startswith('choice'):expected=pd.to_numeric(frame.choice,errors='coerce').isin([1,2])
        if task=='sst' and col not in frame and 'marker_code' not in frame:
            col=col.replace('_unix_time','')
        x=frame.get(col,pd.Series(np.nan,index=frame.index)).map(epoch_seconds)[expected]
        alt=col.replace('unix_time','lsl_time')
        residual=np.nan
        if alt!=col and alt in frame:
            delta=(x-pd.to_numeric(frame[alt],errors='coerce')).dropna()
            if len(delta)>1:residual=1000*(delta-delta.median()).abs().max()
        result.append((col,x,residual))
    return result


def f3_screen(data):
    """Exploratory six-column morphology check. First column must be F3."""
    sd=data.std(0)
    if not np.isfinite(sd).all() or np.min(sd)<=0:
        return dict(f3_sd_ratio=np.nan,f3_median_r=np.nan,opposed=PEND)
    ratio=sd[0]/np.median(sd[1:])
    link=np.median(np.corrcoef(data.T)[0,1:])
    return dict(f3_sd_ratio=ratio,f3_median_r=link,opposed=CHECK if ratio>4 and link<-.8 else PASS)


def eeg(root,files,chosen,task,quick):
    raw={}
    info={}
    for path in files:
        m=parse(path)
        if m['kind'] not in ('device_record','eeg'):continue
        key='run '+str(int(m['run'])) if m['run'] else m['phase']+'-stim'
        (info if m['kind']=='device_record' else raw).setdefault(key,[]).append(path)
    # Only the relevant .info sidecars are visible to the shared inventory reader.
    # Never scan generated protocols, frequencies or any allocation input.
    with tempfile.TemporaryDirectory() as td:
        for paths in info.values():
            for name in paths:
                target=Path(td)/name
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(root/name,target)
        _,records,_=metadata.scan_metadata(Path(td))
    meta={Path(r['source_file']).as_posix():r for r in records.to_dict('records')}
    checks=[]; channels=[]; timing=[]; delivery=[]
    for k in SLOTS:
        side=info.get(k,[])
        if k.startswith('run'):
            counts=[meta.get(p,{}).get('stim_record_count',np.nan) for p in side]
            delivery.append(dict(slot=k,sidecars=len(side),sample_counter=' / '.join(
                'absent' if pd.isna(v) else 'zero' if v==0 else 'positive' for v in counts),
                coverage=MISS if not side else CHECK if len(side)!=1 or pd.isna(counts[0]) else PASS,
                execution=PEND))
        files_here=raw.get(k,[])
        if quick or not files_here:
            checks.append(dict(slot=k,status=PEND if quick else MISS,reason='behavior-only' if quick else 'no EEG'))
            continue
        for path in files_here:
            pair=[f for f in side if Path(path).stem==Path(f).stem]
            row=dict(slot=k,file=Path(path).name,status=CHECK)
            flags=[]
            if len(files_here)>1 or len(side)>1:flags.append('repeated file')
            if len(pair)!=1:flags.append('no unique sidecar')
            try:
                base=signals.ROOT
                try:
                    signals.ROOT=root
                    q,ch=signals.audit((path,pair[0] if len(pair)==1 else None))
                finally:signals.ROOT=base
                for c in ch:
                    channels.append({**c,'slot':k})
                for f in ('rows','flat_native','gaps','nonincreasing','filtered_r','filtered_rank','good_scalp'):
                    row[f]=q.get(f)
                if q['status']!='checked':flags.append(q['status'])
                elif (q['gaps'] or q['nonincreasing'] or q['flat_native'] or q['good_scalp']<6
                      or float(q['packet_loss'] or 0)>0 or q['filtered_r']>.9
                      or not np.isfinite(q['filtered_r'])):flags.append('channel or clock screen')
                if q['status']=='checked' and k in ['pre-stim','post-stim'] and q['n_scalp']==6:
                    labels=q['labels'].split(',')
                    channels6=[labels.index(x) for x in ['F3','FCz','F4','FT7','P3','P4']]
                    x=pd.read_csv(root/path,sep=r'\s+',header=None,usecols=range(8),dtype=float).to_numpy()[:,channels6]
                    filt=signals.signal.sosfiltfilt(signals.signal.butter(4,[1,45],btype='bandpass',fs=500,output='sos'),x,axis=0)
                    row.update(f3_screen(filt))
                    if row['opposed']==CHECK:flags.append('F3 opposite polarity and large amplitude')
                rec=chosen.get(k)
                if rec is None: flags.append('no unique behavior')
                else:
                    for col,x,resid in clock(rec.data,task):
                        inside=x.between(q['first_ms']/1000,q['last_ms']/1000)
                        bad=x.isna().any() or not inside.all() or (x.dropna().diff()<=0).any() or resid>20 or not len(x)
                        if bad:flags.append('event clock')
                        timing.append(dict(slot=k,file=Path(path).name,event=col.replace('_unix_time',''),
                                           expected=len(x),missing=int(x.isna().sum()),inside=int(inside.sum()),
                                           outside=int(x.notna().sum()-inside.sum()),residual_ms=resid,status=CHECK if bad else PASS))
                if not flags:row['status']=PASS
            except (ValueError,KeyError,AttributeError,IndexError,OSError,TypeError,ZeroDivisionError) as exc:
                flags.append('unreadable or incompatible '+type(exc).__name__)
            row['reason']=', '.join(dict.fromkeys(flags))
            checks.append(row)
    return checks,timing,delivery,channels


def quant(x):
    return dict(zip(['p10_ms','median_ms','p90_ms'],x.quantile([.1,.5,.9])))


def score_bandit(rec):
    d,rev=bandit.score_trials(rec.data,**CFG['reversal'])
    d['choice']=pd.to_numeric(d.choice,errors='coerce')
    if not {'slot1_position','slot2_position'}<=set(d):raise ValueError('side fields absent')
    if not (d.slot1_position.isin(['left','right'])&d.slot2_position.isin(['left','right'])&
            d.slot1_position.ne(d.slot2_position)).all():raise ValueError('invalid side fields')
    z=bandit.metrics(d,rev)
    twice=d.prev_reward.eq(0)&d.prev_reward.shift().eq(0)&d.stay.shift().eq(1)
    return d,dict(valid=z['n_valid_choice'],omissions=len(d)-z['n_valid_choice'],accuracy=z['choice_accuracy'],
        reward=z['reward_rate'],win_stay=z['p_stay_win'],after_wins=z['n_win_transitions'],
        lose_shift=z['p_shift_loss'],after_losses=z['n_loss_transitions'],reversals=z['n_reversals'],
        shift_after_two=d.loc[twice,'shift'].mean(),after_two=int(twice.sum()),
        missing_rt=int((d.valid_choice&d.rt_ms.isna()).sum()),**quant(d.rt_ms))


def score_sst(rec):
    d=sst.reconstruct_ssd(rec.data,rec.meta['schema_family'],CFG['sst'])
    if 'bet' not in d:d['bet']=np.nan
    for k in ('is_stop','responded'):
        if d[k].isna().any():raise ValueError('ambiguous '+k)
        d[k]=d[k].astype(bool)
    if d.is_stop.all() or not d.is_stop.any():raise ValueError('no go or no stop trials')
    return d


def stop_metrics(d,n):
    z=sst_run(d,n)
    go=d[~d.is_stop]
    st=d[d.is_stop]
    raw=sst.integration_ssrt(go.loc[go.responded,'rt_s'],st.responded.mean(),st.ssd_used_s,(~go.responded).sum())
    half=len(go)//2
    return dict(go=len(go),stop=len(st),correct_go=int(go.go_accuracy_value.sum()),omissions=int((~go.responded).sum()),
        errors=int((go.responded&go.go_accuracy_value.eq(0)).sum()),go_accuracy=z['go_accuracy'],
        p_success=z['p_success'],p_respond=1-z['p_success'],**quant(1000*go.rt_s),
        correct_go_ms=1000*go[go.go_accuracy_value.eq(1)].rt_s.mean(),failed_stop_ms=1000*st.rt_s.mean(),
        slowing_ms=z['go_rt_half_change_ms'],accuracy_change=go.go_accuracy_value.iloc[half:].mean()-go.go_accuracy_value.iloc[:half].mean(),
        early_no_display=z['early'],before_planned=int(st.early_response_by_planned_ssd.sum()),displayed=z['n_displayed'],
        planned_ms=1000*st.planned_ssd_s.mean(),saved_ms=1000*st.ssd_saved_s.mean(),onset_ms=z['mean_observed_ms'],
        used_ms=z['mean_used_ms'],min_ms=1000*st.planned_ssd_s.min(),max_ms=1000*st.planned_ssd_s.max(),
        state_flags=int(d.ssd_state_mismatch.sum()),timing_flags=int(d.ssd_timing_mismatch.sum()),
        missing_signal=int(d.missing_stop_signal.sum()),invalid_events=int(d.invalid_event.sum()),
        raw_ssrt_ms=1000*raw,eligible_ssrt_ms=z['ssrt_ms'],reasons=z['reasons'])


def analyze(root,files,pid,visit,day,task,quick):
    records=[]; issues=[]; rejected=[]
    for rel in files:
        if Path(rel).suffix.lower() not in ('.csv','.tsv'):continue
        try:
            r=load_recording(root/rel,root)
            r.meta['source_file']=rel
            if r.meta['participant']!=pid:raise ValueError('identity conflict')
            records.append(r)
        except (ValueError,KeyError,OSError,TypeError,IndexError) as exc:
            rejected.append(dict(source_file=rel,selected=False,exclusion_reason='read failure '+type(exc).__name__))
            issues.append('Unreadable behavioral export in history. Check inventory.')
    select_records(records,CFG)
    byvisit={}
    for r in records:
        a=r.meta
        if a['phase']=='active' and a['collection_date']:
            byvisit.setdefault(a['session'],set()).add(a['collection_date'])
    clash={k for k,v in byvisit.items() if len(v)>1}
    if visit in clash:issues.append('Repeated visit on different dates. Quarantine both dates.')
    if not pid.startswith(('G','R')):issues.append('Verify legacy label. No alias merge.')
    if not re.fullmatch('[GR]?1[0-9]{4}',pid):issues.append('Unverified participant namespace.')
    history=[]
    for k,dates in byvisit.items():
        for dt in sorted(dates):
            gap=(date.fromisoformat(day)-date.fromisoformat(dt)).days
            history.append(dict(visit=k,date=dt,days_to_selected=gap,conflicting=k in clash))
            if k!=visit and abs(gap)<7:issues.append('Visits less than seven days apart.')
            if k!=visit and (k-visit)*gap>0:issues.append('Visit numbers out of date order.')
    if any(k not in byvisit for k in range(1,visit)):issues.append('Earlier visit absent from checkout.')
    current=[r for r in records if r.meta['task']==task and r.meta['session']==visit and r.meta['collection_date']==day]
    chosen={slot(r.meta):r for r in current if r.meta['selected'] and slot(r.meta) in SLOTS}
    counts=0; scored={}
    if task=='sst':
        for rec in records:
            a=rec.meta
            if not (a['selected'] and a['phase']=='active' and a['task']=='sst' and a['run'] in [1,2]):continue
            try:
                d=score_sst(rec)
                scored[a['source_file']]=d
                if a['session'] not in clash and a['collection_date'] and not d.invalid_event.any():
                    counts+=int(d.is_stop.sum())
            except (ValueError,KeyError,TypeError,IndexError):
                issues.append('Unreadable stop trials in history. Check events.')
    coverage=[]; frames={}; metrics=[]; outcomes=[]; moods=[]
    for k in SLOTS:
        obs=[r for r in current if slot(r.meta)==k]
        rec=chosen.get(k)
        notes=[i.meta['exclusion_reason'] for i in obs if not i.meta['selected']]
        status=MISS if not obs else CHECK if not rec or any(not e.startswith('duplicate_export_of:') for e in notes) else PASS
        if rec and rec.issues:status=CHECK
        if rec and (not np.isfinite(rec.meta['duration_s']) or abs(rec.meta['duration_s']-(600 if k.startswith('run') else 300))>15):
            status=CHECK
            notes.append('duration_outside_expected_window')
        a=rec.meta if rec else {}
        cov=dict(slot=k,expected='91' if task=='sst' and k.startswith('run') else 'timed',
                 files=len(obs),copies=sum(e.startswith('duplicate_export_of:') for e in notes),
                 trials=a.get('trial_count'),seconds=a.get('duration_s'),status=status,
                 detail=', '.join(dict.fromkeys([e.split(':')[0] for e in notes]+(rec.issues if rec else []))))
        coverage.append(cov)
        if not rec:continue
        if not k.startswith('run'):continue
        try:
            if task=='bandit':
                frame,z=score_bandit(rec)
                if z['missing_rt']:cov.update(status=CHECK,detail=cov['detail']+' missing valid RT')
            else:
                frame=scored[a['source_file']]
                z=stop_metrics(frame,counts)
                if z['reasons'].replace('person_under_50_stops','').strip(';') or z['slowing_ms']>150:
                    cov.update(status=CHECK,detail=cov['detail']+' inspect race, timing or slowing')
            frames[k]=frame
            metrics.append(dict(slot=k,**z))
        except (ValueError,KeyError,TypeError,IndexError,ZeroDivisionError) as exc:
            cov.update(status=CHECK,detail='Scoring unavailable. Verify schema and event fields. '+type(exc).__name__)
        try:
            f=rec.data.replace('',np.nan)
            for j in range(1,11):
                c='panas_rating_'+str(j);f[c]=pd.to_numeric(f[c],errors='coerce')
            complete=mood(f)['panas_ok']
        except (KeyError,ValueError,TypeError):complete=False
        moods.append(dict(slot=k,ten_items=PASS if complete else CHECK))
    if any(slot(r.meta) not in SLOTS for r in current):issues.append('Unexpected run or phase. Check inventory.')
    active=[c['status'] for c in coverage if c['slot'].startswith('run')]
    technical=MISS if MISS in active else CHECK if issues or CHECK in active else PASS
    if frames:
        pooled=pd.concat(frames.values(),ignore_index=True)
        if task=='bandit':
            out=bandit_visit(pooled)
            outcomes=[out]
            if out['reasons']:technical=CHECK
        else:
            outcomes=[dict(usable_stops_in_checkout=counts,**stop_metrics(pooled,counts))]
    eligible=PEND if not frames or (task=='sst' and counts<50) else PASS
    if technical!=PASS or (task=='sst' and any(z['reasons'].replace('person_under_50_stops','').strip(';') for z in metrics)):
        eligible=CHECK if frames else PEND
    if eligible!=PASS and task=='sst':
        for row in metrics+outcomes:row['eligible_ssrt_ms']=np.nan
    qc,timing,delivery,channels=eeg(root,files,chosen,task,quick)
    incomplete=technical!=PASS or quick or any(r['status']!=PASS for r in timing) or any(c['status']!=PASS for c in coverage+qc) or any(
        m['ten_items']!=PASS for m in moods) or any(x['coverage']!=PASS for x in delivery)
    summary=dict(active_behavior=technical,behavior_screen=eligible,completeness='INCOMPLETE / REVIEW' if incomplete else 'QA COMPLETE',
                 delivery=PEND)
    summary.update(scored_runs=len(frames),active_trials=sum(len(f) for f in frames.values()),
                   equivalent_copies=sum(c['copies'] for c in coverage),eeg_files=sum('file' in r for r in qc),
                   event_reviews=sum(r['status']==CHECK for r in timing),sidecars=sum(r['sidecars'] for r in delivery),
                   complete_questionnaires=sum(r['ten_items']==PASS for r in moods))
    tables=dict(coverage=coverage,metrics=metrics,visit=outcomes,mood=moods,signal=qc,events=timing,metadata=delivery,
                channels=channels,history=history,issues=[dict(note=x) for x in sorted(set(issues))],
                inventory=[{k:r.meta[k] for k in ['source_file','selected','exclusion_reason','trial_count','qc_flags','semantic_sha256']} for r in records]+rejected)
    return summary,tables,frames
