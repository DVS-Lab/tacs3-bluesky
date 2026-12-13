"""Append aggregate results to a copy of the frozen ledger, never to the original."""
from base import *
import numpy as np
import pandas as pd
from scipy.special import logsumexp
from functools import lru_cache
from review import agree
import hashlib

PUBLIC=HERE/'results'


def main():
    verify()
    rng=np.random.default_rng(392)
    PUBLIC.mkdir(exist_ok=True)
    old=pd.read_csv(ROOT/'analysis/december_audit/results/ledger.csv')
    rows=[]
    @lru_cache(None)
    def checksum(src):
        return sha(PRIVATE/src if (PRIVATE/src).exists() else OUT/src)
    def add(name,estimate,n,src,code,unit='count',decision='December snapshot only',ids=None,lo=np.nan,hi=np.nan):
        rows.append(dict(result=name,unit=unit,n_labels=ids,observations=n,estimate=estimate,lower=lo,upper=hi,
                         decision=decision,input=src,code=code+'.py',snapshot=BASE,input_digest=checksum(src)))
    def cluster(name,d,col,src,code,unit,total=False):
        g=d.dropna(subset=[col]).groupby('participant')[col]
        a=(g.sum() if total else g.mean()).to_numpy()
        draws=rng.choice(a,(10000,len(a)))
        lo,hi=np.quantile(draws.sum(1) if total else draws.mean(1),[.025,.975])
        add(name,a.sum() if total else a.mean(),g.size().sum(),src,code,unit,
            ('Sum' if total else 'Mean')+' across recorded labels, percentile cluster bootstrap, exploratory',len(a),lo,hi)
    r=read('delivery_crosscheck.csv')
    dup=r[r.duplicated(RUN,False)]
    unique=dup.groupby(RUN).overlap_seconds.apply(lambda g:(g>0).sum()==1)
    for k,n,denom in [('original_differences',(~r.comparison.isin(['fields_agree','no_stimulation_block'])).sum(),121),
                      ('sham_observed',r.nic_sham.count(),194),('step_type_observed',r.nic_step_type.count(),194),
                      ('sham_difference',r.extended.str.contains('rampSham').sum(),121),
                      ('earlier_compatible',r.earlier_extended.count(),29),('unique_repeat_overlap',unique.sum(),len(unique)),
                      ('other_label_time_candidates',r.other_time_candidates.count(),194),
                      ('verified_delivery',0,len(r))]:
        add('delivery_'+k,n,denom,'delivery_crosscheck.csv','reconcile',decision='Configuration / time evidence only. No assignment inference.')
    s=read('channel1.csv')
    for era,g in s.groupby('era'):
        add('channel1_'+era,g.ever.sum(),len(g),'channel1.csv','evidence',decision='Standalone checks from October. Post hoc split at last flag.')
        u=g.query('not ever and ohms>0')
        add('channel1_median_'+era,u.ohms.median(),len(u),'channel1.csv','evidence','raw value','Positive non-sentinel standalone readings')
    paths=load('learning_trials.csv')[['participant','source_file']].drop_duplicates()
    reloo=read('reloo.csv').merge(paths,on='source_file',validate='many_to_one')
    for m in ['single_k','dual_k']:
        for _,x in read(m+'_ppc.csv').iterrows():
            add(m+'_ppc_'+x.metric,x.pred,500,m+'_ppc.csv','prediction','fraction',
                f'Posterior predictive median and central 95% interval. Observed {x.observed:.6f}. Outside individual intervals {x.outside}',paths.participant.nunique(),x.lo,x.hi)
        f=read(m+'_convergence.csv')
        for col,value in [('max_rhat',f.rhat.max()),('min_ess',f.ess.min())]:
            add(m+'_'+col,value,len(f),m+'_convergence.csv','prediction','diagnostic','Four chains, person parameters')
        a=reloo[reloo.model==m]
        for col,value in [('high_k',(a.k>.7).sum()),('max_k',a.k.max()),('refit',a.direct.count())]:
            add(m+'_'+col,value,len(a),'reloo.csv','prediction','diagnostic','Leave one whole run out')
    val=read('validation.csv').merge(paths,on='source_file',validate='many_to_one')
    for name,g in val.groupby('validation'):
        delta=g.groupby(['model','rep']).score.sum().unstack(0)
        dif=delta.dual_k-delta.single_k
        add(name+'_replicate_range',dif.mean(),len(dif),'validation.csv','prediction','log units',
            'Dual minus single, range over independent refits. Influential subset only for leave-one-run.',None,dif.min(),dif.max())
    held=val.query("validation=='second_run'").groupby(['participant','source_file','model']).score.apply(
        lambda a:logsumexp(a)-np.log(len(a))).unstack().reset_index()
    held['gain']=held.dual_k-held.single_k
    cluster('second_run_refit_gain',held,'gain','validation.csv','prediction','log units',True)
    for col in ['corrected','psis']:
        g=reloo.pivot(index=['participant','source_file'],columns='model',values=col).reset_index()
        g['delta']=g.dual_k-g.single_k
        cluster('dual_gain_'+col,g,'delta','reloo.csv','prediction','log units',True)
    d=read('strategy_holdout.csv').pivot(index=['participant','source_file'],columns='model',values='logscore').reset_index()
    for k in ['switch','lapse']:
        d['gain']=d[k]-d.base
        cluster(k+'_holdout_gain',d,'gain','strategy_holdout.csv','strategy','log units',True)
        a=d.groupby('participant').gain.sum()
        add(k+'_improved_labels',(a>0).sum(),len(a),'strategy_holdout.csv','strategy')
        add(k+'_gain_without_top_two',a.sort_values().iloc[:-2].sum(),len(a)-2,'strategy_holdout.csv','strategy','log units','Post hoc influence check only')
    for (m,h),a in read('strategy_recovery.csv').groupby(['model','parameter']):
        add(f'{m}_parameter_{h}_recovery',a.truth.corr(a.recovered),len(a),'strategy_recovery.csv','strategy','Pearson r','Independent simulated training designs')
        add(f'{m}_parameter_{h}_absolute_error',np.median(abs(a.truth-a.recovered)),len(a),'strategy_recovery.csv','strategy','median error')
    d=read('slowing.csv')
    for k in ['q10','median','q90','ordinary','correct','go_omission','success','ssd']:
        cluster('late_early_'+k,d,k,'slowing.csv','behavioral','fraction' if k in ['correct','go_omission','success'] else 'ms')
    for _,a in read('practice.csv').iterrows():
        add('conditional_'+a.model+'_'+a.variable,a.estimate,a.n,'practice.csv','behavioral','coefficient',
            f'Fixed intercept, cluster t interval. Joint within R2 {a.within_r2:.3f}',a.n_labels,a.lower,a.upper)
    delta=read('brief_changes.csv')
    for k in ['ssd_mean_ms','speed_relative_to_ssd','rate_first5','rate_later','delay_first5','delay_later']:
        cluster('brief_delta_'+k,delta,k,'brief_changes.csv','behavioral','s' if 'delay' in k else 'fraction' if 'rate' in k else 'ms')
    add('brief_faster_and_lower',((delta.go_rt_mean_ms<0)&(delta.stop_success_rate<0)).sum(),len(delta),'brief_changes.csv','behavioral')
    add('brief_speed_success_corr',delta.go_rt_mean_ms.corr(delta.stop_success_rate),len(delta),'brief_changes.csv','behavioral','Pearson r','Visit differences, descriptive repeated observations')
    ref=read('reference.csv')
    ref['high']=ref.filtered_r>.90
    for key,g in [('all',ref),('high',ref[ref.high]),('others',ref[~ref.high])]:
        for k in ['ratio','f3_ratio','filtered_r','raw_r','rank']:
            add('reference_'+key+'_'+k,g[k].median(),len(g),'reference.csv','review','median','One-to-one pre/post task links')
    modes=read('spatial_modes.csv')
    dates=read('reference_dates.csv')
    for label,g in [('before_or_on_nov18',dates[dates.date<='2026-11-18']),('later',dates[dates.date>'2026-11-18']),
                    ('with_sentinel',dates[dates.flagged>0]),('without_sentinel',dates[dates.flagged==0])]:
        add('opposed_dates_'+label,g.opposed.sum(),len(g),'reference_dates.csv','reference_modes','recorded ID dates',
            'Any qualifying pre/post waveform. Same-day standalone files are not physical or exact run links.')
    for label,g in [('opposed',modes[modes.opposed]),('common',modes[~modes.opposed & (modes.filtered_r>.9)])]:
        for col in ['f3_relative','f3_link','ratio','ten_sec_fraction']:
            add('spatial_'+label+'_'+col,g[col].median(),len(g),'spatial_modes.csv','reference_modes','median','Post hoc morphology grouping')
    key=read('review_key.csv').drop_duplicates('clip')
    for col in ['fp1','cheek','v14_ocular','v14_spread']:
        add('review_'+col,key[col].sum(),key[col].count(),'review_key.csv','review','clips','Enriched review sample. No human ground truth.')
    add('proxy_agreement',(key.fp1==key.cheek).sum(),len(key),'review_key.csv','review','clips','Within-sample proxy concordance, not accuracy')
    # Clinical and treatment labels are never used. Configuration strata stay private.
    dates=load('visits.csv')
    dates['incomplete']=(dates.sst+dates.bandit)<4
    dates['period']=dates.collection_date.str[:7]
    dates['epoch']=np.select([dates.collection_date<'2026-11-04',dates.collection_date<'2026-11-13'],['early','generator_change'],default='later')
    dev=read('devices.csv')
    record=load('eeg_quality.csv')[['source_file','info','session','collection_date','participant']]
    byfile=ref.merge(record,on=['participant','source_file'],validate='one_to_one').merge(
        dev[['source_file','device_token']].rename(columns={'source_file':'info'}),on='info',how='left',validate='many_to_one')
    agg=r.groupby(VISIT).agg(has_diff=('extended',lambda x:(~x.isin(['fields_agree','no_stimulation_block'])).any()),
                observed=('nic_sham','count'),program=('xml_step',lambda x:'|'.join(map(str,sorted(set(x.dropna())))))).reset_index()
    dates=dates.merge(agg,on=VISIT,how='left')
    dates['configuration']=np.where(dates.observed.fillna(0)==0,'no block',np.where(dates.has_diff.eq(True),'difference','comparable'))
    dates['program']=dates.program.replace('','unknown').fillna('unknown')
    byfile=byfile.merge(dates,on=VISIT,how='left',validate='many_to_one')
    batches=[]
    for col in ['period','epoch','configuration','program','device_token','layout']:
        for k,g in byfile.groupby(col,dropna=False):
            batches.append(dict(group=col,stratum=k,recordings=len(g),high=g.high.sum(),channel_review=g.bad.sum(),
                                median_r=g.filtered_r.median(),distinct_dates=g.collection_date.nunique()))
        if col in dates:
            for k,g in dates.groupby(col):
                batches.append(dict(group=col,stratum=k,visits=len(g),incomplete=g.incomplete.sum(),discrepancies=g.has_diff.eq(True).sum(),
                                    no_block=g.configuration.eq('no block').sum()))
                if col=='period':
                    add('incomplete_'+k,g.incomplete.sum(),len(g),'visits.csv','ledger','visits','Calendar grouping only')
    pd.DataFrame(batches).to_csv(PRIVATE/'quality_clusters.csv',index=False)
    for k,g in byfile.groupby('period'):
        add('high_correlation_'+k,g.high.sum(),len(g),'reference.csv','review','recordings','Median filtered scalp r above .90')
    d=read('band_sensitivity.csv').merge(ref[['recording','high']],on='recording',validate='many_to_one')
    paired=[]
    for ev,g in d.groupby('event'):
        name='theta' if ev.startswith('feedback') else 'beta'
        g=g.copy()
        g['clock10']=g.replay.where(g.residual<=.010)
        g['without_shared']=g.replay.where(~g.high)
        g['matched_guard']=g.replay.where(g.guarded.notna())
        for col in ['replay','low','posterior','native','guarded','matched_guard','robust','early','late','clock10','without_shared','minus50','plus50']:
            cluster(name+'_'+col,g,col,'band_sensitivity.csv','neural','dB')
        add(name+'_split_correlation',g.early.corr(g.late),len(g),'band_sensitivity.csv','neural','Pearson r','Within-recording halves across recordings, descriptive')
        for col in ['replay','low','native','posterior','guarded','clock10','without_shared','minus50','plus50']:
            p=g.pivot(index=VISIT,columns='phase',values=col).dropna().reset_index()
            p['post_minus_pre']=p['post']-p['pre']
            paired.append(p.assign(event=ev,method=col))
            if col=='replay':
                frozen=old[old.result=='power_post_pre_bandit_'+ev].iloc[0]
                assert np.isclose(p.groupby('participant').post_minus_pre.mean().mean(),frozen.estimate,atol=1e-9)
                for phase in ['pre','post']:
                    cluster(name+'_paired_'+phase,p,phase,'band_sensitivity.csv','neural','dB')
            else:
                cluster(name+'_paired_change_'+col,p,'post_minus_pre','band_sensitivity.csv','neural','dB')
        u=g.groupby(['participant','phase']).replay.mean().unstack().dropna()
        add(name+'_prepost_correlation',u['pre'].corr(u['post']),len(u),'band_sensitivity.csv','neural','Pearson r','Label means across available visits. Not a reliability coefficient.')
    pd.concat(paired).to_csv(PRIVATE/'paired_sensitivity.csv',index=False)
    more=pd.DataFrame(rows)
    assert more.result.is_unique and more.estimate.notna().all()
    more.to_csv(PUBLIC/'followup.csv',index=False,float_format='%.10g')
    original=(ROOT/'analysis/december_audit/results/ledger.csv').read_bytes()
    assert list(old)==list(more) and original.endswith(b'\n')
    (PUBLIC/'ledger.csv').write_bytes(original+more.to_csv(index=False,header=False,float_format='%.10g').encode())
    print('Frozen rows',len(old),'New',len(more))


if __name__=='__main__':main()
