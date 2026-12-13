"""Hierarchical Rescorla-Wagner analysis adapted from tacs_bandit models_within.py.

Reward updates follow flowers rather than spatial side. Run-specific Qs reset to .5.
The study fit is blinded. Only generated choices enter the condition recovery model.
"""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from scipy.special import expit, logsumexp
from scipy.stats import spearmanr
from numba import njit
from common import OUT, load, write_json

MODELS=['single','dual','single_k','dual_k']


@njit(cache=True)
def trajectory(params,dual,kappa,choice,reward,good,randoms,simulate):
    ap=1/(1+np.exp(-params[0]))
    an=1/(1+np.exp(-params[1])) if dual else ap
    beta=np.exp(params[1+int(dual)])
    stick=params[-1] if kappa else 0.
    q=np.array([.5,.5])
    last=-1
    ll=0.
    for t in range(len(choice)):
        if choice[t]<0:
            last=-1
            continue
        z=(q[1]-q[0])*beta + (stick*(2*last-1) if last>=0 else 0.)
        if simulate:
            choice[t]=int(randoms[t,0]<1/(1+np.exp(-z)))
            reward[t]=int(randoms[t,1] < (.75 if choice[t]==good[t] else .25))
        c=choice[t]
        ll+=c*z-max(z,0.)-np.log1p(np.exp(-abs(z)))
        pe=reward[t]-q[c]
        q[c]+=(ap if pe>=0 else an)*pe
        last=c
    return ll


@njit(cache=True)
def likelihood(u,effects,dual,kappa,x,y,good,who,arm):
    values=np.zeros(len(x))
    for j in range(len(x)):
        values[j]=trajectory(u[who[j]]+effects[arm[j]],dual,kappa,x[j],y[j],good[j],np.empty((0,2)),False)
    return values


def design():
    d=load('learning_trials.csv')
    runs=list(d.groupby('source_file',sort=True))
    n=max(len(g) for _,g in runs)
    x=np.full((len(runs),n),-1,np.int64)
    good=x.copy()
    y=x.copy()
    who=[]
    seconds=[]
    keys=[]
    for j,(key,g) in enumerate(runs):
        assert g.flower1.nunique()==g.flower2.nunique()==1
        who.append(g.participant.iloc[0])
        seconds.append(g.run.iloc[0]==2)
        keys.append(key)
        x[j,:len(g)]=np.where(g.valid_choice,g.choice-1,-1)
        good[j,:len(g)]=(g.current_good==g.flower2).astype(int)
        y[j,:len(g)]=g.reward_valid.fillna(-1).astype(int)
    assert (y[x>=0]>=0).all()
    return (x,y,good,np.unique(who,return_inverse=True)[1],np.zeros(len(x),int)),np.array(seconds),keys


def natural(values,dual,kappa):
    v=values.copy()
    v[...,:1+dual]=expit(v[...,:1+dual])
    v[...,1+dual]=np.exp(v[...,1+dual])
    return v


