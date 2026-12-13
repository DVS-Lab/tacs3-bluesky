"""Matched trials and recordings only. No new frequency search or assignments."""
from base import *
from concurrent.futures import ProcessPoolExecutor
import json
import ast
import numpy as np
import pandas as pd
from scipy import signal
from spectra import pair, core, config


def one(item):
    job,records=item
    raw,t,fs,names,events,clock=pair(job)
    pre=config['preprocessing']
    _,y,roi,refs,qc=core.preprocess(raw,fs,names,pre)
    a=y[:,roi]
    alts={'replay':a-y[:,refs].mean(1,keepdims=True),'native':a,
          'posterior':a-y[:,[names.index('P3'),names.index('P4')]].mean(1,keepdims=True)}
    low=signal.sosfiltfilt(signal.butter(4,[.3,40],fs=fs,btype='bandpass',output='sos'),raw,axis=0)
    alts['low']=low[:,roi]-low[:,refs].mean(1,keepdims=True)
    ret=[]
    for row in records:
        spec=dict(config['estimands'][row['event']])
        lo,hi=spec['band_hz']
        spec['grid_hz']=[lo,hi,spec['grid_hz'][-1]]
        logs=pd.read_csv(OUT/'events'/(job['id']+'_'+row['event']+'.csv'),float_precision='round_trip')
        stamp=logs.loc[logs.retained,'event_sec'].to_numpy()
        assert len(stamp)==row['n_retained'] and [names[j] for j in refs]==ast.literal_eval(row['reference_channels'])
        ix=np.minimum(np.searchsorted(t,stamp),len(t)-1)
        ix-=((ix>0)&(abs(t[ix-1]-stamp)<abs(t[ix]-stamp))).astype(int)
        start,end=spec['epoch_sec']
        times=np.arange(round((end-start)*fs))/fs+start
        pos=ix[:,None]+round(start*fs)+np.arange(len(times))[None,:]
        assert pos.min()>=0 and pos.max()<len(y) and abs(t[ix]-stamp).max()<=.01
        # Supplementary local guard on BOTH proxies, independent of effects.
        proxies=y[:,[names.index('Fp1'),7]][pos]
        guard=((np.ptp(proxies,axis=1)<=150)&(proxies.std(1)>=.1)).all(1)
        out={k:row[k] for k in ['recording','participant','session','collection_date','phase','event','band_db','n_retained']}
        out['guard_n']=int(guard.sum())
        for k,m in alts.items():
            epochs=m[pos].transpose(0,2,1)
            _,trials,*_=core.spectra(epochs,times,fs,spec)
            score=trials.mean(1)
            out[k]=score.mean()
            if k=='replay':
                out['guarded']=score[guard].mean() if guard.sum()>=40 and guard.mean()>=.6 else np.nan
                out['robust']=np.median(score)
                out['max_edge_error']=abs(t[ix]-stamp).max()
                out['early']=score[:len(score)//2].mean()
                out['late']=score[len(score)//2:].mean()
        for lag in [-.05,.05]:
            shifted=dict(spec)
            for field in ['analysis_sec','baseline_sec']:
                shifted[field]=[t+lag for t in spec[field]]
            _,scores,*_=core.spectra(alts['replay'][pos].transpose(0,2,1),times,fs,shifted)
            out['minus50' if lag<0 else 'plus50']=scores.mean()
        out['residual']=row['unix_lsl_max_offset_residual_sec']
        out['retained_variance_ratio']=alts['replay'].var(axis=0).mean()/a.var(axis=0).mean()
        ret.append(out)
    return ret


def main():
    verify()
    links=load('recording_links.csv').query("status=='one_recorded_match'")
    c=load('carriers.csv').query("method=='v14' and task=='bandit' and stage=='unstable_or_absent'")
    c=c.merge(links[['recording','participant','collection_date']],on='recording',validate='many_to_one')
    jobs={r['id']:r for r in json.loads((OUT/'jobs.json').read_text())['jobs']}
    items=[(jobs[k],g.to_dict('records')) for k,g in c.groupby('recording')]
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=[]
        for i,r in enumerate(pool.map(one,items)):
            rows+=r
            if i%10==0: print(i,flush=True)
    d=pd.DataFrame(rows)
    d.to_csv(PRIVATE/'band_sensitivity.csv',index=False)
    print('replay error',(d.band_db-d.replay).abs().max())
    assert np.allclose(d.band_db,d.replay,atol=1e-6)


if __name__=='__main__':main()
