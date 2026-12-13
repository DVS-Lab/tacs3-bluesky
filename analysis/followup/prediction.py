"""Recheck two registered perseveration models using grouped refits and structural PPCs."""
from base import PRIVATE, OUT, load, verify
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from scipy.special import logsumexp
import learning as rl
MODELS=['single_k','dual_k']


def statistics(data):
    x,y,good,who,_=data
    v=x>=0
    acc=(x==good)
    stay=x==np.roll(x,1,axis=1)
    a=v & np.roll(v,1,axis=1)
    a[:,0]=False
    prev=np.roll(y,1,axis=1)
    prev2=np.roll(y,2,axis=1)
    repeat=a&np.roll(a,1,axis=1)&np.roll(stay,1,axis=1)
    changes=(good!=np.roll(good,1,axis=1))&(good>=0)
    changes[:,0]=False
    idx=np.arange(x.shape[1])[None,:]
    age=idx-np.maximum.accumulate(np.where(changes,idx,-100),axis=1)
    metrics={}
    def add(key,result,mask):
        both=mask & result
        denom=np.bincount(who,weights=mask.sum(1))
        numer=np.bincount(who,weights=both.sum(1))
        with np.errstate(invalid='ignore'):
            metrics[key]=numer/denom
    add('accuracy',acc,v)
    add('win_stay',stay,a&(prev==1))
    add('lose_shift',~stay,a&(prev==0))
    add('two_wins_stay',stay,repeat&(prev==1)&(prev2==1))
    add('two_losses_shift',~stay,repeat&(prev==0)&(prev2==0))
    for l,h in [(0,0),(1,2),(3,5),(6,10),(11,15)]:
        add(f'reversal_{l}_{h}',acc,v&(age>=l)&(age<=h))
    n=(good>=0).sum(1)[:,None]
    for k,s in [('first_third',idx<n/3),('last_third',idx>=2*n/3)]:
        add(k,acc,v&s)
        add(k+'_win_stay',stay,a&(prev==1)&s)
        add(k+'_lose_shift',~stay,a&(prev==0)&s)
    return pd.DataFrame(metrics)


def fit_chain(args):
    model,i=args
    data,test,keys=rl.design()
    u,ll,_=rl.sample(model,data,1739+i,warm=4500,draws=12500)
    rng=np.random.default_rng(2501+i)
    sim=[statistics(rl.simulate(model,data,z,np.zeros((3,z.shape[1])),rng)).to_numpy() for z in u[::100]]
    np.savez(PRIVATE/f'{model}_{i}.npz',u=u,ll=ll,sim=sim)
    return (model,i)


def pool(model):
    import arviz as az
    data,test,keys=rl.design()
    arr=[np.load(PRIVATE/f'{model}_{i}.npz') for i in range(4)]
    u=np.stack([a['u'] for a in arr])
    ll=np.vstack([a['ll'] for a in arr])
    pp=np.vstack([a['sim'] for a in arr])
    observed=statistics(data)
    names=np.unique(load('learning_trials.csv').participant)
    detail=[]
    for j,col in enumerate(observed):
        for i,p in enumerate(names):
            low,mid,high=np.nanquantile(pp[:,i,j],[.025,.5,.975])
            detail.append(dict(participant=p,metric=col,observed=observed[col].iloc[i],pred=mid,lo=low,hi=high))
    pd.DataFrame(detail).to_csv(PRIVATE/(model+'_individual.csv'),index=False)
    group=observed.mean().to_frame('observed')
    group[['lo','pred','hi']]=np.nanquantile(np.nanmean(pp,1),[.025,.5,.975],axis=0).T
    group['outside']=[sum(r['metric']==m and (r['observed']<r['lo'] or r['observed']>r['hi']) for r in detail) for m in group.index]
    group.to_csv(PRIVATE/(model+'_ppc.csv'),index_label='metric')
    diagnostics=[]
    for j,p in enumerate(names):
        for h in range(u.shape[-1]):
            z=u[:,:,j,h]
            diagnostics.append(dict(participant=p,parameter=h,rhat=float(az.rhat(z)),ess=float(az.ess(z))))
    pd.DataFrame(diagnostics).to_csv(PRIVATE/(model+'_convergence.csv'),index=False)
    efficiency=min(1.,np.mean([r['ess'] for r in diagnostics])/len(ll))
    weights,k=az.psislw(-ll.T,reff=efficiency)
    scores=logsumexp(ll.T+weights,axis=1)
    return pd.DataFrame(dict(source_file=keys,model=model,k=k,psis=scores))


def refit(item):
    model,index,rep=item
    data,test,keys=rl.design()
    target=(test & np.isin(data[3],data[3][~test])) if index<0 else np.arange(len(keys))==index
    train=(~test if index<0 else ~target)
    # Preserve the complete random effect index space. A subject with no training
    # trials contributes likelihood one and is integrated over the population prior.
    work=[z[train].copy() for z in data]
    if work[3].max()<data[3].max():
        for j in range(3):work[j]=np.vstack((work[j],np.full_like(work[j][0],-1)))
        work[3]=np.append(work[3],data[3].max())
        work[4]=np.append(work[4],0)
    z,_,_=rl.sample(model,tuple(work),83209+rep+109*(index+1),warm=1600,draws=3600)
    out=tuple(a[target] for a in data)
    ll=np.stack([rl.likelihood(b,np.zeros((3,z.shape[-1])),model=='dual_k',True,*out) for b in z[::5]])
    score=logsumexp(ll,axis=0)-np.log(len(ll))
    return pd.DataFrame(dict(model=model,source_file=np.array(keys)[target],rep=rep,score=score,
                             validation='second_run' if index<0 else 'leave_one_run'))


def main():
    verify()
    with ProcessPoolExecutor(max_workers=3) as pooler:
        for done in pooler.map(fit_chain,[(m,i) for i in range(4) for m in MODELS]):
            print('chain',done,flush=True)
        tables=[pool(m) for m in MODELS]
        unreliable=np.zeros(len(tables[0]),bool)
        for df,m in zip(tables,MODELS):
            old=load(f'psis_{m}.csv')
            assert (df.source_file==old.source_file).all()
            unreliable|=(df.k>.7)|(old.pareto_k>.7)
        todo=[(m,-1,i) for i in range(6) for m in MODELS]
        todo+=[(m,j,i) for j in np.flatnonzero(unreliable) for i in range(2) for m in MODELS]
        print('refits',len(todo),int(unreliable.sum()),flush=True)
        scores=[]
        for i,d in enumerate(pooler.map(refit,todo)):
            scores.append(d)
            if i%10==0:print('finished',i+1,flush=True)
    val=pd.concat(scores)
    val.to_csv(PRIVATE/'validation.csv',index=False)
    combined=val.query("validation=='leave_one_run'").groupby(['model','source_file']).score.apply(
        lambda w:logsumexp(w)-np.log(len(w))).rename('direct').reset_index()
    all_scores=pd.concat(tables).merge(combined,how='left',on=['model','source_file'],validate='one_to_one')
    all_scores['corrected']=all_scores.direct.fillna(all_scores.psis)
    assert all_scores.loc[all_scores.k>.7,'direct'].notna().all()
    all_scores.to_csv(PRIVATE/'reloo.csv',index=False)


if __name__=='__main__':
    main()
