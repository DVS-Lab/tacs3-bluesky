"""Describe the spatial structure hidden by high median correlation."""
from base import *
import numpy as np
import pandas as pd
from scipy import signal


def main():
    verify()
    d=read('reference.csv')
    checks=read('channel1.csv')
    dates=checks.groupby(['participant','day']).ever.agg(['size','sum']).reset_index().rename(columns={'day':'date'})
    rows=[]
    for r in d.itertuples():
        names=['F3','FCz','F4','FT7','P3','P4']
        data=pd.read_csv(ROOT/r.source_file,sep=r'\s+',header=None,usecols=range(8),dtype=float).to_numpy()*.001
        indices=[r.layout.split(',').index(k) for k in names]
        y=signal.sosfiltfilt(signal.butter(4,[1,45],btype='bandpass',fs=500,output='sos'),data[:,indices],axis=0)
        corr=np.corrcoef(y.T)
        sd=y.std(0)
        j=int(np.argmax(sd))
        other=np.arange(6)!=j
        reduced=y[:,other]
        var=reduced.var(0).mean()
        ref=reduced.mean(1,keepdims=True)
        freq,dens=signal.welch(y,500,axis=0,nperseg=2000)
        f3_rel=sd[0]/np.median(sd[1:])
        f3_link=np.median(corr[0,1:])
        ys=np.split(y[:len(y)//5000*5000],len(y)//5000)
        def flag(u):
            return np.std(u[:,0])>4*np.median(u[:,1:].std(0)) and np.median(np.corrcoef(u.T)[0,1:])<-.8
        rows.append(dict(recording=r.recording,ratio=r.ratio,filtered_r=r.filtered_r,
             participant=r.participant,date=r.date,opposed=flag(y),f3_relative=f3_rel,f3_link=f3_link,
             ten_sec_fraction=np.mean([flag(u) for u in ys]),
             strongest=names[j],relative_sd=sd[j]/np.median(sd[other]),
             strongest_uv=sd[j],median_uv=np.median(sd[other]),median_link=np.median(corr[j,other]),
             negative_pairs=int((corr[np.triu_indices(6,1)]<0).sum()),
             remaining_ratio=(reduced-ref).var(0).mean()/var,peak=freq[dens[:,j].argmax()],
             max_hz_share=dens[:,j].max()/dens[:,j].sum()))
    w=pd.DataFrame(rows).merge(dates,on=['participant','date'],how='left',validate='many_to_one')
    w.to_csv(PRIVATE/'spatial_modes.csv',index=False)
    a=w.groupby(['participant','date']).agg(opposed=('opposed','max'),any_window=('ten_sec_fraction','max'),checks=('size','first'),flagged=('sum','first')).reset_index()
    a.to_csv(PRIVATE/'reference_dates.csv',index=False)
    print(pd.crosstab(w.opposed,w.filtered_r>.9))
    print(pd.crosstab(a.opposed,np.select([a.checks.isna(),a.flagged>0],['no_check','sentinel'],default='other')))
    print(w.query('opposed')[['f3_relative','f3_link','ten_sec_fraction','ratio']].round(3).to_string(index=False))
    print(a.groupby(a.date>'2026-11-18').agg(n=('date','size'),opposed=('opposed','sum'),any_fraction=('any_window','mean')))


if __name__=='__main__':main()
