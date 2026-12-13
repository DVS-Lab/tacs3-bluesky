"""Group means, person stability and split consistency answer different questions."""
from context import *
rng = np.random.default_rng(SEED)
KEY = ['recording','event']


def split(y, n=0):
    k=(n or len(y))//2
    p=rng.random((500,len(y))).argsort(1)[:,:2*k]
    a=y[p[:,:k]].mean(1)
    b=y[p[:,k:]].mean(1)
    return np.array([np.r_[a,y[::2].mean(),y[:k].mean()],
                     np.r_[b,y[1::2].mean(),y[-k:].mean()]])


def corr(x,y):
    a=x-x.mean(0)
    b=y-y.mean(0)
    with np.errstate(invalid='ignore',divide='ignore'):
        return (a*b).sum(0)/np.sqrt((a*a).sum(0)*(b*b).sum(0))


def summary(x,ids):
    a,b=x.transpose(1,0,2)
    groups,ix=np.unique(ids,return_inverse=True)
    # Resample labels, keeping all visits together. CI for median random-split r.
    def estimate(weights):
        ab=np.stack([weights@z for z in [a,b,a*b,a*a,b*b]],axis=0)
        x,y,xy,xx,yy=ab/weights.sum(1,keepdims=True)
        with np.errstate(invalid='ignore',divide='ignore'):
            return np.nanmedian((xy-x*y)/np.sqrt((xx-x*x)*(yy-y*y)),axis=1)
    weights=rng.multinomial(len(groups),np.full(len(groups),1/len(groups)),size=1000)[:,ix]
    r=corr(a,b)
    mr=np.median(r[:500])
    lo,hi=np.nanquantile(estimate(weights),[.025,.975])
    return dict(units=len(ids),labels=len(groups),half_r=mr,lo=lo,hi=hi,
                sb=2*mr/(1+mr) if mr>0 else np.nan,odd_even=r[-2],time_order=r[-1],
                half_abs_db=np.mean(abs(a[:,:500]-b[:,:500])))


def repeat(parts):
    k=len(parts)
    n=np.array([len(v) for v in parts])
    means=np.array([np.mean(v) for v in parts])
    avg=np.average(means,weights=n)
    msb=(n@(means-avg)**2)/(k-1)
    msw=sum(np.sum((v-v.mean())**2) for v in parts)/(n.sum()-k)
    effective=(n.sum()-n@n/n.sum())/(k-1)
    between=(msb-msw)/effective
    return np.array([between/(between+msw),msw,between])


def stats(event,label,stage,values,loo):
    s=values.dropna()
    z=s.groupby(level=0).mean()
    m=z.mean()
    lo,hi=np.quantile(rng.choice(z,size=(5000,len(z))).mean(1),[.025,.975])
    delete=(z.sum()-z)/(len(z)-1)
    for key,val in delete.items():
        loo.append(dict(event=event,method=label,stage=stage,participant=key,mean_without=val,shift=val-m))
    return dict(event=event,method=label,stage=stage,observations=len(s),labels=len(z),mean_db=m,lo=lo,hi=hi,
                min_leave_one=delete.min(),max_leave_one=delete.max())


def main():
    verify()
    scores=pd.read_csv(PRIVATE/'trial_scores.csv')
    table=prev('band_sensitivity.csv').merge(scores.groupby(KEY)[['alt_base','narrow']].mean(),on=KEY,validate='one_to_one')
    unusual=prev('spatial_modes.csv').query('opposed').recording
    table['without_opposed']=table.replay.mask(table.recording.isin(unusual))
    tests=['replay','without_opposed','native','posterior','low','guarded','early','late','minus50','plus50','alt_base','narrow','robust']
    rows,precision,repeat_rows,means,loo,individual=[],[],[],[],[],[]
    comparisons=[]
    for event,g in table.groupby('event'):
        g=g.reset_index(drop=True)
        observed=g.pivot(index=VISIT,columns='phase',values='replay').dropna()
        old=prev('paired_sensitivity.csv').query("method=='replay' and event==@event").set_index(VISIT)
        pd.testing.assert_frame_equal(observed,old.loc[observed.index,observed.columns],check_names=False)
        assert len(observed)==len(old)
        events=scores[scores.event==event].groupby('recording')
        trials=[events.get_group(k).replay.to_numpy() for k in g.recording]
        halves=np.array([split(t) for t in trials])
        for i,t in enumerate(trials):
            individual.append(dict(event=event,recording=g.recording[i],n=len(t),naive_se=t.std(ddof=1)/np.sqrt(len(t)),
                        split_abs=np.mean(abs(halves[i,0,:500]-halves[i,1,:500]))))
        for variant in ['replay','without_opposed']:
            h=g[g[variant].notna()]
            piv=h.reset_index().pivot(index=VISIT,columns='phase',values='index').dropna().astype(int)
            for unit,array,ids in [('file',halves[h.index],h.participant),
                    ('pre',halves[h[h.phase=='pre'].index],h[h.phase=='pre'].participant),
                    ('change',halves[piv.post]-halves[piv.pre],piv.index.get_level_values(0))]:
                rows.append(dict(event=event,variant=variant,unit=unit,**summary(array,ids)))
                byid=np.unique(ids)
                x=np.array([array[np.asarray(ids)==i].mean(0) for i in byid])
                rows.append(dict(event=event,variant=variant,unit=unit+'_ID_mean',**summary(x,byid)))
            parts=[p.replay.to_numpy() for _,p in h[h.phase=='pre'].groupby('participant') if len(p)>1]
            icc,within,between=repeat(parts)
            lo,hi=np.quantile([repeat([parts[j] for j in rng.integers(len(parts),size=len(parts))])[0]
                               for _ in range(3000)],[.025,.975])
            repeat_rows.append(dict(event=event,variant=variant,labels=len(parts),visits=sum(map(len,parts)),
                                    within_var=within,between_var=between,icc=icc,lo=lo,hi=hi))
        for n in [20,40,60,80,100]:
            for minimum in sorted({n,100}):
                eligible=g[g.n_retained>=minimum]
                s=np.array([split(trials[i],n) for i in eligible.index])
                met=summary(s[:,:,:500],eligible.participant)
                for field in ('odd_even','time_order'): met.pop(field)
                precision.append(dict(event=event,n=n,minimum=minimum,**met))
        for method in tests:
            p=g.pivot(index=VISIT,columns='phase',values=method)
            for level,alt,base in [('file',g[method],g.replay),('change',p.post-p.pre,observed.post-observed.pre)]:
                pair=pd.concat([alt,base],axis=1).dropna()
                comparisons.append(dict(event=event,method=method,stage=level,n=len(pair),
                    agreement_r=pair.iloc[:,0].corr(pair.iloc[:,1]),abs_diff_db=(pair.iloc[:,0]-pair.iloc[:,1]).abs().mean()))
            means.append(stats(event,method,'file',g.set_index('participant')[method],loo))
            means.append(stats(event,method,'change',p.post-p.pre,loo))
    for arr,name in [(rows,'splits'),(precision,'trial_curve'),(repeat_rows,'baseline'),(means,'robustness')]:
        save(pd.DataFrame(arr),name+'.csv',True)
    save(pd.DataFrame(comparisons),'method_agreement.csv',True)
    save(pd.DataFrame(loo),'leave_one.csv')
    save(pd.DataFrame(individual),'precision.csv')


if __name__=='__main__': main()