def sample(model,data,seed,warm=900,draws=1200):
    # Gaussian exchangeable subject coefficients with conjugate population
    # updates and joint random-walk Metropolis steps per subject and arm.
    rng=np.random.default_rng(seed)
    dual=model.startswith('dual')
    kappa=model.endswith('_k')
    x,y,g,who,arm=data
    n=who.max()+1
    p=2+dual+kappa
    prior=np.array([-.6]*(1+dual)+[1.]+[0.]*kappa)
    mu=prior.copy()
    sd=np.full(p,.6)
    u=mu+rng.normal(size=(n,p))*.35
    effects=np.zeros((3,p))
    ll=likelihood(u,effects,dual,kappa,*data)
    scale=np.tile(np.array([.24]*(1+dual)+[.11]+[.12]*kappa),(n,1))
    arm_scale=scale[0]/np.sqrt(n)
    acc=np.zeros(n)
    subjects=[]
    logs=[]
    shifts=[]
    for it in range(warm+draws):
        proposed=u+rng.normal(size=u.shape)*scale
        proposed_ll=likelihood(proposed,effects,dual,kappa,*data)
        diff=np.bincount(who,weights=proposed_ll-ll,minlength=n)-.5*np.sum(
            ((proposed-mu)/sd)**2-((u-mu)/sd)**2,axis=1)
        keep=np.log(rng.random(n))<diff
        u[keep]=proposed[keep]
        ll[keep[who]]=proposed_ll[keep[who]]
        acc+=keep
        if it<warm and (it+1)%50==0:
            scale*=np.exp(np.clip(acc/50-.28,-.3,.3))[:,None]
            acc.fill(0)
        variance=1/(n/sd**2+1/1.5**2)
        mu=variance*(u.sum(0)/sd**2+prior/1.5**2)+rng.normal(size=p)*np.sqrt(variance)
        sd=np.sqrt((.5+((u-mu)**2).sum(0)/2)/rng.gamma(2+n/2,size=p))
        if arm.max()>0:
            for c in (1,2):
                trial=effects.copy()
                trial[c]+=rng.normal(size=p)*arm_scale
                new=likelihood(u,trial,dual,kappa,*data)
                if np.log(rng.random())<(new-ll).sum()-.5*np.sum((trial[c]**2-effects[c]**2)/.5**2):
                    ll=new
                    effects=trial
        if it>=warm:
            subjects.append(u.copy())
            logs.append(ll.copy())
            shifts.append(effects.copy())
    return np.stack(subjects),np.stack(logs),np.stack(shifts)


def simulate(model,design,subjects,effects,rng):
    x,y,good,who,arm=design
    x=x.copy()
    y=y.copy()
    for j in range(len(x)):
        trajectory(subjects[who[j]]+effects[arm[j]],model.startswith('dual'),model.endswith('_k'),
                   x[j],y[j],good[j],rng.random((x.shape[1],2)),True)
    return x,y,good,who,arm


def summary(data):
    x,y,g,who,arm=data
    keep=x>=0
    adjacent=keep[:,1:]&keep[:,:-1]
    stay=x[:,1:]==x[:,:-1]
    return np.array([(x[keep]==g[keep]).mean(),stay[adjacent&(y[:,:-1]==1)].mean(),
                     1-stay[adjacent&(y[:,:-1]==0)].mean()])


def fit(model):
    import arviz as az
    data,test,keys=design()
    rng=np.random.default_rng(751)
    runs=[sample(model,data,591+i,warm=3000,draws=8500) for i in range(3)]
    u,loglike,shifts=[np.stack(z) for z in zip(*runs)]
    ll=np.vstack(loglike)
    weights,k=az.psislw(-ll.T)
    pred=logsumexp(ll.T+weights,axis=1)
    # Explicit refit predicts each participant's second runs conditional on observed
    # feedback histories. Participants lacking a first run do not enter this score.
    train=tuple(a[~test] for a in data)
    held=test & np.isin(data[3],train[3])
    target=tuple(a[held] for a in data)
    train_u=np.concatenate([sample(model,train,777+i,warm=2000,draws=3500)[0] for i in range(3)])
    out=np.stack([likelihood(z,np.zeros((3,z.shape[1])),model.startswith('dual'),model.endswith('_k'),*target)
                  for z in train_u[::12]])
    score=logsumexp(out,axis=0)-np.log(len(out))
    pd.DataFrame(dict(source_file=np.array(keys)[held],held_elpd=score)).to_csv(OUT/f'held_{model}.csv',index=False)
    pd.DataFrame(dict(source_file=keys,loo=pred,pareto_k=k)).to_csv(OUT/f'psis_{model}.csv',index=False)
    draws=np.vstack(u)
    ppc=np.array([summary(simulate(model,data,v,np.zeros((3,v.shape[-1])),rng)) for v in draws[::150]])
    diagnostics=[float(az.rhat(u[:,:,j,l])) for j in range(u.shape[2]) for l in range(u.shape[-1])]
    return dict(model=model,run_psis_elpd=pred.sum(),k_over_07=int((k>.7).sum()),n_runs=len(k),
        max_rhat=max(diagnostics),min_ess=min(float(az.ess(u[:,:,j,l])) for j in range(u.shape[2]) for l in range(u.shape[-1])),held_runs=int(held.sum()),held_elpd=score.sum(),
        observed=summary(data).tolist(),ppc=np.quantile(ppc,[.025,.5,.975],axis=0).tolist())


