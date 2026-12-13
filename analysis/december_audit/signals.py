"""Recording-first audit, independent of behavior and event eligibility."""
import re
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import signal
from common import ROOT, OUT, sha, load


def field(text,label,default=''):
    match=re.search(r'^\s*'+re.escape(label)+r':[ \t]*([^\r\n]+)',text,re.M)
    return match[1].strip() if match else default


def spatial(x):
    good=x[:,np.std(x,axis=0)>.1]
    if good.shape[1]<2:
        return np.nan,np.nan,np.nan
    corr=np.corrcoef(good.T)
    eig=np.maximum(np.linalg.eigvalsh(corr),0)
    shares=eig[eig>0]/eig.sum()
    return (np.median(corr[np.triu_indices(len(corr),1)]),
            np.exp(-np.sum(shares*np.log(shares))),shares[-1])


def audit(item):
    path,info=item
    p=ROOT/path
    data=pd.read_csv(p,sep=r'\s+',header=None,dtype=float).to_numpy()
    row=dict(source_file=path,rows=len(data),columns=data.shape[1],info=info)
    if data.shape[1]!=13 or not len(data):
        return dict(row,status='unsupported_layout'),[]
    x=data[:,:8]
    t=data[:,-1]
    row.update(first_ms=t[0],last_ms=t[-1],markers_255=int((data[:,-2]==255).sum()),
        nonincreasing=int((np.diff(t)<=0).sum()),gaps=int((np.diff(t)>3).sum()),
        empirical_hz=1000/np.median(np.diff(t)) if len(t)>1 and np.median(np.diff(t))>0 else np.nan,
        nonfinite=int((~np.isfinite(x)).sum()),flat_native=int((np.ptp(x,axis=0)==0).sum()))
    if not info:
        return dict(row,status='no_unique_metadata'),[]
    text=(ROOT/info).read_text(errors='replace')
    labels=re.findall(r'Channel\s+\d+:\s*(\S+)',text.partition('EEG montage:')[2].split('Accelerometer')[0])
    row.update(labels=','.join(labels),units=field(text,'EEG units'),rate=field(text,'EEG sampling rate'),
               declared=field(text,'Number of EEG channels'),reference_filter=field(text,'Reference filter status'),
               packet_loss=field(text,'Number of packets lost'),device_class=field(text,'Device class'),
               metadata_rows=field(text,'Number of records of EEG'),metadata_start=field(text,'StartDate (firstEEGtimestamp)'))
    if row['units']!='nV' or len(labels)!=8 or not row['rate'].startswith('500 ') or len(data)<2000 or row['nonfinite']:
        return dict(row,status='layout_units_or_length'),[]
    row['status']='checked' if str(len(data))==row['metadata_rows'] and str(int(t[0]))==row['metadata_start'] else 'metadata_disagreement'
    # Interpret all eight exported columns, including nominal stimulation channels, as diagnostic only.
    x=x*1e-3
    fs=500
    y=signal.sosfiltfilt(signal.butter(4,[1,45],btype='bandpass',fs=fs,output='sos'),x,axis=0)
    scalp=[i for i,c in enumerate(labels) if c in ('F3','FCz','F4','P3','P4','FT7')]
    chans=[]
    n=len(x)//1000
    z=x[:1000*n].reshape(n,1000,8)
    w=y[:1000*n].reshape(n,1000,8)
    bad=(np.ptp(w,axis=1)>150) | (np.std(w,axis=1)<.1) | (np.abs(np.diff(w,axis=1)).max(axis=1)>75)
    f,psd=signal.welch(y,fs,nperseg=1000,axis=0)
    for i,label in enumerate(labels):
        # Repeated extrema are a clipping proxy. NIC analogue limits are unknown.
        a=x[:,i]
        rail=(a==a.max())|(a==a.min())
        chans.append(dict(source_file=path,channel=i+1,label=label,range_uv=np.ptp(a),
            flat_share=np.mean(np.std(w[:,:,i],axis=1)<.1),bad_share=bad[:,i].mean(),
            repeated_extreme_share=np.mean(rail[:-1]&rail[1:]),median_absolute_drift_uv_sec=np.median(abs(np.diff(z[:,:,i].mean(1))))/2,
            theta_uv2=psd[(f>=4)&(f<8),i].sum()*.5,beta_uv2=psd[(f>=13)&(f<30),i].sum()*.5))
    for mode,values in [('raw',x),('filtered',y),('average',y-y[:,scalp].mean(1,keepdims=True))]:
        corr,rank,share=spatial(values[::5,scalp])
        row[mode+'_r']=corr
        row[mode+'_rank']=rank
        row[mode+'_pc1']=share
    row['n_scalp']=len(scalp)
    row['good_scalp']=sum(bad[:,j].mean()<=.2 for j in scalp)
    row['all_scalp_good_share']=(~bad[:,scalp].any(axis=1)).mean()
    return row,chans


def main():
    inv=load('sources.csv')
    eeg=inv[inv.kind=='eeg'].copy()
    info=set(inv[inv.kind=='device_record'].source_file)
    todo=[]
    for digest,g in eeg.groupby('sha256'):
        # Prefer an exact sibling sidecar for each distinct byte stream.
        pairs=[(p,str(Path(p).with_suffix('.info'))) for p in g.source_file]
        matches=[(p,q) for p,q in pairs if q in info]
        todo.append(matches[0] if matches else (pairs[0][0],None))
    records,channels=[],[]
    with ProcessPoolExecutor(max_workers=3) as pool:
        for i,(r,c) in enumerate(pool.map(audit,todo,chunksize=2)):
            records.append(r)
            channels.extend(c)
            if i%50==0: print(i+1,flush=True)
    d=pd.DataFrame(records).merge(eeg,on='source_file',validate='one_to_one')
    d.to_csv(OUT/'eeg_quality.csv',index=False)
    pd.DataFrame(channels).to_csv(OUT/'channel_quality.csv',index=False)
    print(d.status.value_counts(),d.labels.value_counts())


if __name__=='__main__':
    main()
