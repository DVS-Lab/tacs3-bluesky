"""Blinded estimates. Rows -> recorded identity -> group, never trial-level inference."""
import json
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from common import OUT, BASE, VISIT, load, write_json

NBOOT=4000
BOOK=[]


def entry(name,unit,n,rows,estimate,limits,decision,source,code='integrate.py'):
    BOOK.append(dict(result=name,unit=unit,n_labels=n,observations=rows,estimate=estimate,
                lower=limits[0],upper=limits[1],decision=decision,input=source,code=code,snapshot=BASE))


def rng():
    return np.random.default_rng(131226)


def mean(name,d,col,unit,source,rule='label mean with 95% bootstrap interval'):
    g=d.dropna(subset=[col])
    v=g.groupby('participant')[col].mean().to_numpy()
    if not len(v): return
    sims=rng().choice(v,(NBOOT,len(v))).mean(1)
    ci=np.quantile(sims,[.025,.975]) if len(v)>=4 else [np.nan,np.nan]
    entry(name,unit,len(v),len(g),v.mean(),ci,rule,source)


def rho(name,d,a,b,src):
    z=d[['participant',a,b]].dropna().groupby('participant').mean().to_numpy()
    if len(z)<6: return
    x=z[rng().integers(len(z),size=(NBOOT,len(z)))]
    r=rankdata(np.concatenate([z[None],x]),axis=1)
    r-=r.mean(axis=1,keepdims=True)
    with np.errstate(invalid='ignore'):
        corr=(r[:,:,0]*r[:,:,1]).sum(1)/np.sqrt((r**2).sum(1).prod(1))
    entry(name,'Spearman rho',len(z),len(z),corr[0],np.nanquantile(corr[1:],[.025,.975]),
          'exploratory, label means on common visits, 95% paired bootstrap',src)


def paired(name,d,col,on,level,a,b,units,src):
    p=d.pivot_table(index=on,columns=level,values=col)
    if a not in p or b not in p: return
    p['diff']=p[b]-p[a]
    mean(name,p.reset_index(),'diff',units,src,'paired within '+','.join(on)+', label bootstrap')


def erp_data():
    links=load('recording_links.csv').query('status=="one_recorded_match"')
    d=load('erp_means.csv').merge(links[['recording']],on='recording',validate='many_to_one')
    d=d[d.n>=10]
    keys=VISIT+['recording','phase','method']
    def matched(first,second):
        g=d[d.kind==first].merge(d[d.kind==second],on=keys,validate='one_to_one',suffixes=('_a','_b'))
        g['response']=g.response_uv_a-g.response_uv_b
        g['theta']=g.theta_db_a-g.theta_db_b
        g['baseline_rms']=(g.baseline_rms_uv_a+g.baseline_rms_uv_b)/2
        return g
    gain=matched('win','loss')
    stops=matched('stop_success','stop_failure')
    gain.to_csv(OUT/'erp_pairs.csv',index=False)
    for label,q in gain.groupby('method'):
        mean('gain_loss_'+label,q,'response','µV','erp_pairs.csv')
    for label in ['local_1hz','cheek_first','local_both']:
        q=gain[gain.method==label]
        mean(label+'_theta_gain_loss',q,'theta','dB','erp_pairs.csv')
        mean(label+'_baseline_rms',q,'baseline_rms','µV','erp_pairs.csv')
        for phase,s in q.groupby('phase'):
            mean(label+'_'+phase,s,'response','µV','erp_pairs.csv')
        paired('post_pre_'+label,q,'response',VISIT,'phase','pre','post','µV','erp_pairs.csv')
    common=set(gain[gain.method=='local_both'].recording)
    for name,q in gain[gain.recording.isin(common)&gain.method.str.startswith('local')].groupby('method'):
        mean('common_records_'+name,q,'response','µV','erp_pairs.csv')
    go=d[(d.kind=='go_correct')&(d.method=='local_1hz')]
    mean('response_locked_go',go,'response_uv','µV','erp_means.csv')
    mean('successful_minus_failed_stop',stops[stops.method=='local_1hz'],'response','µV','erp_means.csv')
    return gain[gain.method=='local_1hz']


