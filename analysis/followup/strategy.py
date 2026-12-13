"""Exploratory two-loss strategy probe. No new primary model or allocation effects."""
from base import *
from numba import njit
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit
import learning as rl


@njit(cache=True)
def likelihood(z,x,y,good,draw,noise,mode):
    ap,an=1/(1+np.exp(-z[:2]))
    gain=np.exp(z[2])
    lapse=.25/(1+np.exp(-z[4])) if mode==2 else 0.
    ll=0.
    for j in range(len(x)):
        q=np.array([.5,.5])
        last=-1
        streak=0
        for t in range(x.shape[1]):
            if x[j,t]<0:
                last=-1;streak=0
                continue
            stick=z[3]-(z[4] if mode==1 and streak>=2 else 0.)
            score=gain*(q[1]-q[0])+(stick*(2*last-1) if last>=0 else 0.)
            prob=(1-lapse)/(1+np.exp(-score))+.5*lapse
            if draw:
                x[j,t]=int(noise[j,t,0]<prob)
                y[j,t]=int(noise[j,t,1]<(.75 if x[j,t]==good[j,t] else .25))
            c=x[j,t];r=y[j,t]
            ll+=np.log(max(1e-15,prob if c else 1-prob))
            q[c]+=(ap if r else an)*(r-q[c])
            streak=(streak+1 if c==last else 1) if not r else 0
            last=c
    return ll


def fit(data,mode):
    # Same regularization and starts on common parameters. No test-run tuning.
    center=np.array([-.8,-.8,1.5,0.,-2. if mode==2 else 0.])
    scale=np.array([1.5,1.5,1.,2.,1.5])
    def objective(z):
        return .5*np.sum(((z-center)/scale)**2)-likelihood(z,*data,False,np.empty((0,0,2)),mode)
    fits=[minimize(objective,center+u,method='L-BFGS-B',bounds=[(-5,5),(-5,5),(-3,4),(-6,6),(-6,6)])
          for u in [np.zeros(5),np.array([.8,1.,-.7,.4,.5])]]
    if not any(f.success for f in fits):raise RuntimeError('Unconverged optimization')
    return min([f for f in fits if f.success],key=lambda a:a.fun).x


def natural(z,mode):
    return [*expit(z[:2]),np.exp(z[2]),z[3],.25*expit(z[4]) if mode==2 else z[4]]


def main():
    verify()
    d,second,keys=rl.design()
    rng=np.random.default_rng(3171)
    scores=[];recovery=[]
    ids=np.unique(load('learning_trials.csv').participant)
    for mode,name in enumerate(['base','switch','lapse']):
        for i,label in enumerate(ids):
            train=(d[3]==i)&~second
            hold=(d[3]==i)&second
            if not train.any():continue
            f=fit(tuple(a[train] for a in d[:3]),mode)
            for j in np.flatnonzero(hold):
                score=likelihood(f,*(a[j:j+1] for a in d[:3]),False,np.empty((0,0,2)),mode)
                scores.append(dict(participant=label,model=name,source_file=keys[j],logscore=score,
                                   **dict(zip(['positive','negative','gain','stick','extra'],natural(f,mode)))))
        for j in range(100):
            # Actual training masks and reward contingencies. Includes null-switch cases.
            i=rng.choice(np.unique(d[3][~second]))
            mask=(d[3]==i)&~second
            data=tuple(a[mask].copy() for a in d[:3])
            true=rng.normal([-.6,-.6,1.6,.7,-1.3 if mode==2 else 0.],[1.,1.,.5,.8,1.2])
            if mode==1 and j%4==0:true[4]=0
            likelihood(true,*data,True,rng.random((*data[0].shape,2)),mode)
            z=fit(data,mode)
            for k,(x,y) in enumerate(zip(natural(true,mode),natural(z,mode))):
                if mode or k<4:recovery.append(dict(model=name,sim=j,parameter=k,truth=x,recovered=y))
    pd.DataFrame(scores).to_csv(PRIVATE/'strategy_holdout.csv',index=False)
    df=pd.DataFrame(recovery)
    df.to_csv(PRIVATE/'strategy_recovery.csv',index=False)
    for k,g in df.groupby(['model','parameter']):
        print(k,g.truth.corr(g.recovered),np.median(abs(g.truth-g.recovered)))


if __name__=='__main__':main()
