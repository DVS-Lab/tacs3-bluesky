"""Withheld waveform and known-source challenges. Never used to select cutoffs."""
import json
import numpy as np
import pandas as pd
from scipy import signal
from common import OUT, load, VISIT
from events import screening,local_windows,T,BASE,SCORE
from spectra import spectrum,periodic
from carriers import pair
from pipeline_core import assess_epoch


def record(raw,names,centers):
    seg,mask,fp,source,ok,high,power,refs,fp_idx,f3,y,loc,locfp=screening(raw,names,500)
    out=[]
    for c in centers:
        ix=c+np.arange(-250,501)
        status,waves=assess_epoch(seg,c)
        def score(v):
            return v[SCORE].mean()-v[BASE].mean()
        unref=seg['original_filtered'][ix]
        low=unref[:,f3]-unref[:,refs].mean(1)
        out.append(dict(seg_pass=ok and status['pass'] and not mask[ix].any(),
            seg_score=score(waves['reflect']) if status['pass'] else np.nan,
            local_pass=ok and local_windows(y[ix],refs) and not loc[ix].any(),
            both_pass=ok and local_windows(y[ix],refs) and not locfp[ix].any() and not loc[ix].any(),
            fp_pass=ok and local_windows(y[ix],refs) and not locfp[ix].any(),
            local_score=score(high[ix]),continuous_score=score(low),source=source))
    return pd.DataFrame(out)


def inject():
    # Sample by content hash, independent of outcomes, amplitude or artifact masks.
    jobs={j['id']:j for j in json.loads((OUT/'jobs.json').read_text())['jobs']}
    q=load('erp_inputs.csv').merge(load('visits.csv').query('~date_conflict'),on=VISIT)
    ids=q.query('task=="bandit" and global_ok==True').sort_values('sha256').recording.unique()[:18]
    results=[]
    centers=np.arange(35,94,14)*500
    for rid in list(ids)+['synthetic_background']:
        if rid=='synthetic_background':
            raw=np.random.default_rng(451).normal(0,4,(62500,8))
            t=np.arange(len(raw))/500
            fs,names=500,['F3','Fp1','FCz','FT7','F4','P4','P3','EXT']
        else:
            raw,t,fs,names,_,_=pair(jobs[rid])
        if len(t)<125*fs: continue
        x=raw[:62500]
        clean=record(x,names,centers)
        for mode in ['frontal_erp','cheek_spread','fp1_spread','drift']:
            y=x.copy()
            for center in centers:
                sec=(np.arange(len(x))-center)/fs
                pulse=np.exp(-.5*((sec-.3)/.07)**2)
                if mode=='frontal_erp':
                    y[:,names.index('F3')]+=6*pulse
                elif mode=='drift':
                    y[:,names.index('F3')]+=400*np.exp(-.5*((sec-.5)/1.5)**2)
                else:
                    y[:,names.index('F3')]+=35*pulse
                    y[:,names.index('FCz')]+=15*pulse
                    y[:,names.index('Fp1')]+=(140 if mode=='fp1_spread' else 15)*pulse
                    y[:,7]+=(140 if mode=='cheek_spread' else 15)*pulse
            after=record(y,names,centers)
            target=5*np.exp(-.5*((T-.3)/.07)**2)
            truth=(target[SCORE].mean()-target[BASE].mean()) if mode=='frontal_erp' else 0
            for method in ['local','fp','both','seg']:
                col='local_score' if method in ('fp','both') else method+'_score'
                for i in clean.index:
                    results.append(dict(recording=rid,center=centers[i],mode=mode,method=method,
                        before=clean.loc[i,method+'_pass'],after=after.loc[i,method+'_pass'],
                        target=truth,change=after.loc[i,col]-clean.loc[i,col],
                        error=after.loc[i,col]-clean.loc[i,col]-truth))
    pd.DataFrame(results).to_csv(OUT/'injections.csv',index=False)


def synthetic():
    rng=np.random.default_rng(202612)
    rows=[]
    names=['F3','Fp1','FCz','FT7','F4','P4','P3','EXT']
    for i in range(24):
        n=60000
        t=np.arange(n)/500
        # Stationary pink background with no periodic component.
        f=np.fft.rfftfreq(n,.002)
        noise=np.fft.irfft(np.fft.rfft(rng.normal(size=(n,8)),axis=0)/np.sqrt(np.maximum(f,.25))[:,None],axis=0)
        noise*=6/noise.std()
        for mode in ['pink_noise','oscillation']:
            x=noise.copy()
            if mode=='oscillation':
                for hz in (6,21):
                    burst=signal.sosfiltfilt(signal.butter(2,[hz-.75,hz+.75],btype='bandpass',fs=500,output='sos'),rng.normal(size=n))
                    x[:,[0,2,4]]+=(burst/burst.std()*4)[:,None]
            rows.append(dict(mode=mode,replicate=i,**spectrum(x,500,names)))
    pd.DataFrame(rows).to_csv(OUT/'spectral_challenge.csv',index=False)


if __name__=='__main__':
    inject()
    synthetic()