def outcomes():
    b=load('bandit_visits.csv').query('eligible and not date_conflict').copy()
    s=load('sst_runs.csv').query('analysis_eligible').copy()
    v=load('visits.csv').query('not date_conflict')
    m=load('mood.csv').query('panas_ok').merge(v[VISIT],on=VISIT)
    m.to_csv(OUT/'mood_analytic.csv',index=False)
    p=load('sst_pooled.csv').merge(v[VISIT],on=VISIT)
    b['reversal_drop']=b.post_reversal_accuracy-b.pre_reversal_accuracy
    b['choice_difference']=b.p_win-(1-b.p_loss)
    s['saved_bias']=s.saved_ssrt_ms-s.ssrt_ms
    s['displayed_bias']=s.observed_only_ms-s.ssrt_ms
    for col in ['valid_rate','accuracy','reward','rt_ms','p_win','p_loss','pre_reversal_accuracy',
                'post_reversal_accuracy','perseverative_choice_rate','choice_difference','reversal_drop']:
        mean('bandit_'+col,b,col,'ms' if col=='rt_ms' else 'fraction','bandit_visits.csv')
    for col in ['ssrt_ms','p_success','go_rt_ms','go_accuracy','pes_ms','omission_rate','go_rt_half_change_ms',
                'saved_bias','displayed_bias','bet']:
        mean('sst_'+col,s,col,'ms' if col.endswith(('ms','bias')) else 'task units' if col=='bet' else 'fraction','sst_runs.csv')
    for col in ['ssrt_ms','p_success','go_rt_ms','go_accuracy','bet']:
        paired('run2_minus_1_'+col,s,col,VISIT,'run',1,2,
               'ms' if col.endswith('ms') else 'task units' if col=='bet' else 'fraction','sst_runs.csv')
    mean('all_stops_sensitivity',load('sst_runs.csv').query('ssrt_eligible and not date_conflict'),'ssrt_ms','ms','sst_runs.csv','count all stops before date hold')
    mean('pooled_ssrt',p[p.analysis_eligible],'ssrt_ms','ms','sst_pooled.csv')
    mean('strict_pooled_ssrt',p[p.ssrt_valid],'ssrt_ms_legacy','ms','sst_pooled.csv')
    b_runs=load('behavior/run_metrics.csv').query('task=="bandit" and phase=="active"').merge(b[VISIT],on=VISIT)
    for col in ['choice_accuracy','rt_median_ms','p_stay_win','p_shift_loss']:
        paired('run2_minus_1_'+col,b_runs,col,VISIT,'run',1,2,'ms' if col.endswith('ms') else 'fraction','behavior/run_metrics.csv')
    for col in ['pa','na']:
        mean('mood_'+col,m,col,'sum','mood_analytic.csv')
        paired('last_first_'+col,m,col,VISIT,'run_order',1,4,'points','mood_analytic.csv')
    # Visit-mean SSRT averages eligible runs. Pooled SSRT instead recomputes the quantile.
    ss=s.groupby(VISIT,as_index=False)[['ssrt_ms','go_rt_ms','go_accuracy','p_success','pes_ms','bet','task_order']].mean()
    ss=ss.rename(columns={'task_order':'sst_order'})
    z=v.merge(b,on=VISIT,how='left',suffixes=('','_bandit')).merge(ss,on=VISIT,how='left')
    z=z.merge(m.groupby(VISIT,as_index=False)[['pa','na']].mean(),on=VISIT,how='left')
    z=z.merge(load('visit_delivery.csv')[VISIT+['configuration_status']],on=VISIT,validate='one_to_one')
    for a,c in [('accuracy','ssrt_ms'),('p_win','ssrt_ms'),('p_loss','ssrt_ms'),('go_rt_ms','go_accuracy'),
                ('pa','accuracy'),('na','ssrt_ms'),('bet','ssrt_ms'),('rt_ms','accuracy')]:
        rho(a+'_vs_'+c,z,a,c,'trajectory.csv')
    for col in ['accuracy','p_win','p_loss','ssrt_ms']:
        unit='ms' if col=='ssrt_ms' else 'fraction'
        paired('visit2_minus_1_'+col,z,col,['participant'],'session','1','2',unit,'trajectory.csv')
        paired('visit3_minus_1_'+col,z,col,['participant'],'session','1','3',unit,'trajectory.csv')
        paired('second_task_minus_first_'+col,z,col,['participant'],'sst_order' if col=='ssrt_ms' else 'task_order',1,2,unit,'trajectory.csv')
        for group,mask in [('post_generator_edit',z.collection_date>'2026-11-04'),('through_edit',z.collection_date<='2026-11-04'),
                           ('G_namespace',z.participant.str.startswith('G')),('fields_agree',z.configuration_status=='recorded_fields_agree'),
                           ('both_full',(z.bandit==2)&(z.sst==2)),('spacing',~(z.interval_days<7))]:
            mean(group+'_'+col,z[mask],col,unit,'trajectory.csv','sensitivity only, recorded label bootstrap')
    for task,d in [('bandit',b),('sst',ss)]:
        availability=d.groupby('participant').session.nunique()
        for need in [1,2,3]:
            entry(f'{task}_at_least_{need}','recorded IDs',len(availability),len(d),int((availability>=need).sum()),
                  [None,None],'distinct visit numbers, no condition inference','bandit_visits.csv' if task=='bandit' else 'sst_runs.csv')
    short=load('behavior/session_metrics.csv').query("cohort=='experimental_candidate' and phase in ['pre-stim','post-stim']").merge(v[VISIT],on=VISIT)
    for task,cols in [('bandit',['choice_accuracy','p_stay_win','p_shift_loss']),('sst',['go_rt_mean_ms','go_accuracy','stop_success_rate'])]:
        h=short[(short.task==task)&(short.n_runs==1)]
        for metric in cols:
            paired('brief_post_pre_'+metric,h,metric,VISIT,'phase','pre-stim','post-stim',
                   'ms' if metric.endswith('ms') else 'fraction','behavior/session_metrics.csv')
    return z


