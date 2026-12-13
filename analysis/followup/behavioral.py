"""Blinded conditional contrasts and trajectories on the December data only."""
from base import *
import statsmodels.formula.api as sm
import numpy as np
import pandas as pd
from scipy.stats import t
from matplotlib import pyplot as plt

COLORS=['#007677','#aa4928','#42689a']


def model(rows,d,y,rhs,label,group='participant'):
    m=sm.ols(f'{y} ~ C({group}) + '+rhs,data=d,missing='raise')
    if np.linalg.matrix_rank(m.exog)!=m.exog.shape[1]:raise ValueError('nonidentifiable '+label)
    fitted=m.fit(cov_type='cluster',cov_kwds=dict(groups=d.participant,use_correction=True))
    nt=d.participant.nunique()
    prior=sm.ols(f'{y} ~ C({group})',data=d).fit()
    for term in rhs.split(' + '):
        est=fitted.params[term];error=fitted.bse[term]*t.ppf(.975,nt-1)
        rows.append(dict(model=label,variable=term,estimate=est,lower=est-error,upper=est+error,n_labels=nt,n=len(d),
                         within_r2=1-fitted.ssr/prior.ssr))


def panels(trials,stop,band):
    dest=PRIVATE/'trajectories'
    dest.mkdir(exist_ok=True)
    for pid in sorted(set(stop.participant)|set(band.participant)):
        fig,ax=plt.subplots(3,2,figsize=(13,10),layout='constrained')
        s=stop[stop.participant==pid].sort_values(['collection_date','run'])
        ordered=[]
        for i,(_,r) in enumerate(s.iterrows()):
            g=trials[trials.source_file==r.source_file]
            label=f'{r.collection_date[-5:]} · v{r.session} r{int(r.run)}'
            ordered.append(label)
            color=plt.get_cmap('viridis')((i+1)/(len(s)+1))
            x=np.sort(g[~g.is_stop].rt_s.dropna())*1000
            ax[0,0].plot(x,np.arange(1,len(x)+1)/len(x),label=label,color=color)
            z=g[g.is_stop]
            ax[0,1].plot(np.arange(1,len(z)+1),1000*z.planned_ssd_s,color=color)
            ax[0,1].scatter(np.arange(1,len(z)+1),1000*z.observed_ssd_s,s=8,color=color)
        if len(s):
            ax[0,0].legend(fontsize=7)
            for h,k,col in [(ax[1,0],'p_success',COLORS[0]),(ax[1,1],'ssrt_ms',COLORS[1])]:
                h.plot(ordered,s[k],color=col,marker='o')
                h.tick_params(axis='x',labelrotation=24,labelsize=8)
            ax[1,0].axhline(.5,ls=':',color='gray')
        for i,(_,g) in enumerate(band[band.participant==pid].sort_values(['collection_date','run']).groupby('source_file',sort=False)):
            label=f"v{g.session.iloc[0]} r{int(g.run.iloc[0])}"
            ax[2,0].plot(g.trial_num,g.choice_accuracy.rolling(20,min_periods=10).mean(),lw=1,label=label)
            ax[2,1].plot(label,g.loc[g.prev_reward==1,'stay'].mean(),'o',color=COLORS[0],label='Win-stay' if not i else None)
            ax[2,1].plot(label,g.loc[g.prev_reward==0,'shift'].mean(),'s',color=COLORS[1],label='Lose-shift' if not i else None)
        for a,title in zip(ax.flat,['Go RT (ms) • cumulative share','Scheduled SSD by stop trial (ms) • logged onsets dotted',
                        'Stopping success','Eligible run SSRT (ms)','Bandit accuracy • 20-trial rolling mean','Bandit transition rates']):
            a.set_title(title,loc='left',fontsize=11)
            if not a.has_data():a.text(.2,.5,'No eligible runs')
            elif a in ax[2]:a.set_ylim(0,1.05);a.legend(fontsize=8,ncol=2)
            a.spines[['right','top']].set_visible(False)
        fig.suptitle(f'Restricted • {pid} • Dec 11 earlier snapshot • eligible data only • blinded')
        fig.savefig(dest/(pid+'.png'),dpi=110)
        plt.close(fig)


