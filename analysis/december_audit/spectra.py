"""Compare historical task TFRs with periodic peaks on the same verified inputs."""
from concurrent.futures import ProcessPoolExecutor
import importlib.util
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import signal
from specparam import SpectralModel
from common import ROOT, OUT, VISIT, load
from carriers import io, pair, engine
from inventory import parse


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'analysis'/path)
    m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    return m


avi=module('Avi theta_beta_analysis/frequency_analysis.py','avi')
jamie=module('Jamie theta_beta_analysis/theta_beta_full_visit_pooled.py','jamie')
core,config=engine('v14')
cfg=config['preprocessing']
REF=['F3','FCz','FT7','F4','P4','P3']
BANDS={'theta':(4,8),'beta':(13,30),'alpha':(8,13)}


def base(job):
    return dict(recording=job['id'],participant=job['subject'],session=str(job['session']),
                collection_date=parse(job['eeg'])['collection_date'] if job['eeg'] else '',
                phase=job['phase'],task=job['task'],source_file=job['eeg'],sha256=job['sha256'].get('eeg'))


def periodic(f,p):
    model=SpectralModel(peak_width_limits=[1.,8.],max_n_peaks=6,min_peak_height=.05,
                        aperiodic_mode='fixed',verbose=False)
    model.fit(f,p,freq_range=[2,40])
    peaks=model.peak_params_
    return {band:max([(v[1],v[0]) for v in peaks if lo<v[0]<hi],default=(0,np.nan))[1]
            for band,(lo,hi) in BANDS.items()}