def neural(z):
    g=erp_data()
    links=load('recording_links.csv').query('status=="one_recorded_match"')
    c=load('carriers.csv').merge(links[['recording','participant','collection_date']],on='recording',validate='many_to_one')
    c=c[(c.method=='v14')&(c.stage=='unstable_or_absent')]
    for (task,event),q in c.groupby(['task','event']):
        name=task+'_'+event
        mean('power_'+name,q,'band_db','dB','carriers.csv','adequate yield, no peak requirement')
        for phase,h in q.groupby('phase'):
            mean(phase+'_'+name,h,'band_db','dB','carriers.csv')
        paired('power_post_pre_'+name,q,'band_db',VISIT,'phase','pre','post','dB','carriers.csv')
        z=z.merge(q[q.phase=='pre'][VISIT+['band_db']].rename(columns={'band_db':name}),on=VISIT,how='left',validate='one_to_one')
        rho('pre_'+name+'_behavior',z,name,'ssrt_ms' if task=='sst' else 'accuracy','trajectory.csv')
    z=z.merge(g[g.phase=='pre'][VISIT+['response','theta']],on=VISIT,how='left',validate='one_to_one')
    for col in ['response','theta']:
        rho('pre_'+col+'_behavior',z,col,'accuracy','trajectory.csv')
    z.to_csv(OUT/'trajectory.csv',index=False)
    pre=links.query('phase=="pre" and spectrum_status=="fit"').copy()
    repeats=[]
    for task,q in pre.sort_values('collection_date').groupby('task'):
        for band,tolerance in [('theta',1),('beta',3)]:
            col=band+'_hz'
            dif=q.groupby('participant')[col].diff().abs()
            for p,d in q.groupby('participant'):
                if len(d)<2: continue
                repeats.append(dict(participant=p,task=task,band=band,opportunities=len(d)-1,
                    pairs=int(dif.loc[d.index].notna().sum()),close=int((dif.loc[d.index]<=tolerance).sum()),
                    mean_absolute_error=dif.loc[d.index].mean()))
    # A repeat is informative only relative to the frequency spread across labels.
    for task,q in pre.groupby('task'):
        a=q.sort_values('collection_date').copy()
        a['earlier']=a.groupby('participant').beta_hz.shift()
        a=a.dropna(subset=['earlier','beta_hz'])
        a['error']=(a.beta_hz-a.earlier).abs()
        a['others']=[(a.loc[a.participant!=r.participant,'beta_hz']-r.earlier).abs().mean() for r in a.itertuples()]
        a['advantage']=a.others-a.error
        for term in ['error','advantage']:
            mean('repeat_'+task+'_'+term,a,term,'Hz','recording_links.csv','adjacent baseline pairs, label bootstrap, other-label reference held fixed')
    pd.DataFrame(repeats).to_csv(OUT/'repeats.csv',index=False)
    e=load('tfr.csv').merge(links[['recording','theta_hz','beta_hz']],on='recording')
    for band in ['theta','beta']:
        q=e[(e.band==band)&(e.phase=='pre')&e.avi_edge.eq(False)]
        for task,h in q.groupby('task'):
            h=h.copy()
            h['distance']=(h['avi_hz']-h[band+'_hz']).abs()
            mean('distance_'+task+'_'+band,h,'distance','Hz','tfr.csv + recording_links.csv','interior extrema and periodic fits on the same pre file')
    pool=load('pooled.csv')
    ids=set(links.recording)
    pool=pool[pool.recordings.map(lambda v: set(v.split('|'))<=ids)].copy()
    pool['change']=(pool.pooled_hz-pool.pre_hz).abs()
    pool.to_csv(OUT/'pooled_linked.csv',index=False)
    for band,q in pool.groupby('band'):
        mean('pool_shift_'+band,q,'change','Hz','pooled_linked.csv','descriptive displacement including boundaries')
    return z


