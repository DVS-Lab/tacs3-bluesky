"""Blinded, enriched native waveform exercise and separate independent rating scorer."""
from base import *
import argparse, hashlib, json, io, base64
import numpy as np
import pandas as pd
from scipy import signal
from matplotlib import pyplot as plt
from signals import spatial

CATS=['blink','drift','shared','plausible']
LABELS=CATS+['mixed','uncertain']
PACK=PRIVATE/'review_packet'


def collect():
    links=load('recording_links.csv').query("status=='one_recorded_match'")
    q=links[['source_file','participant','recording']].merge(load('eeg_quality.csv').drop(columns='participant'),on='source_file')
    rows=[]; library=[]
    for _,r in q.iterrows():
        assert sha(ROOT/r.source_file)==r.sha256
        data=pd.read_csv(ROOT/r.source_file,sep=r'\s+',header=None,usecols=range(8),dtype=float).to_numpy()*.001
        names=r.labels.split(',')
        idx=[names.index(x) for x in ['F3','FCz','F4','FT7','P3','P4','Fp1']]+[7]
        x=data[:,idx]
        filt=signal.sosfiltfilt(signal.butter(4,[1,45],btype='bandpass',fs=500,output='sos'),x,axis=0)
        y=filt[:,:6]
        avg=y-y.mean(1,keepdims=True)
        rows.append(dict(recording=r.recording,participant=r.participant,source_file=r.source_file,filtered_r=r.filtered_r,
                  raw_r=r.raw_r,rank=r.filtered_rank,phase=r.phase,task=r.task,date=r.collection_date,
                  ratio=np.var(avg,axis=0).mean()/np.var(y,axis=0).mean(),f3_ratio=avg[:,0].var()/y[:,0].var(),
                  ref=r.reference_filter,layout=r.labels,bad=r.good_scalp<6))
        n=(len(y)//3000)-2
        z=x[3000:3000*(1+n)].reshape(n,3000,8)
        w=filt[3000:3000*(1+n)].reshape(n,3000,8)
        span=np.ptp(w,axis=1)
        slow=np.ptp(z.reshape(n,12,250,8).mean(2),axis=1)
        corr=np.array([spatial(u[::8,:6])[0] for u in w])
        # Central 6 s, actual acquisition samples. Candidate strata are not labels.
        low=signal.sosfiltfilt(signal.butter(3,[.5,9],fs=500,btype='bandpass',output='sos'),x,axis=0)
        proxy=low[3000:3000*(1+n)].reshape(n,3000,8)[:,:,6:]
        eye=np.ptp(proxy,axis=1)
        ocular=(eye[:,0]>80)&(eye[:,1]>40)
        drift=slow[:,:6].max(1)>200
        shared=corr>.9
        f,dens=signal.welch(w[:,:,4:6],500,nperseg=1000,axis=1)
        peak=dens[:,(f>=8)&(f<13)].mean((1,2))/np.maximum(dens[:,(f>=4)&(f<30)].mean((1,2)),1e-9)
        broad=(span[:,:6].max(1)>150)|(span[:,:6].min(1)<1.)
        detector=np.select([shared,ocular,drift,broad],['shared','blink','drift','mixed'],default='plausible')
        scores=[eye.min(1)/(span[:,:6].mean(1)+10),slow[:,:6].max(1)/(span[:,:6].mean(1)+10),corr,peak]
        valid=[~shared&(eye[:,0]>60)&~broad,~shared&~broad,span[:,:6].min(1)>5,
               (corr<.75)&~broad&(eye.max(1)<70)&~drift]
        for cat,s,mask in zip(CATS,scores,valid):
            if not mask.any():continue
            j=int(np.nanargmax(np.where(mask,s,-np.inf)))
            library.append(dict(recording=r.recording,participant=r.participant,first_sample=(j+1)*3000,
                stratum=cat,score=s[j],detector=detector[j],cheek=eye[j,1]>40,fp1=eye[j,0]>80,
                blink=ocular[j],drift=drift[j],shared=shared[j],broad=broad[j],array=z[j].copy(),filtered=w[j].copy()))
    pd.DataFrame(rows).to_csv(PRIVATE/'reference.csv',index=False)
    return library


def trace(z,code):
    fig,axes=plt.subplots(1,2,figsize=(12,5),layout='constrained')
    for ax,data,title in zip(axes,[z['array'],z['filtered']],['Acquisition • centered by channel','Same samples • 1–45 Hz']):
        data=data-np.median(data,axis=0)
        unit=max(25,25*np.ceil(np.max(abs(data))/25))
        t=np.arange(len(data))/500
        for j in range(8):
            ax.plot(t,7-j+data[:,j]/(2*unit),lw=.55,color='#196787' if j<6 else '#a74b22')
        ax.set(yticks=np.arange(7,-1,-1),yticklabels=['F3','FCz','F4','FT7','P3','P4','Fp1','Cheek'],
               xlim=(0,6),ylim=(-.6,7.6),xlabel=f'Seconds    •    row spacing {2*unit:g} µV',title=title)
        ax.grid(alpha=.18)
        ax.spines[['top','right']].set_visible(False)
    fig.suptitle(code,fontsize=16)
    path=PACK/(code+'.png')
    fig.savefig(path,dpi=120)
    plt.close(fig)


def build():
    verify()
    library=collect()
    rng=np.random.default_rng(104)
    selected=[];used=set()
    for cat in CATS:
        ranked=sorted([v for v in library if v['stratum']==cat and v['recording'] not in used],key=lambda v:-v['score'])
        for i in sorted(rng.choice(min(14,len(ranked)),6,replace=False)):
            r=ranked[i];used.add(r['recording']);selected.append(r)
    trials=list(enumerate(selected))+[(j,selected[j]) for j in [0,7,14,21]]
    rng.shuffle(trials)
    PACK.mkdir(exist_ok=True)
    key=[];images=[]
    for i,(j,z) in enumerate(trials):
        code='Q'+hashlib.sha256((z['recording']+str(i)).encode()).hexdigest()[:7]
        trace(z,code)
        key.append(dict(code=code,clip=j,**{k:v for k,v in z.items() if k not in ['array','filtered']}))
        images.append(f'<img alt="{code}" src="{code}.png" style="width:100%">')
    k=pd.DataFrame(key)
    from carriers import engine
    core,config=engine('v14')
    cfg=config['preprocessing']
    for recording,g in k.groupby('recording'):
        links_row=load('recording_links.csv').set_index('recording').loc[recording]
        src=links_row.source_file
        names=load('eeg_quality.csv').set_index('source_file').loc[src,'labels'].split(',')
        raw=pd.read_csv(ROOT/src,sep=r'\s+',header=None,usecols=range(8),dtype=float).to_numpy()*.001
        clean,filt,roi,refs,_=core.preprocess(raw,500,names,cfg)
        peaks,thr,status=core.ocular_screen(clean,filt,500,names,roi,cfg,raw=raw)
        for i,row in g.iterrows():
            count=[p for p in peaks if row.first_sample<=p['sample']<row.first_sample+3000]
            k.loc[i,'v14_ocular']=int(bool(count)) if thr is not None else np.nan
            k.loc[i,'v14_spread']=int(any(p['roi_spread_channels'] for p in count)) if thr is not None else np.nan
            k.loc[i,'v14_status']=status
    k.to_csv(PRIVATE/'review_key.csv',index=False)
    for name in ('A','B'):
        dest=PACK/f'ratings_{name}.csv'
        if not dest.exists():k[['code']].assign(label='',confidence='').to_csv(dest,index=False)
        elif pd.read_csv(dest).code.tolist()!=k.code.tolist():raise ValueError('Changed review set. Preserve existing ratings separately.')
    (PACK/'index.html').write_text("""<!doctype html><meta charset=utf-8><title>Waveform review</title>
    <style>body{max-width:1100px;margin:auto;font:17px system-ui}img{border-bottom:2px solid #bbb}</style>
    <h1>Restricted review • Earlier December snapshot • Labels pending</h1>
    <p>Work independently. Use only your own ratings file. Enter one label and confidence (low, medium or high) per code. Do not edit codes. Compare morphology and timing across channels. Row scales vary between panels.</p>
    <p><b>blink</b> for a brief smooth frontal and/or cheek transient with a return to baseline.
    <b>drift</b> for slow wandering or sustained offset. <b>shared</b> for unusually similar synchronous deflections in most scalp channels.
    <b>plausible</b> for structured, spatially differentiated activity with no clear artifact. This does not establish neural origin.
    Use <b>mixed</b> for competing patterns or <b>uncertain</b> for insufficient evidence. Do not infer event, condition, cause or participant.</p>
    <p>Return your copy privately to Jacob before comparing ratings. Do not consult any detector output.</p>"""+''.join(images),encoding='utf8')
    print(pd.crosstab(k.drop_duplicates('clip').stratum,k.drop_duplicates('clip').detector))
    print(k.drop_duplicates('clip')[['fp1','cheek']].value_counts())


def agree(x,y):
    tab=pd.crosstab(np.array(x),np.array(y)).reindex(index=LABELS,columns=LABELS,fill_value=0).to_numpy()
    if not tab.sum():return dict(n=0)
    p=tab/tab.sum()
    observed=p.trace();expected=p.sum(0)@p.sum(1)
    return dict(n=len(x),agreement=observed,kappa=(observed-expected)/(1-expected) if expected<1 else np.nan)


def grade(key,a,b,dest):
    df=key.copy()
    for name,r in [('A',a),('B',b)]:
        if set(r.code)!=set(key.code) or r.code.duplicated().any() or not r.label.isin(LABELS).all():
            raise ValueError('Need one complete independent label per code')
        df[name]=df.code.map(r.set_index('code').label)
    main=df.drop_duplicates('clip')
    scores={'raters':agree(main.A,main.B)}
    for name in ['A','B']:
        pairs=df[df.duplicated('clip',False)].groupby('clip')[name]
        scores[name+'_repeat']=agree(pairs.first(),pairs.last())
    matched=main[(main.A==main.B)&main.A.isin(CATS)]
    scores['detector']=agree(matched.A,matched.detector)
    for col in CATS:
        yes=matched.A.eq(col)
        pred=matched.detector.eq(col)
        scores[col]=dict(n=len(matched),positive=int(yes.sum()),sensitivity=pred[yes].mean(),specificity=(~pred[~yes]).mean())
    for col in ['v14_ocular','v14_spread','cheek','fp1']:
        if col not in matched:continue
        valid=matched.dropna(subset=[col])
        pred=valid[col].astype(bool)
        yes=valid.A.eq('blink')
        scores[col]=dict(n=len(valid),positive=int(yes.sum()),sensitivity=pred[yes].mean(),specificity=(~pred[~yes]).mean())
    pd.DataFrame(scores).T.to_csv(dest/'agreement.csv')
    pd.crosstab(main.A,main.B).to_csv(dest/'raters.csv')
    pd.crosstab(matched.A,matched.detector).to_csv(dest/'detector.csv')
    return scores


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--grade',action='store_true')
    if cli.parse_args().grade:
        print(grade(read('review_key.csv'),pd.read_csv(PACK/'ratings_A.csv'),pd.read_csv(PACK/'ratings_B.csv'),PRIVATE))
    else:build()