def recovery(case):
    # Cross-generating designs use the observed sample, histories of reversals,
    # run lengths and missing-choice masks. The holdout uses new choices.
    model,rep=case
    rng=np.random.default_rng(2401+rep)
    data,test,_=design()
    n=data[3].max()+1
    dual=model.startswith('dual')
    kappa=model.endswith('_k')
    prior=([-0.2,-1.35] if dual else [-.8])+[1.55]+[.85]*kappa
    u=np.array(prior)+rng.normal(0,.42,(n,len(prior)))
    effects=np.zeros((3,len(prior)))
    sim=simulate(model,data,u,effects,rng)
    held=test&np.isin(data[3],data[3][~test])
    pred={}
    for other in MODELS:
        samples,_,_=sample(other,tuple(a[~test] for a in sim),110+rep,warm=250,draws=350)
        ll=np.stack([likelihood(z,np.zeros((3,z.shape[1])),other.startswith('dual'),other.endswith('_k'),
                                *(a[held] for a in sim)) for z in samples[::5]])
        pred[other]=float((logsumexp(ll,axis=0)-np.log(len(ll))).sum())
        if other==model:
            est=natural(samples,dual,kappa).mean(0)
            truth=natural(u[:len(est)],dual,kappa)
            valid=np.unique(data[3][~test])
            corrs=[spearmanr(a[valid],b[valid]).statistic for a,b in zip(truth.T,est.T)]
            mae=np.mean(abs(est[valid]-truth[valid]),axis=0)
    return dict(generating=model,replicate=rep,winner=max(pred,key=pred.get),scores=pred,
                spearman=corrs,absolute_error=mae.tolist())


def condition_recovery():
    data,_,_=design()
    # Construct entirely synthetic three-visit choices. No assignment to real rows.
    rng=np.random.default_rng(3459)
    n=data[3].max()+1
    # Synthetic grouping respects observed visit/run availability.
    f=load('learning_trials.csv').groupby('source_file').first().reset_index()
    arm=np.zeros(len(f),int)
    for _,g in f.groupby('participant'):
        arm[g.index]=rng.permutation(3)[g.session.astype(int)-1]
    d=(*data[:4],arm)
    u=np.array([-.2,-1.35,1.55,.85])+rng.normal(0,.42,(n,4))
    effects=np.zeros((3,4))
    effects[1,:2]=[-.55,.55]
    sims=simulate('dual_k',d,u,effects,rng)
    runs=[sample('dual_k',sims,900+i,warm=1800,draws=2400) for i in range(3)]
    subjects=np.vstack([r[0] for r in runs])
    offsets=np.vstack([r[2] for r in runs])
    comparisons=[]
    for other in [0,2]:
        use=np.intersect1d(data[3][arm==1],data[3][arm==other])
        def difference(a,b):
            return (expit(a[...,use,:2]+b[...,1,None,:2])-expit(a[...,use,:2]+b[...,other,None,:2])).mean(-2)
        post=difference(subjects,offsets)
        comparisons.append(dict(other=other,n=len(use),truth=difference(u,effects).tolist(),
            mean=post.mean(0).tolist(),interval=np.quantile(post,[.025,.975],axis=0).tolist()))
    return comparisons


if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:
        fit_results=list(pool.map(fit,MODELS))
        write_json(OUT/'model_comparison.json',fit_results)
        print(fit_results,flush=True)
        recovery_rows=list(pool.map(recovery,[(m,i) for m in MODELS for i in range(4)]))
        write_json(OUT/'model_recovery.json',recovery_rows)
    write_json(OUT/'condition_recovery.json',condition_recovery())