def predictions():
    lt=load('learning_trials.csv')[['participant','source_file']].drop_duplicates()
    for measure,field in [('psis','loo'),('held','held_elpd')]:
        d=lt
        for m in ['single','dual','single_k','dual_k']:
            d=d.merge(load(f'{measure}_{m}.csv')[['source_file',field]].rename(columns={field:m}),on='source_file',validate='one_to_one')
        for a,b in [('dual_k','single_k'),('single_k','single'),('dual_k','dual')]:
            d['diff']=d[a]-d[b]
            v=d.groupby('participant')['diff'].sum().to_numpy()
            ci=np.quantile(rng().choice(v,(NBOOT,len(v))).sum(1),[.025,.975])
            entry(measure+'_'+a+'_minus_'+b,'total log score',len(v),len(d),v.sum(),ci,
                  'paired label bootstrap on fixed predictive scores, no refitting',measure+'_*.csv','learning.py + integrate.py')
    m=load('mixed_models.csv')
    for r in m[m.source=='blinded'].itertuples():
        entry(r.model+'_'+r.term,'log odds' if 'stay' in r.model else 'ms',r.participants,r.n,r.estimate,[r.low,r.high],
              'blinded mixed model, Wald interval','mixed_models.csv','models.R')


def main():
    BOOK.clear()
    z=neural(outcomes())
    predictions()
    ledger=pd.DataFrame(BOOK)
    assert ledger.result.is_unique
    ledger.to_csv(OUT/'estimates.csv',index=False)
    return z,ledger


if __name__=='__main__':
    main()
