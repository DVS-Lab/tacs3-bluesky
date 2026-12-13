"""Aggregate facts, denominators and source hashes for the frozen December report."""
import json
import numpy as np
import pandas as pd
from common import OUT, HERE, BASE, V14, V12, IMP, VISIT, sha, load

PUBLIC=HERE/'results'


def build(estimates):
    facts=[]
    def block(unit,decision,source,code,values,n=None,snapshot=BASE):
        for name,x in values.items():
            facts.append(dict(result=name,unit=unit,observations=n,estimate=x,
                         decision=decision,input=source,code=code,snapshot=snapshot))
    def js(filename):
        return json.loads((OUT/filename).read_text())
    nov=js('november.json')
    block('as named, SSRT in ms, rates as fractions','November visit means, original selection',
          'november.json','history.py',{f'nov_{k}':v for k,v in nov.items() if k!='commit'},snapshot=nov['commit'])
    cov=js('coverage.json')
    block('files','snapshot outside stimuli directory','sources.csv','inventory.py',
          dict(cov['kinds'],total_files=cov['files'],unique_streams=cov['all_eeg_contents']))
    b=js('behavior_results.json')
    block('counts','candidate active runs before holding out inconsistent dates','behavior_results.json','behavior.py',
          {k:v for k,v in b.items() if k!='withheld'})
    q=load('behavior/manifest.csv')
    x=q.query('phase=="active" and cohort=="experimental_candidate"')
    block('files','candidate active paths','behavior/manifest.csv','inventory.py',
          x.exclusion_reason.fillna('selected').str.split(':').str[0].value_counts().add_prefix('file_').to_dict(),len(x))
    for task,m in x[x.selected].groupby('task'):
        block('range','selected active source files','behavior/manifest.csv','inventory.py',
              {task+'_'+c+'_'+a:getattr(m[c],a)() for c in ['trial_count','duration_s'] for a in ['min','max']},len(m))
    h=load('behavior/session_metrics.csv').query('phase=="active" and cohort=="experimental_candidate"')
    block('visit means or counts','same definition as November','behavior/session_metrics.csv','history.py + ledger.py',
          dict(dec_transitions=(h.n_win_transitions+h.n_loss_transitions).sum(),dec_ssrt=h.loc[h.ssrt_valid==True,'ssrt_ms'].mean(),
               **{'dec_'+k:h[k].mean() for k in ['p_stay_win','p_shift_loss','choice_accuracy','stop_success_rate']}))
    v=load('visits.csv')
    un=v[~v.date_conflict]
    mood=load('mood.csv')
    block('counts','candidate dates, then remove repeated visit numbers','visits.csv + mood.csv','behavior.py',
          dict(dated=len(v),nominal=v[['participant','session']].drop_duplicates().shape[0],clear=len(un),
               full_panas=(mood.groupby(VISIT).panas_ok.sum()==4).sum(),missing_panas=(~mood.panas_ok).sum(),
               g_ids=v[v.participant.str.startswith('G')].participant.nunique(),
               **{'visits_'+str(k):x for k,x in un.groupby('participant').size().value_counts().items()}))
    for key in ['sst_runs','bandit_visits']:
        m=load(key+'.csv')
        cols=['n_ssd_state_mismatch','n_ssd_timing_mismatch','early','ssrt_valid'] if key=='sst_runs' else ['transitions','n_runs']
        block('counts','before conflicting date filter',key+'.csv','behavior.py',
              {'raw_'+k:m[k].sum() for k in cols},len(m))
    for tag in ['model_comparison','model_recovery','condition_recovery']:
        data=js(tag+'.json')
        if tag=='model_comparison':
            for row in data:
                vals={k:v for k,v in row.items() if k not in ('model','observed','ppc')}
                for k,array in zip(['obs','lo','pred','hi'],[row['observed']]+row['ppc']):
                    for i,label in enumerate(['accuracy','stay','shift']): vals[k+'_'+label]=array[i]
                block('as named','blinded fit and posterior predictive simulation',tag+'.json','learning.py',
                      {row['model']+'_'+k:v for k,v in vals.items()},row['n_runs'])
        elif tag=='model_recovery':
            for model,g in pd.DataFrame(data).groupby('generating'):
                vals=dict(recovered=(g.winner==model).sum())
                for field in ['spearman','absolute_error']:
                    for i,value in enumerate(np.median(np.stack(g[field]),axis=0)):
                        vals[field+'_'+str(i)]=value
                block('synthetic','true generator, parameter order as in learning.py',tag+'.json','learning.py',
                      {'test_'+model+'_'+k:v for k,v in vals.items()},len(g))
        else:
            for r in data:
                for i,sign in enumerate(['plus','minus']):
                    block('learning rate','synthetic within-person difference only',tag+'.json','learning.py',
                          {f'sim_{r["other"]}_{sign}_{k}':x[i] for k,x in zip(['truth','mean','low','high'],
                           [r['truth'],r['mean']]+r['interval'])},r['n'])
    eeg=load('eeg_quality.csv')
    block('streams','all distinct bytes','eeg_quality.csv','signals.py',eeg.status.value_counts().to_dict(),len(eeg))
    for name,d in [('prepost',eeg[eeg.phase.isin(['pre','post'])]),('numbered',eeg[eeg.phase.eq('numbered')])]:
        g=d[d.status=='checked']
        block('counts or medians','metadata confirmed rows and start time','eeg_quality.csv','signals.py',
              {name+'_'+k:v for k,v in dict(records=len(g),raw_high=(g.raw_r>=.95).sum(),band_high=(g.filtered_r>=.95).sum(),
              raw_r=g.raw_r.median(),filtered_r=g.filtered_r.median(),rank=g.filtered_rank.median(),
              reref=g.average_r.median(),reref_rank=g.average_rank.median(),pc1=g.filtered_pc1.median(),
              markers=g.markers_255.sum(),reported_loss=g.packet_loss.sum(),four=(g.declared==4).sum()).items()},len(g))
        chan=load('channel_quality.csv').merge(g[['source_file']])
        chan.loc[chan.label.isin(['EXT','EOG1']),'label']='cheek'
        for ch,u in chan.groupby('label'):
            if len(u)<10: continue
            block('counts or medians','2 s windows, bad or flat above one fifth','channel_quality.csv','signals.py',
                  {name+'_'+ch+'_'+k:v for k,v in dict(bad=(u.bad_share>.2).sum(),flat=(u.flat_share>.2).sum(),
                   rail=(u.repeated_extreme_share>.01).sum(),drift=u.median_absolute_drift_uv_sec.median(),
                   theta_uv2=u.theta_uv2.median(),beta_uv2=u.beta_uv2.median()).items()},len(u))
    jobs=js('jobs.json')['jobs']
    block('recordings','restarts require one match and no competing overlaps','jobs.json','common.py',
          dict(jobs=len(jobs),recovered=sum(j.get('match_evidence')=='unique_nonoverlapping_absolute_clock' for j in jobs)))
    cov=load('recording_links.csv')
    block('recordings','exact active visit and unique recording','recording_links.csv','timing.py',cov.status.value_counts().to_dict(),len(cov))
    d=cov[cov.status=='one_recorded_match']
    c=load('carriers.csv')
    for version,p in c.groupby('method'):
        values=p.stage.fillna('input_error').value_counts().to_dict()
        values.update(accepted=p.status.eq('pass').sum(),overlap_fail=p.error.eq('event_recording_overlap_below_threshold').sum(),
          clock_fail=p.error.eq('event_unix_lsl_clock_inconsistency').sum(),candidates=p.candidate_hz.count(),
          found80=(p.bootstrap_detection_fraction>=.8).sum(),
          med_overlap=p.loc[p.error.eq('event_recording_overlap_below_threshold'),'event_overlap_fraction'].median(),
          med_residual=p.loc[p.error.eq('event_unix_lsl_clock_inconsistency'),'unix_lsl_max_offset_residual_sec'].median())
        block('event analyses or median','common input checks, all task recordings','carriers.csv','carriers.py',
              {version+'_'+k:v for k,v in values.items()},len(p),BASE+' + '+(V14 if version=='v14' else V12))
    for task,p in d[d.phase=='pre'].groupby('task'):
        values=dict(fit=p.spectrum_status.eq('fit').sum(),theta=p.theta_hz.count(),beta=p.beta_hz.count(),
                    theta_split=p.theta_repeat.sum(),beta_split=p.beta_repeat.sum(),
                    alpha_route=p.theta_route.eq('IAF_minus_5').sum(),fixed_route=p.theta_route.eq('fixed_fallback').sum())
        block('recordings','one matched baseline per task','recording_links.csv','spectra.py',
              {task+'_baseline_'+k:v for k,v in values.items()},len(p))
    for (task,band),g in load('repeats.csv').groupby(['task','band']):
        block('pairs','chronologically adjacent fitted baselines','repeats.csv','integrate.py',
              {'repeat_'+task+'_'+band+'_'+k:g[k].sum() for k in ['opportunities','pairs','close']},len(g))
    t=load('tfr.csv')
    for version in ['1p3','1p5']:
        diff=t[version+'_difference'].dropna()
        block('common numeric cells','same nominal label and visit, batch inputs unverified','tfr.csv','spectra.py',
              {version+'_match':diff.eq(0).sum()},len(diff))
    for (task,band),p in t.merge(d[['recording']]).query('phase=="pre" and avi_hz.notna()').groupby(['task','band']):
        block('recordings','Avi TFR, all finite pre extrema on linked recordings','tfr.csv','spectra.py',
              {task+'_'+band+'_edge':p.avi_edge.sum(),task+'_'+band+'_jamie_edge':p.jamie_edge.sum(),
               task+'_'+band+'_n_jamie':p.jamie_hz.count()},len(p))
    for band,p in load('pooled_linked.csv').groupby('band'):
        block('visits','both recordings, retrospective','pooled_linked.csv','spectra.py',{'pooled_edge_'+band:p.edge.sum()},len(p))
    for mode,p in load('spectral_challenge.csv').groupby('mode'):
        block('simulated records','fixed power spectra model','spectral_challenge.csv','challenge.py',
              {mode+'_'+k:v for k,v in dict(theta=p.theta_hz.count(),beta=p.beta_hz.count(),
               theta_repeat=p.theta_repeat.sum(),beta_repeat=p.beta_repeat.sum()).items()},len(p))
    tests=js('carrier_heldout.json')
    for s in tests['summary']:
        block('simulations','archived locked test','carrier_heldout.json','carrier_control.py',
              {'control_'+s['scenario']+'_'+str(s['strength'])+'_'+k:s[k] for k in ['accepted','correct_location']},s['datasets'],V14)
    for (method,mode),u in load('injections.csv').query('before and recording!="synthetic_background"').groupby(['method','mode']):
        block('native windows, µV for change and target','before-pass only','injections.csv','challenge.py',
              {'inject_'+method+'_'+mode+'_'+k:v for k,v in dict(kept=u.after.sum(),change=u.change.median(),target=u.target.median()).items()},len(u))
    e=load('erp_pairs.csv')
    for key,g in e.groupby('method'):
        block('counts','at least 10 per outcome, matched active visit','erp_pairs.csv','events.py + integrate.py',
              {key+'_erp_'+k:v for k,v in dict(records=len(g),pairs=(g.groupby(VISIT).size()==2).sum(),
               trials=g.n_a.sum()+g.n_b.sum(),win=g.n_a.sum(),loss=g.n_b.sum(),labels=g.participant.nunique()).items()})
    t=load('erp_trials.csv')
    block('eligible events','all input-valid Bandit and SST, first segmented failure','erp_trials.csv','events.py',
          t.issue.fillna('before_ocular').value_counts().add_prefix('seg_').to_dict(),len(t))
    for r in load('impedance_summary.csv').itertuples():
        for k in ['any_flag','persistent','flags','isolated','zero','high_other']:
            block('files' if k in ['any_flag','persistent'] else 'readings','exact 150000 distinguished from zero and other values exceeding 20000',
                  'impedance_summary.csv','delivery.py',{f'{r.denominator}_{r.period}_{r.export_type}_ch{r.channel}_{k}':getattr(r,k)},
                  r.files if k in ['any_flag','persistent'] else r.n,BASE+' + '+IMP)
    p=load('protocol_history.csv')
    r=load('run_delivery.csv')
    v=load('visit_delivery.csv')
    i=load('impedance.csv').query('channel==1')
    after=p.query('generated and current and commit_date>"2026-11-04"')
    last=i[i.current & i.ever & i.export_type.eq('standalone')].timestamp.max()
    vals=dict(historical_programs=len(p),current_generated=(p.current&p.generated).sum(),
              after_edit=len(after),after_type0=(after.stepType==0).sum(),after_type7=(after.stepType==7).sum(),
              after_sham0=(after.rampSham==0).sum(),numbered_infos=len(r),matching=(r.comparison=='fields_agree').sum(),
              earlier_matching=r.earlier_matching_blobs.notna().sum(),no_block=r.samples.isna().sum(),zeros=r.samples.eq(0).sum(),
              different=(r.samples.notna()&r.comparison.ne('fields_agree')).sum(),extra=v.extra_numbered.sum(),
              empty_imp=((i.observations==0)&i.current).sum(),historical_imp=(~i.current).sum(),
              historical_flag=i[~i.current].ever.sum(),after_last_flag=((i.timestamp>last)&i.current&i.export_type.eq('standalone')).sum(),
              **v.configuration_status.value_counts().to_dict())
    block('counts','program files or numbered NIC records or dated visits, as named',
          'protocol_history.csv + run_delivery.csv + visit_delivery.csv + impedance.csv','delivery.py',vals)
    clean=load('recording_links.csv')
    e=load('erp_inputs.csv').merge(clean[clean.status=='one_recorded_match'][['recording']])
    p=load('erp_means.csv').query("method=='local_1hz' and n>=10").merge(clean[clean.status=='one_recorded_match'][['recording']])
    check=load('clock_review.csv').query('selected and column=="feedback_onset_unix_time"')
    x=load('behavior/manifest.csv').query("selected and phase=='active' and cohort=='experimental_candidate'")
    tests=load('mixed_models.csv').query('source=="simulation"')
    block('counts or seconds','input status, threshold by event or diagnostic per ID as named',
          'erp_inputs.csv + erp_means.csv + clock_review.csv','events.py + timing.py',
          dict(feedback_events=e.query("task=='bandit' and error.isna()").eligible.sum(),
               feedback_files=len(e.query("task=='bandit' and error.isna()")),stop_success_available=p.kind.eq('stop_success').sum(),
               stop_failure_available=p.kind.eq('stop_failure').sum(),feedback_gap=check.median_interval.median(),
               two_names=clean.status.eq('one_recorded_match').sum()))
    block('model counts','separate simulated data','mixed_models.csv','models.R',
          dict(simulated_fits=tests.model.nunique(),singular_fits=tests[tests.singular].model.nunique()))
    block('counts','active candidate and auxiliary records','behavior/manifest.csv + recording_links.csv','inventory.py + spectra.py',
          dict(sst_trials=x[x.task=='sst'].trial_count.sum(),all_spec=clean.spectrum_status.eq('fit').sum(),
               pilot_active=len(q.query("selected and phase=='active' and cohort=='pilot'")),
               test_active=len(q.query("selected and phase=='active' and cohort=='test'")),
               unresolved_active=len(q.query("selected and phase=='active' and cohort=='unverified_identity'"))))
    for k,g in load('impedance.csv').query('channel==1 and current and export_type=="standalone"').groupby('period'):
        block('days and paths','known dates, all current standalone checks','impedance.csv','delivery.py',
              {k+'_days':g.timestamp.str[:10].nunique(),k+'_flag_days':g[g.ever].timestamp.str[:10].nunique()},len(g))
    block('files','selected by the original package across phases','behavior/manifest.csv','inventory.py',
          dict(all_selected=q.selected.sum(),active_candidate_paths=len(x)+
            len(q.query("not selected and phase=='active' and cohort=='experimental_candidate'"))))
    active=load('bandit_visits.csv').query('eligible and not date_conflict')
    block('counts','session QC plus date hold','bandit_visits.csv','behavior.py',
          dict(bandit_analytic_runs=active.n_runs.sum(),bandit_analytic_transitions=active.transitions.sum()),len(active))
    for (task,event),g in c.query('method=="v14"').groupby(['task','event']):
        block('event analyses','all recordings, v1.4 input or first QC stage','carriers.csv','carriers.py',
              {'v14_'+task+'_'+event+'_'+k:v for k,v in g.stage.fillna('input_error').value_counts().items()},len(g))
    hist=load('asset_history.csv')
    for item,tag in [('protocol_generator.exe','generator_exe'),('calculate_theta_beta.exe','frequency_exe'),
                     ('code/protocol_generator.py','generator_source'),('code/bandit_main.py','bandit_source'),
                     ('code/sst_main.py','sst_source')]:
        latest=hist[hist.source_file==item].commit_date.max()
        block('YYYYMMDD','latest Git change through frozen main','asset_history.csv','delivery.py',
              {tag+'_last_day':int(latest.replace('-',''))})
    inst=load('impedance.csv').query('current and channel==1 and export_type=="continuous" and observations>0')
    block('continuous logs','usable rows, provisional time and run link','impedance.csv','delivery.py',
          dict(continuous_usable=len(inst),continuous_info=inst.info_file.notna().sum()),len(inst))
    block('records','exact end date, current standalone flags','impedance.csv','delivery.py',
          dict(last_flag_date=int(last[:10].replace('-',''))))
    controls=load('injections.csv')
    block('records','injection background before filtering','injections.csv','challenge.py',
          dict(raw_backgrounds=controls.query('recording!="synthetic_background"').recording.nunique(),
               clean_seg_kept=controls.query('recording=="synthetic_background" and method=="seg" and mode=="frontal_erp"').after.sum()))
    block('cells','comparable nonzero differences by task','tfr.csv','spectra.py',
          {tag+'_'+task+'_disagreements':(g[tag+'_difference'].abs()>0).sum()
           for task,g in load('tfr.csv').groupby('task') for tag in ['1p3','1p5']})
    result=pd.concat([estimates[estimates.n_labels>=4],pd.DataFrame(facts)],ignore_index=True)
    if not result.result.is_unique: raise ValueError(result.result[result.result.duplicated()].tolist())
    from functools import lru_cache
    @lru_cache(None)
    def digests(s):
        hashes=[sha(p) for x in s.split(' + ') for p in sorted(OUT.glob(x)) if p.is_file()]
        if not hashes: raise ValueError('No provenance for '+s)
        return ' '.join(hashes)
    result['input_digest']=result.input.map(digests)
    result.to_csv(PUBLIC/'ledger.csv',index=False,float_format='%.10g')
    return result.set_index('result')
