"""Offline F3 on verified software clocks. No condition labels enter trial decisions."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np
import pandas as pd
from scipy import signal
from common import OUT, ROOT, VISIT, load
from carriers import pair, io, cases
from pipeline_core import process_record, assess_epoch, CONFIG, supplementary_ocular_events
from spectra import base, REF, core, cfg

T=np.arange(-250,501)/500
BASE=(T>=-.2)&(T<0)
SCORE=(T>=.2)&(T<.4)
POWER=(T>=.2)&(T<.5)
POWER_BASE=(T>=-.45)&(T<-.15)
METHODS=['cheek_first','fp1_only','no_ocular','common','one_hz','acquisition','seven','local_1hz','local_fp1','local_native','local_seven','local_01hz','local_both']


def screening(raw,names,fs):
    refs=[names.index(c) for c in REF]
    roi=[names.index(c) for c in ['F3','FCz','F4']]
    fp=names.index('Fp1')
    f3=names.index('F3')
    seg=process_record(raw,fs,names)
    y=signal.sosfiltfilt(signal.butter(4,[1,30],btype='bandpass',fs=fs,output='sos'),raw,axis=0)
    yref=y-y[:,refs].mean(1,keepdims=True)
    original=seg['original_filtered']
    fixed=original[:,f3]-original[:,refs].mean(1)
    theta=signal.sosfiltfilt(signal.butter(3,[4,8],fs=fs,btype='bandpass',output='sos'),fixed)
    power=abs(signal.hilbert(theta))**2
    global_ok=all(core.bad_window_fraction(original[:,j],round(2*fs),cfg)<=.2 for j in refs)
    src=core.select_ocular_source(y,fs,names,cfg,raw)
    proxy=core.select_ocular_source(y,fs,['unused' if c in ('EXT','EOG1') else c for c in names],cfg,raw)
    slow=supplementary_ocular_events(original,fs,names)
    def mask(source,short=False):
        bad=np.zeros(len(y),bool)
        if source.index is None:
            return ~bad
        events,_,_=core.ocular_screen(yref,y,fs,names,roi,cfg,raw,source)
        for o in (events if short else events+slow):
            if o['roi_spread_channels']:
                pad=round((.5 if short else CONFIG['ocular_local_buffer_sec'])*fs)
                bad[max(0,o['start']-pad):o['stop']+pad]=True
        for a in range(0,len(y),round(2*fs)):
            x=y[a:a+round(2*fs),source.index]
            if len(x)<2 or np.std(x)<.1 or np.ptp(x)>150 or np.max(abs(np.diff(x)))>75:
                bad[a:a+len(x)]=True
        return bad
    return seg,mask(src),mask(proxy),src.status,global_ok,yref[:,f3],power,refs,fp,f3,y,mask(src,True),mask(proxy,True)


def trial_stream(job,table,t):
    checks=[]
    for case in cases(job):
        if job['task']=='bandit' and not case.startswith('feedback'): continue
        check=dict(base(job),event=case)
        checks.append(check)
        try:
            logs=io.select_events(table,job['task'],case,job['clock_domain'],job)
            check.update(io.alignment_qc(logs,table,t,cfg))
        except io.InputError as exc:
            check.update(error=str(exc),**exc.diagnostics)
            continue
        accepted=[]
        for item in logs:
            if not item['eligible'] or item['event_sec'] is None: continue
            row=table.iloc[item['row']-1]
            kind=str(row.outcome).lower() if job['task']=='bandit' else (
                'go_correct' if case=='response_beta_erd' else 'stop_success' if case.startswith('stop_success') else 'stop_failure')
            issue=''
            if kind.startswith('stop'):
                # The task logger can fill missing times by adding planned SSD.
                # Withhold indistinguishable calculated timestamps and pre-display errors.
                onset=io.number(row.get('stim_onset_unix_time'))
                delay=io.number(row.get('ssd'))
                rt=io.number(row.get('rt'))
                if onset is None or delay is None: issue='no_delay_check'
                else:
                    elapsed=item['event_sec']-onset/1000
                    if abs(elapsed-delay)<.00001: issue='could_be_scheduled_time'
                    elif not 0<elapsed<1 or abs(elapsed-delay)>.05: issue='stop_time_inconsistent'
                    elif kind=='stop_failure' and (rt is None or rt<elapsed): issue='early_or_missing_response'
            accepted.append((item['row'],kind,item['event_sec'],issue))
        check['eligible']=len(accepted)
        check['trials']=accepted
    return checks


def local_windows(y,refs):
    z=y[:,refs]
    return (np.ptp(z,axis=0).max()<=150 and np.max(abs(np.diff(z,axis=0)))<=75
            and np.min(z.std(0))>=.1 and np.ptp(z[:,0]-z.mean(1))<=150)


def process(job):
    r=base(job)
    try:
        raw,t,fs,names,table,clock=pair(job)
    except io.InputError as exc:
        return [dict(r,error=str(exc))],[],[]
    if fs!=500 or not set(REF+['Fp1']).issubset(names) or not np.isfinite(raw).all():
        return [dict(r,error='montage_or_samples')],[],[]
    checks=trial_stream(job,table,t)
    items=[x for row in checks for x in row.pop('trials',[])]
    if not items: return checks,[],[]
    seg,cheek,fp1,source,ok,high,power,refs,fp,f3,y,local,loc_fp=screening(raw,names,fs)
    for row in checks: row.update(ocular=source,global_ok=ok)
    scores=[]
    waves=[]
    samples=np.arange(len(t))
    for number,kind,event,issue in items:
        center=np.searchsorted(t,event)
        result=dict(recording=job['id'],trial=number,kind=kind,event_sec=event)
        scores.append(result)
        if not issue and (event-.5<t[0]+30 or event+1>t[-1]-30): issue='source_edge_guard'
        if not issue:
            pos=np.interp(event+T,t,samples)
            lo,hi=int(np.floor(pos[0])),int(np.ceil(pos[-1]))+1
            local_result=local_windows(y[lo:hi],refs)
            if ok and local_result:
                a=seg['original_filtered'][lo:hi]
                alt=[high[lo:hi],high[lo:hi],y[lo:hi,f3],y[lo:hi,f3]-y[lo:hi][:,refs+[fp]].mean(1),
                     a[:,f3]-a[:,refs].mean(1),high[lo:hi]]
                for label,w in zip(METHODS[7:],alt):
                    if label=='local_both' and loc_fp[lo:hi].any(): continue
                    if not (loc_fp if label=='local_fp1' else local)[lo:hi].any():
                        v=np.interp(pos,samples[lo:hi],w)
                        p=np.interp(pos,samples[lo:hi],power[lo:hi])
                        db=10*np.log10(max(1.e-15,p[POWER].mean())/max(1.e-15,p[POWER_BASE].mean()))
                        waves.append((kind,label,v-v[BASE].mean(),db))
                        result[label]=True
            info,epochs=assess_epoch(seg,center,sample_positions=pos,epoch_times=T)
            issue=info['reason']
            if not issue and not ok: issue='global_reference'
        result['issue']=issue
        if issue: continue
        lo,hi=int(np.floor(pos[0])),int(np.ceil(pos[-1]))+1
        cp,fp_ok=not cheek[lo:hi].any(),not fp1[lo:hi].any()
        result.update(cheek_keep=cp,fp_keep=fp_ok)
        x=seg['arrays']['reflect'][lo:hi]
        take=lambda a:np.interp(pos,samples[lo:hi],a)
        primary=epochs['reflect']
        arr=[primary]*4+[take(high[lo:hi]),take(x[:,f3]),take(x[:,f3]-x[:,refs+[fp]].mean(1))]
        p=take(power[lo:hi])
        db=10*np.log10(max(1.e-15,p[POWER].mean())/max(1.e-15,p[POWER_BASE].mean()))
        for method,keep,w in zip(METHODS,[cp,fp_ok,True,cp and fp_ok,cp and fp_ok,cp and fp_ok,cp and fp_ok],arr):
            if keep:
                v=w-w[BASE].mean()
                waves.append((kind,method,v,db))
    averages=[]
    for kind in sorted({w[0] for w in waves}):
        for method in METHODS:
            trials=[w for w in waves if w[0]==kind and w[1]==method]
            if not trials: continue
            vals=np.stack([w[2] for w in trials])
            mean=vals.mean(0)
            averages.append((dict(r,method=method,kind=kind,n=len(vals),response_uv=mean[SCORE].mean(),
                        theta_db=np.mean([w[3] for w in trials]) if method in ['cheek_first','local_1hz'] else np.nan,
                        baseline_rms_uv=np.sqrt((mean[BASE]**2).mean()),trial_score_sd=vals[:,SCORE].mean(1).std(),
                        split_difference_uv=np.nan if len(vals)<2 else
                        vals[::2,SCORE].mean()-vals[1::2,SCORE].mean()),mean))
    return checks,scores,averages


def main():
    jobs=json.loads((OUT/'jobs.json').read_text())['jobs']
    checks,exclusions,averages=[],[],[]
    with ProcessPoolExecutor(max_workers=3) as pool:
        for i,(c,e,a) in enumerate(pool.map(process,jobs)):
            checks.extend(c)
            exclusions.extend(e)
            averages.extend(a)
            if i%25==0: print(i,flush=True)
    pd.DataFrame(checks).to_csv(OUT/'erp_inputs.csv',index=False)
    pd.DataFrame(exclusions).to_csv(OUT/'erp_trials.csv',index=False)
    d=pd.DataFrame([r for r,w in averages])
    d['wave_index']=np.arange(len(d))
    d.to_csv(OUT/'erp_means.csv',index=False)
    np.savez(OUT/'waves.npz',wave=np.stack([w for r,w in averages]),times=T)
    print(d[d.n>=10].groupby(['method','kind']).size().unstack())


if __name__=='__main__':
    main()
