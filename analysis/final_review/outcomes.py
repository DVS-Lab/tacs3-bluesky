"""Build one assigned analysis from validated source cells, never from device fields."""
from assignment import *
from behavior import sst_run, ACTIVE
SLOT=REC+['task','run']


def blinded_sources():
    b,s=[load('behavior/'+k+'_trials.csv').query(ACTIVE).rename(columns=REN) for k in TASKS]
    for col in ['is_stop','responded']:
        require(not s[col].isna().any(),'Unresolved response')
        s[col]=s[col].astype(bool)
    b=b[REC+['source_file','trial_num','run','valid_wsls','prev_reward','stay','shift','valid_choice','reward_valid','choice','current_good','flower1','flower2']]
    v=load('bandit_visits.csv').rename(columns=REN)
    e=prev('band_sensitivity.csv').rename(columns=REN)
    e['opposed']=e.recording.isin(prev('spatial_modes.csv').query('opposed').recording)
    return dict(trials=b,bandit=v,sst=s,mood=load('mood.csv').rename(columns=REN),
                eeg=e,settings=prev('delivery_crosscheck.csv').rename(columns=REN))


def transitions(b):
    unique(b,['source_file','trial_num'])
    g=b.groupby(REC+['run','source_file'])
    ok=g.trial_num.diff().eq(1)&b.valid_choice&g.valid_choice.shift(fill_value=False)
    ok &= b.prev_reward.eq(g.reward_valid.shift())&b.prev_reward.isin([0,1])&b.stay.isin([0,1])&b['shift'].eq(1-b.stay)
    require((ok|~b.valid_wsls).all(),'Broken within-run adjacency')
    return b[b.valid_wsls].copy()


def score_sst(s):
    totals=s.groupby('study_id').is_stop.sum()
    result=[]
    for keys,g in s.groupby(REC+['study_id']):
        n=totals.loc[keys[-1]]
        for run,h in [('pooled',g),*g.groupby('run')]:
            result.append(dict(zip(REC+['study_id'],keys),run=str(run),**sst_run(h,n)))
    return pd.DataFrame(result,columns=REC+['study_id','run','n_stops','person_stops','reasons','ssrt_eligible',
                         'ssrt_ms','p_success','go_rt_ms','go_accuracy','omission_rate'])