def main():
    verify()
    keys=load('sst_runs.csv').query('analysis_eligible').copy()
    m=load('behavior/manifest.csv').query("cohort=='experimental_candidate' and selected and phase=='active' and task=='sst'")
    keys=keys.merge(m[RUN+['source_file']],on=RUN,validate='one_to_one')
    x=load('behavior/sst_trials.csv').drop(columns='task_order',errors='ignore').merge(keys[RUN+['task_order','source_file']],on=RUN+['source_file'],validate='many_to_one')
    assert len(x)==88*91
    x[['responded','is_stop']]=x[['responded','is_stop']].astype(bool)
    data=[];allgo=[]
    for f,g in x.groupby('source_file'):
        prev=g.is_stop.shift(1,fill_value=False)
        failed=g.responded.shift(1,fill_value=False)&prev
        go=g[~g.is_stop].copy()
        go['rt']=go.rt_s*1000
        go['late']=(np.arange(len(go))>=len(go)//2).astype(int)
        go['post_fail']=failed[go.index].astype(int)
        go['post_success']=(prev&~failed)[go.index].astype(int)
        go['ordinal']=np.arange(len(go))/(len(go)-1)
        allgo.append(go)
        z=dict(source_file=f)
        for n,h in go.groupby('late'):
            for k,v in dict(q10=h.rt.quantile(.1),median=h.rt.median(),q90=h.rt.quantile(.9),mean=h.rt.mean(),
                            correct=h.go_accuracy_value.mean(),go_omission=1-h.responded.mean(),
                            ordinary=h[~prev[h.index]].rt.mean()).items():
                z[k]=v if n==0 else v-z[k]
        half=len(g)//2
        for k,h in [('success',(~g.responded).where(g.is_stop)),('ssd',1000*g.planned_ssd_s.where(g.is_stop))]:
            z[k]=h.iloc[half:].mean()-h.iloc[:half].mean()
        data.append(z)
    go=pd.concat(allgo).dropna(subset=['rt'])
    z=keys.merge(pd.DataFrame(data),on='source_file',validate='one_to_one')
    assert np.allclose(z['mean'],z.go_rt_half_change_ms)
    for d in [z,go]:
        d['visit']=d.session.astype(int)-1
        d['second_run']=d.run-1
        d['second_task']=d.task_order-1
    z.to_csv(PRIVATE/'slowing.csv',index=False)
    rows=[]
    model(rows,go,'rt','late + post_fail + post_success','within_run_ms','source_file')
    for k in ['go_rt_ms','go_rt_half_change_ms','ssrt_ms','p_success']:
        model(rows,z,k,'visit + second_run + second_task',k)
    model(rows,z,'p_success','visit + second_run + second_task + go_rt_ms + mean_used_ms','success_conditional')
    s=load('behavior/session_metrics.csv').query("task=='sst' and phase in ['pre-stim','post-stim'] and cohort=='experimental_candidate' and n_runs==1")
    s=s.merge(load('visits.csv').query('not date_conflict')[VISIT],on=VISIT,validate='many_to_one')
    paired=s.pivot(index=VISIT,columns='phase',values=['go_rt_mean_ms','stop_success_rate','ssd_mean_ms','go_accuracy','n_stop'])
    delta=(paired.xs('post-stim',level=1,axis=1)-paired.xs('pre-stim',level=1,axis=1)).dropna().reset_index()
    delta['speed_relative_to_ssd']=delta.go_rt_mean_ms-delta.ssd_mean_ms
    brief=load('behavior/sst_trials.csv').query("phase in ['pre-stim','post-stim'] and cohort=='experimental_candidate'").merge(delta[VISIT],on=VISIT,validate='many_to_one')
    stops=brief[brief.is_stop.eq(True)].copy()
    stops['success']=1-stops.responded.astype(int)
    stops['stop_number']=stops.groupby('source_file').cumcount()+1
    for name,mask in [('first5',stops.stop_number<=5),('later',stops.stop_number>5)]:
        u=stops[mask].groupby(VISIT+['phase']).agg(rate=('success','mean'),delay=('planned_ssd_s','mean')).unstack('phase')
        for k in ['rate','delay']:
            delta=delta.merge((u[k]['post-stim']-u[k]['pre-stim']).rename(k+'_'+name).reset_index(),on=VISIT,validate='one_to_one')
    delta.to_csv(PRIVATE/'brief_changes.csv',index=False)
    model(rows,delta,'stop_success_rate','go_rt_mean_ms + ssd_mean_ms','post_pre_stop_change')
    pd.DataFrame(rows).to_csv(PRIVATE/'practice.csv',index=False)
    panels(x,z,load('learning_trials.csv'))
    print(len(delta),delta.participant.nunique(),delta[['go_rt_mean_ms','stop_success_rate']].corr().iloc[0,1])
    print(pd.DataFrame(rows).round(4).to_string(index=False))


if __name__=='__main__':main()
