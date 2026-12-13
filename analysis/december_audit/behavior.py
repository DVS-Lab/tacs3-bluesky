"""Blinded task outcomes with separate registration and engineering gates."""
from collections import Counter
import json
import numpy as np
import pandas as pd
from common import OUT, VISIT, load, write_json
from behavioral_analysis.sst import integration_ssrt

RUN=VISIT+['task','run']
ACTIVE='phase=="active" and cohort=="experimental_candidate"'


def sst_run(g,total_stops):
    go=g[~g.is_stop]
    stop=g[g.is_stop]
    rt=go.loc[go.responded,'rt_s'].to_numpy()
    failed=stop[stop.responded]
    go_ok=go[go.go_accuracy_value==1]
    p=stop.responded.mean()
    omissions=int((~go.responded).sum())
    # A response before display counts as a failed stop. No physical delay exists
    # for that trial. The state before the trial defines its scheduled delay.
    latency=integration_ssrt(rt,p,stop.ssd_used_s,omissions)
    strict=integration_ssrt(rt,p,stop.observed_ssd_s.dropna(),omissions)
    saved=integration_ssrt(rt,p,stop.ssd_saved_s,omissions)
    reasons=[]
    if total_stops<50: reasons.append('person_under_50_stops')
    if omissions/len(go)>.25: reasons.append('omissions')
    if go.go_accuracy_value.mean()<.6: reasons.append('go_accuracy')
    if not .25<=p<=.75: reasons.append('response_probability')
    if not len(go_ok) or failed.rt_s.mean()>=go_ok.rt_s.mean(): reasons.append('race')
    if not np.isfinite(latency) or latency<0: reasons.append('negative_or_missing')
    if g[['invalid_event','missing_stop_signal','ssd_timing_mismatch','ssd_state_mismatch']].any().any():
        reasons.append('technical')
    # Trials immediately following stop trials only, within the original run.
    after=g.rt_s.where((~g.is_stop) & g.responded)
    prev_fail=(g.is_stop & g.responded).shift(fill_value=False)
    prev_success=(g.is_stop & ~g.responded).shift(fill_value=False)
    return dict(n_stops=len(stop),person_stops=total_stops,p_success=1-p,
        n_displayed=stop.observed_ssd_s.notna().sum(),early=int(stop.response_before_stop_display.sum()),
        mean_observed_ms=1000*stop.observed_ssd_s.mean(),mean_used_ms=1000*stop.ssd_used_s.mean(),
        ssrt_ms=latency*1000 if not reasons else np.nan,observed_only_ms=strict*1000 if not reasons else np.nan,
        saved_ssrt_ms=saved*1000 if not reasons else np.nan,ssrt_eligible=not reasons,
        reasons=';'.join(reasons),pes_ms=1000*(after[prev_fail].mean()-after[prev_success].mean()),
        go_rt_ms=1000*go.rt_s.mean(),go_accuracy=go.go_accuracy_value.mean(),
        omission_rate=omissions/len(go),bet=g.bet.iloc[0],
        go_rt_half_change_ms=1000*(go.rt_s.iloc[len(go)//2:].mean()-go.rt_s.iloc[:len(go)//2].mean()))


def bandit_visit(g):
    valid=g[g.valid_choice]
    side=np.where(valid.choice==1,valid.slot1_position,valid.slot2_position)
    dominant=pd.Series(side).value_counts(normalize=True).max() if len(side) else np.nan
    # Counterbalanced flowers reset between runs. A persistent choice of one
    # flower within a run is also checked separately as a sensitivity.
    flower=valid.chosen_flower.value_counts(normalize=True).max()
    max_run=valid.groupby('source_file').chosen_flower.apply(lambda s:s.value_counts(normalize=True).max()).max()
    wins=g.prev_reward.eq(1)
    losses=g.prev_reward.eq(0)
    reason=[]
    if len(valid)<.8*len(g): reason.append('valid_under_80pct')
    if g.mapping_conflict.any() or g.feedback_conflict.any() or g.contingency_conflict.any() or valid.reward_valid.isna().any():
        reason.append('technical')
    if min(wins.sum(),losses.sum())==0: reason.append('no_transitions')
    if dominant>.95: reason.append('one_side')
    if flower>.95: reason.append('one_stimulus')
    if not np.isfinite(valid.rt_ms.median()) or valid.rt_ms.median()<200: reason.append('rt')
    return dict(p_win=g.loc[wins,'stay'].mean(),p_loss=g.loc[losses,'shift'].mean(),
        transitions=wins.sum()+losses.sum(),post_win=wins.sum(),post_loss=losses.sum(),valid_rate=len(valid)/len(g),
        accuracy=g.choice_accuracy.mean(),reward=g.reward_valid.mean(),rt_ms=g.rt_ms.median(),
        dominant_side=dominant,dominant_flower=flower,most_within_run=max_run,
        eligible=not reason,reasons=';'.join(reason),sensitivity=not reason and min(wins.sum(),losses.sum())>=10 and max_run<=.95)


def mood(g):
    ratings=[]
    for i in range(1,11):
        r=g[f'panas_rating_{i}'].dropna().unique()
        v=g[f'panas_valence_{i}'].dropna().unique()
        if len(r)!=1 or not 1<=r[0]<=5 or len(v)!=1 or v[0]!=('positive' if i<=5 else 'negative'):
            return dict(panas_ok=False,pa=np.nan,na=np.nan)
        ratings.append(r[0])
    return dict(panas_ok=True,pa=sum(ratings[:5]),na=sum(ratings[5:]))


def groups(frame,keys,fn):
    return pd.DataFrame([dict(zip(keys,index),**fn(g)) for index,g in frame.groupby(keys)])


def process():
    frames=[load('behavior/'+name+'_trials.csv').query(ACTIVE).copy() for name in ('bandit','sst')]
    b,s=frames
    for c in ('is_stop','responded'):
        if s[c].isna().any(): raise ValueError('Unresolved response status')
        s[c]=s[c].astype(bool)
    t=load('behavior/run_metrics.csv').query(ACTIVE)
    session=load('behavior/session_metrics.csv').query(ACTIVE)
    conflicts=session.groupby(['participant','session']).collection_date.nunique()
    repeated=set(conflicts[conflicts>1].index)
    session['date_conflict']=[(p,v) in repeated for p,v in zip(session.participant,session.session)]
    visit=session[VISIT+['date_conflict']].drop_duplicates()
    visit['date']=pd.to_datetime(visit.collection_date)
    visit=visit.sort_values('date')
    visit['interval_days']=visit.groupby('participant').date.diff().dt.days
    visit['observed_order']=visit.groupby('participant').cumcount()+1
    visit.merge(t.groupby(VISIT+['task']).size().unstack(fill_value=0).reset_index(),on=VISIT).to_csv(OUT/'visits.csv',index=False)
    band=groups(b,VISIT,bandit_visit)
    band=band.merge(session[session.task=='bandit'][VISIT+['task_order','n_runs','pre_reversal_accuracy','post_reversal_accuracy','perseverative_choice_rate','date_conflict']],on=VISIT,validate='one_to_one')
    band.to_csv(OUT/'bandit_visits.csv',index=False)
    kept=b.merge(band.query('eligible and not date_conflict')[VISIT],on=VISIT,validate='many_to_one')
    kept.to_csv(OUT/'learning_trials.csv',index=False)
    nstop=s.groupby('participant').is_stop.sum()
    stop=groups(s,RUN,lambda g:sst_run(g,nstop[g.participant.iloc[0]]))
    stop=stop.merge(t[RUN+['task_order','ssrt_valid','n_ssd_state_mismatch','n_ssd_timing_mismatch']],on=RUN,validate='one_to_one')
    stop=stop.merge(visit[VISIT+['date_conflict']],on=VISIT,validate='many_to_one')
    # Apply the person threshold again *after* quarantining conflicting dates.
    usable=stop.loc[~stop.date_conflict].groupby('participant').n_stops.sum()
    stop['usable_stops']=stop.participant.map(usable).fillna(0).astype(int)
    stop['analysis_eligible']=stop.ssrt_eligible & ~stop.date_conflict & (stop.usable_stops>=50)
    stop['analysis_reason']=np.select([stop.date_conflict,stop.usable_stops<50],
                                       ['date_conflict','under_50_after_date_hold'],default=stop.reasons)
    stop.to_csv(OUT/'sst_runs.csv',index=False)
    pooled=groups(s,VISIT,lambda g:sst_run(g,nstop[g.participant.iloc[0]]))
    pooled=pooled.merge(session[session.task=='sst'][VISIT+['ssrt_valid','ssrt_ms','n_runs']],on=VISIT,suffixes=('','_legacy'))
    pooled=pooled.merge(visit[VISIT+['date_conflict']],on=VISIT,validate='one_to_one')
    pooled['usable_stops']=pooled.participant.map(usable).fillna(0).astype(int)
    pooled['analysis_eligible']=pooled.ssrt_eligible & ~pooled.date_conflict & (pooled.usable_stops>=50)
    pooled.to_csv(OUT/'sst_pooled.csv',index=False)
    moods=pd.concat([groups(f,RUN,mood) for f in frames],ignore_index=True).merge(
        t[RUN+['start_unix_s','task_order','run_order','duration_s']],on=RUN,validate='one_to_one')
    moods['elapsed_min']=(moods.start_unix_s-moods.groupby(VISIT).start_unix_s.transform('min')+moods.duration_s)/60
    moods.to_csv(OUT/'mood.csv',index=False)
    results=dict(observed_ids=visit.participant.nunique(),visits=len(visit),repeat_dates=len(repeated),
        both_tasks=len(band.merge(pooled,on=VISIT)),full_visits=int((t.groupby(VISIT).size()==4).sum()),
        short_intervals=int((visit.interval_days<7).sum()),bandit_visits=len(band),bandit_eligible=int(band.eligible.sum()),
        bandit_sensitivity=int(band.sensitivity.sum()),bandit_runs=b.source_file.nunique(),bandit_trial_count=len(b),
        sst_visits=len(pooled),sst_runs=len(stop),eligible_SSRT_runs=int(stop.ssrt_eligible.sum()),
        analyzed_ssrt_runs=int(stop.analysis_eligible.sum()),quarantine_ssrt_runs=int(stop.date_conflict.sum()),
        under_50_after_date_hold=int((~stop.date_conflict & (stop.usable_stops<50)).sum()),
        strict_pooled=int(pooled.ssrt_valid.sum()),person_gate_pooled=int(pooled.ssrt_eligible.sum()),
        n_panas=int(moods.panas_ok.sum()),total_stops=int(stop.n_stops.sum()),observed_ssd=int(stop.n_displayed.sum()),
        early_stops=int(stop.early.sum()),withheld=dict(Counter(stop.loc[~stop.ssrt_eligible,'reasons'])))
    write_json(OUT/'behavior_results.json',results)
    print(results)


if __name__=='__main__':
    process()