def spectrum(raw,fs,names):
    idx=[names.index(i) for i in REF]
    y=signal.sosfiltfilt(signal.butter(4,[1,45],fs=fs,btype='band',output='sos'),raw[:,idx],axis=0)
    y=y-y.mean(1,keepdims=True)
    n=int(4*fs)
    w=y[:len(y)//n*n].reshape(-1,n,len(idx))
    leave=(np.ptp(w,axis=1)>150)|(w.std(1)<.1)|(np.abs(np.diff(w,axis=1)).max(1)>75)
    keep=~leave.any(1)
    result=dict(n_windows=len(w),n_clean=int(keep.sum()),spectrum_status='low_yield')
    if keep.sum()<10: return result
    f,p=signal.periodogram(w[keep],fs,window='hann',axis=1)
    frontal=p[:,:,[0,1,3]].mean(2)
    ps=periodic(f,frontal.mean(0))
    alpha=periodic(f,p[:,:,4:].mean((0,2)))['alpha']
    result.update(spectrum_status='fit',posterior_alpha=alpha)
    halves=[periodic(f,x.mean(0)) for x in np.array_split(frontal,2)]
    for band,tol in [('theta',1),('beta',3)]:
        a,b=[h[band] for h in halves]
        result[band+'_hz']=ps[band]
        result[band+'_first']=a
        result[band+'_last']=b
        result[band+'_repeat']=np.isfinite(ps[band]) and abs(a-b)<=tol and max(abs(a-ps[band]),abs(b-ps[band]))<=tol
        result[band+'_route']='periodic' if np.isfinite(ps[band]) else (
            'IAF_minus_5' if band=='theta' and np.isfinite(alpha) else 'fixed_fallback')
        lo,hi=BANDS[band]
        result[band+'_uv2']=frontal[:,(f>=lo)&(f<hi)].sum(1).mean()*(f[1]-f[0])
    return result


def legacy_peak(freqs,psd,band=avi.SPECPARAM_THETA_BAND,freq_range=avi.SPECPARAM_FIT_RANGE):
    # SpectralModel 2.0.0rc3 exposes peak_params_ instead of results.params.periodic.
    m=SpectralModel(peak_width_limits=[1.,8.],max_n_peaks=6,min_peak_height=.05,
                    aperiodic_mode='fixed',verbose=False)
    m.fit(freqs,psd,freq_range=list(freq_range))
    return max([(p,cf) for cf,p,w in m.peak_params_ if band[0]<=cf<=band[1]],default=(0,np.nan))[1]


avi.specparam_band_peak=jamie.specparam_band_peak=legacy_peak


def angles(tfr,times,task,band,long=False):
    if band=='theta':
        baseline=avi.FEEDBACK_BASELINE
        window=jamie.FEEDBACK_ANALYSIS if long else avi.FEEDBACK_ANALYSIS
        freq=avi.THETA_FREQS
    else:
        baseline=avi.SST_BASELINE if task=='sst' else avi.DECISION_BASELINE
        window=avi.SST_ANALYSIS if task=='sst' else avi.DECISION_ANALYSIS
        freq=avi.DECISION_FREQS
    db=avi.baseline_correct_db(tfr,times,baseline)
    spectrum=db[:,(times>=window[0])&(times<=window[1])].mean(1)
    return avi.find_peak(freq,spectrum,'max' if band=='theta' else 'min')


def process(job):
    row=base(job)
    outputs=[]
    try:
        raw,t,fs,names,table,clock=pair(job)
    except io.InputError as exc:
        return dict(row,input_error=str(exc)),outputs
    if fs!=500 or not set(REF).issubset(names) or not np.isfinite(raw).all():
        return dict(row,input_error='montage_or_samples'),outputs
    try:
        row.update(spectrum(raw,fs,names))
    except (ValueError,RuntimeError,FloatingPointError) as exc:
        row['spectrum_status']=type(exc).__name__
    if names[:7]!=['F3','Fp1','FCz','FT7','F4','P4','P3'] or job['clock_domain']!='unix':
        return dict(row,input_error='nonstandard_for_legacy'),outputs
    clean=avi.preprocess(raw,fs,jamie.REF_IDX)
    task=job['task']
    for band in (['theta','beta'] if task=='bandit' else ['beta']):
        col,epoch=(avi.SST_EVENT_COL,avi.SST_EPOCH) if task=='sst' else (
                   (avi.FEEDBACK_EVENT_COL,avi.FEEDBACK_EPOCH) if band=='theta' else
                   (avi.DECISION_EVENT_COL,avi.DECISION_EPOCH))
        out=dict(base(job),band=band,column=col)
        outputs.append(out)
        if col not in table:
            out['error']='missing_column'
            continue
        stamps=pd.to_numeric(table[col],errors='coerce').dropna().to_numpy()
        logs=[dict(event_sec=s/1000,eligible=True,event_column=col) for s in stamps]
        try:
            out.update(io.alignment_qc(logs,table,t,cfg))
        except io.InputError as exc:
            out.update(error=str(exc),**exc.diagnostics)
            continue
        ep,times=avi.epoch_from_unix(clean,t*1000,fs,stamps,*epoch,reject_ch_idx=jamie.REF_IDX)
        out.update(n=len(ep),available=len(stamps))
        if not len(ep): continue
        freqs=avi.THETA_FREQS if band=='theta' else avi.DECISION_FREQS
        power=jamie.morlet_tfr(ep,fs,freqs,ch_idx=jamie.FRONTAL_IDX)
        out['avi_hz'],out['avi_db'],out['avi_edge']=angles(power,times,task,band)
        if band=='theta':
            out['avi_event_spec_hz']=avi.theta_specparam_analysis(ep,times,fs,jamie.FRONTAL_IDX)
            out['avi_iaf_hz']=avi.iaf_minus_5_analysis(clean,fs,[5,6])
        if task=='bandit':
            np.savez(OUT/'power'/(job['id']+band),power=power,times=times)
            if len(ep)>=jamie.MIN_EPOCHS:
                out['jamie_hz'],out['jamie_db'],out['jamie_edge']=angles(power,times,task,band,True)
                if band=='theta':
                    out['jamie_event_spec_hz']=jamie.theta_specparam_analysis(ep,times,fs,jamie.FRONTAL_IDX)
    return row,outputs


def main():
    (OUT/'power').mkdir(exist_ok=True)
    jobs=json.loads((OUT/'jobs.json').read_text())['jobs']
    rows=[]
    results=[]
    with ProcessPoolExecutor(max_workers=3) as pool:
        for i,(row,records) in enumerate(pool.map(process,jobs)):
            if i%25==0: print(i,flush=True)
            rows.append(row)
            results.extend(records)
    d=pd.DataFrame(rows)
    d.to_csv(OUT/'spectra.csv',index=False)
    t=pd.DataFrame(results)
    for tag,field in [('1p3','avi_hz'),('1p5','jamie_hz')]:
        batch=pd.read_csv(ROOT/f'analysis/Avi theta_beta_analysis/batch_theta_beta_results_{tag}.csv')
        batch=batch[~batch.participant_session.duplicated(False)].set_index('participant_session')
        def lookup(r):
            key=r.participant+'-ses'+r.session
            col=f'{r.task}_{r.phase}_{r.band}_tfr'
            return pd.to_numeric(batch.loc[key,col],errors='coerce') if key in batch.index and col in batch else np.nan
        t[tag+'_batch']=t.apply(lookup,axis=1)
        t[tag+'_difference']=t[field]-t[tag+'_batch']
    t.to_csv(OUT/'tfr.csv',index=False)
    pooled=[]
    for key,g in t.query('task=="bandit" and n>0').groupby(VISIT+['band']):
        if len(g)!=2 or set(g.phase)!={'pre','post'} or g.n.sum()<jamie.MIN_EPOCHS: continue
        powers=[]
        for h in g.itertuples():
            with np.load(OUT/'power'/(h.recording+h.band+'.npz')) as state:
                powers.append(state['power'])
                times=state['times']
        hz,db,edge=angles(np.average(powers,axis=0,weights=g.n),times,'bandit',key[-1],True)
        pooled.append(dict(zip(VISIT+['band'],key),pooled_hz=hz,edge=edge,db=db,n=g.n.sum(),
                    pre_hz=g.loc[g.phase=='pre','jamie_hz'].iloc[0],post_hz=g.loc[g.phase=='post','jamie_hz'].iloc[0],
                    recordings='|'.join(g.recording)))
    pd.DataFrame(pooled).to_csv(OUT/'pooled.csv',index=False)
    print(d.spectrum_status.value_counts(),t.groupby(['task','band']).avi_hz.count(),len(pooled))


if __name__=='__main__':
    main()