def check_blinded(src,expected):
    for name,d in src.items():
        if name!='settings': subset(d,expected,REC)
    adj=transitions(src['trials'])
    counts=adj.groupby(REC).size().reindex(src['bandit'].set_index(REC).index,fill_value=0)
    require(np.array_equal(counts,src['bandit'].transitions),'Frozen transition counts drifted')
    z=score_sst(src['sst'].assign(study_id=src['sst'].recorded_id))
    runs=z[z.run!='pooled']
    old=load('sst_runs.csv').rename(columns=REN)
    old['run']=old.run.astype(str)
    test=runs.merge(old,on=REC+['run'],validate='one_to_one')
    require(len(test)==len(old)==len(runs) and np.allclose(test.ssrt_ms_x,test.ssrt_ms_y,equal_nan=True),'SSRT drift')
    p=src['eeg'].pivot(index=REC+['event'],columns='phase',values='replay').dropna()
    before=prev('paired_sensitivity.csv').query("method=='replay'").rename(columns=REN).set_index(REC+['event'])
    require(len(before)==len(p)==44 and np.allclose(p.post-p.pre,before.loc[p.index,'post_minus_pre']),'Pair drift')
    return dict(dates=len(expected),adjacent=len(adj),sst_runs=len(runs),task_ratings=len(src['mood']),
                eeg_files=src['eeg'].recording.nunique(),paired_dates=len(p)//2)


def scored(x,value):
    filled(x,['source'])
    require((x[value].eq('')==x.missing_reason.ne('')).all(),'Supply score or missing reason')
    x[value]=pd.to_numeric(x[value].replace('',np.nan),errors='raise')
    require(np.isfinite(x[value].dropna()).all(),'Invalid score')


def supplements(pack,x,panel):
    # Canonical coded study ID for baseline measures. Recorded keys for attempts and mood.
    m=pack['measures'].rename(columns={'participant':'study_id'}).copy()
    subset(m,panel,['study_id'])
    filled(m,['instrument','version','recall_window','scoring_rule','collection_date','item_or_total'])
    scored(m,'score')
    totals=m[m.instrument.isin(['GSAS','CUDIT-R'])&m.item_or_total.eq('baseline_total')].copy()
    unique(totals,['study_id','instrument'])
    require((totals.groupby('instrument')[['version','recall_window','scoring_rule']].nunique()<=1).all().all(),'Harmonize versions')
    first=panel.groupby('study_id').collection_date.agg(lambda z:min(z.dropna(),default='9999-12-31'))
    for r in totals.itertuples():
        require(date.fromisoformat(r.collection_date).isoformat()<=first[r.study_id],'Late baseline')
        require(pd.isna(r.score) or 0<=r.score<=({'GSAS':48,'CUDIT-R':32}[r.instrument]),'Check score range')
    wide=totals.pivot(index='study_id',columns='instrument',values='score').reindex(columns=['GSAS','CUDIT-R'])
    wide.columns=['gsas','cudit']
    q=pack['mood'].rename(columns=REN).copy()
    subset(q,x,REC)
    unique(q,REC+['timepoint','item'])
    filled(q,['scale_version'])
    require(q.timepoint.isin(POINTS).all() and q['item'].isin(['pa','na']).all(),'Use validated PA and NA totals')
    require(q.scale_version.nunique()<=1,'Harmonize mood versions')
    scored(q,'rating')
    require(q.rating.dropna().between(5,25).all(),'Check PANAS total')
    c=pack['run_clock'].rename(columns=REN).copy()
    ac=pack['acquisition'].rename(columns=REN).copy()
    for d in [c,ac]:
        subset(d,x,REC)
        filled(d,['source'])
        require(d.task.isin(TASKS).all() and d.run.isin(['1','2']).all(),'Unknown run')
    unique(c,SLOT)
    c['elapsed_min']=pd.to_numeric(c.elapsed_min,errors='raise')
    require(np.isfinite(c.elapsed_min).all() and c.elapsed_min.ge(0).all(),'Invalid clock')
    unique(ac,SLOT+['attempt'])
    filled(ac,['attempt'])
    require(ac.verified_delivery.isin(['yes','no','unknown','']).all(),'Unknown delivery state')
    yes=ac[ac.verified_delivery=='yes']
    filled(yes,['verified_by','execution_log','current_trace','actual_start','actual_end','loaded_xml_sha256','build_sha256'])
    for f in ['loaded_xml_sha256','build_sha256']:
        require(yes[f].str.fullmatch('[0-9a-f]{64}').all(),'Missing delivery source hash')
    require(yes.interruption.eq('no').all(),'Interrupted or uncertain run cannot enter complete delivery sensitivity')
    for v in yes.itertuples():
        require(pd.Timestamp(v.actual_end)>pd.Timestamp(v.actual_start),'Invalid delivery time')
    subset(yes,x,REC+['attempt'])
    selected=panel[panel.index_observed&panel.interrupted.eq('no')]
    verified=yes.merge(selected[REC+['attempt']],on=REC+['attempt'],validate='many_to_one')
    complete=verified.groupby(REC).size().eq(4).rename('verified').reset_index()
    return wide,q,c,complete


def assemble(pack,src,panel,x):
    wide,q,c,complete=supplements(pack,x,panel)
    p=panel.merge(wide,on='study_id',how='left',validate='many_to_one').merge(complete,on=REC,how='left',validate='many_to_one')
    p['verified']=p.verified.eq(True)
    idx=p[p.index_observed].copy()
    def on_index(d):
        return idx.merge(d,on=REC,validate='one_to_many')
    b=on_index(src['bandit'][REC+['eligible','reasons','sensitivity']])
    t=transitions(src['trials']).merge(b[b.eligible],on=REC,validate='many_to_one')
    # Full ordered runs including first choices and omissions for the gated learning analysis.
    learning=src['trials'].merge(b[b.eligible],on=REC,validate='many_to_one')
    s=score_sst(src['sst'].merge(idx[REC+['study_id']],on=REC,validate='many_to_one'))
    s=on_index(s.drop(columns='study_id'))
    s['p_respond']=1-s.p_success
    e=src['eeg']
    unique(e,REC+['event','phase'])
    grid=pd.MultiIndex.from_product([EVENTS,['pre','post']],names=['event','phase']).to_frame(index=False)
    phases=p.merge(grid,how='cross').merge(e[REC+['event','phase','replay','opposed']],on=REC+['event','phase'],
                                             how='left',validate='many_to_one')
    eeg=phases[phases.phase=='pre'].drop(columns='phase').rename(columns={'replay':'pre','opposed':'pre_flag'})
    eeg=eeg.merge(phases[phases.phase=='post'][CELL+['event','replay','opposed']].rename(columns={'replay':'post'}),
                  on=CELL+['event'],validate='one_to_one')
    eeg['opposed']=eeg.opposed.eq(True)|eeg.pre_flag.eq(True)
    eeg['change']=eeg.post-eeg.pre
    slots=pd.MultiIndex.from_product([TASKS,['1','2']],names=['task','run']).to_frame(index=False)
    task=src['mood'][SLOT+['pa','na','panas_ok','task_order','run_order','elapsed_min']].copy()
    task['run']=task.run.astype(str)
    task=task.rename(columns={'elapsed_min':'behavior_elapsed_min'})
    task=p.merge(slots,how='cross').merge(task,on=SLOT,how='left',validate='many_to_one')
    task=task.merge(c[SLOT+['elapsed_min']],on=SLOT,how='left',validate='many_to_one')
    task['bandit_first']=np.where(task.task.eq('bandit'),task.task_order.eq(1),task.task_order.eq(2)).astype(int)
    task.loc[~task.panas_ok.eq(True),['pa','na']]=np.nan
    visits=p.merge(pd.MultiIndex.from_product([POINTS,['pa','na']],names=['timepoint','item']).to_frame(index=False),
                   how='cross').merge(q,on=REC+['timepoint','item'],how='left',validate='many_to_one')
    visits=visits.merge(visits[visits.timepoint=='pre'][CELL+['item','rating']].rename(columns={'rating':'baseline'}),
                        on=CELL+['item'],how='left',validate='many_to_one')
    # Explicit denominators. No trial or setting can manufacture a randomized period.
    flow=p.copy()
    for label,frame in [('adjacent',t),('runs',s[s.run!='pooled']),('ssrt',(s[s.ssrt_eligible.eq(True)&s.run.ne('pooled')])),
                        ('task_ratings',task[task.panas_ok.eq(True)]),('mood_totals',visits[visits.rating.notna()]),
                        ('timed_task',task[task.elapsed_min.notna()&task.panas_ok.eq(True)])]:
        flow=flow.merge(frame.groupby(CELL).size().rename(label),on=CELL,how='left',validate='one_to_one')
        flow[label]=flow[label].fillna(0).astype(int)
    for event in EVENTS:
        flag=eeg[eeg.event==event].set_index(CELL).change.notna().rename(event)
        flow=flow.merge(flag,on=CELL,validate='one_to_one')
    # Preserve settings and independent delivery evidence apart from outcome tables.
    return dict(flow=flow,attempts=x,trial=t,learning_input=learning,bandit=b,sst=s,eeg=eeg,task_mood=task,post_mood=visits,
                device=src['settings'],delivery=pack['acquisition'],clinical=pack['measures'])
