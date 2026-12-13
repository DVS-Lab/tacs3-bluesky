"""Integration fixtures are independent of the private audit and cohort."""
from study import *
from invented import fixture
from f3 import signature, simulate
from reliability import repeat
import pytest


@pytest.fixture(scope='module')
def example():
    return fixture()


@pytest.fixture
def data(example):
    p,s=example
    return {k:v.copy() for k,v in p.items()},{k:v.copy() for k,v in s.items()},p['visits'][REC].copy()


def check(p,e):
    return validate(p,e,'demo-v1','demo-key')


def test_earlier_sheet_blanks_and_partial(data):
    pack,src,e=data
    missing=empty()
    missing['visits']=e.reindex(columns=FIELDS['visits'],fill_value='')
    counts,_,_=check(missing,e)
    assert counts['pending_dates']==50 and counts['no_roster']
    pack['visits']=pack['visits'].iloc[:2]
    pack['decisions']=pack['decisions'].iloc[:2]
    counts,panel,_=check(pack,e)
    assert counts['pending_dates']==48
    assert len(panel)==48 and panel.index_observed.sum()==2
    with pytest.raises(ValueError):confirm(PRIVATE,{},panel,counts,'authorized')


def test_documented_alternate_and_interruption(data):
    pack,src,e=data
    pack['visits'].loc[[0,48],'disposition']=['interrupted','index']
    pack['decisions'].loc[0,'interrupted']='yes'
    counts,panel,x=check(pack,e)
    assert not any(counts.values())
    assert panel.iloc[0].collection_date=='2030-02-02'
    assert x.iloc[0].recorded_id!=x.iloc[0].study_id
    pack['acquisition']=pack['acquisition'].iloc[4:]
    z=assemble(pack,src,panel,x)
    assert z['flow'].iloc[0].adjacent==0 and z['flow'].iloc[0].ssrt==0
    assert not z['flow'].iloc[3].verified and z['flow'].iloc[3].ssrt==2


@pytest.mark.parametrize('name,i,col,val',[
    ('allocation',0,'key_version','different'),('allocation',0,'intended_arm','sham'),
    ('allocation',0,'randomization_date','2031-01-01'),('schedule',1,'intended_arm','theta'),
    ('visits',48,'disposition','index'),('visits',0,'sequence_letter','B'),
    ('visits',0,'assigned_condition','sham'),('visits',0,'collection_date','2001-01-01'),
    ('decisions',1,'cohort_version','demo-v2'),('decisions',2,'reason',''),
    ('aliases',0,'evidence',''),('aliases',0,'participant','demo_04')])
def test_conflict(data,name,i,col,val):
    pack,_,e=data
    pack[name].loc[i,col]=val
    with pytest.raises(ValueError):check(pack,e)


def test_schedule_free_direct_and_absent(data):
    pack,_,e=data
    pack['visits'].sequence_letter=''
    pack['allocation'].sequence=''
    pack['schedule']=pack['schedule'].iloc[:0]
    assert not any(check(pack,e)[0].values())
    pack['allocation'].loc[0,'intended_arm']=''
    assert check(pack,e)[0]['missing_arms']==1
    pack['allocation']=pack['allocation'].iloc[1:]
    c,_,_=check(pack,e)
    assert c['missing_periods']==1 and c['unmatched_attempts']==3  # index, repeat and fragment


def test_approved_exclusion_and_stale_approval(data,tmp_path):
    pack,_,e=data
    pack['visits'].loc[0,['study_id','allocation_visit','sequence_letter','disposition']]=['','','','out_of_scope']
    for k,v in pack.items(): v.to_csv(tmp_path/(k+'.csv'),index=False)
    _,counts,panel,x=preview(tmp_path,e,'demo-v1','demo-key')
    assert not any(counts.values()) and panel.index_observed.sum()==47
    evidence=stamp(tmp_path)
    release=dict(analyst='example',approved_by='sim',authorization_ref='demo',cohort_change_log='demo',
                 roster_source='demo',state='approved',mode='synthetic',digest=fingerprint(evidence),index_dates=47,roster_size=16)
    (tmp_path/'approval.json').write_text(json.dumps(release))
    confirm(tmp_path,evidence,panel,counts,'synthetic')
    with pytest.raises(ValueError):confirm(tmp_path,evidence,panel,counts,'authorized')
    (tmp_path/'visits.csv').write_text('changed')
    with pytest.raises(ValueError):confirm(tmp_path,stamp(tmp_path),panel,counts,'synthetic')


def test_gates_and_delivery_isolation(data):
    pack,src,e=data
    _,panel,x=check(pack,e)
    src['settings']['programmed_xml']='sham'
    src['settings']['recorded_nic']='theta'
    d=src['sst']
    src['sst']=d[(d.recorded_id!='demo_01')|d.recorded_visit.eq('1')]
    z=assemble(pack,src,panel,x)
    assert z['flow'].intended_arm.equals(panel.intended_arm)
    assert z['flow'].query("study_id=='demo_01'").ssrt.sum()==0
    assert z['sst'].query("study_id=='demo_01'").ssrt_ms.isna().all()
    assert z['sst'].query("study_id=='demo_00'").person_stops.eq(144).all()
    assert z['post_mood'].rating.isna().sum()==6
    assert z['task_mood'].pa.isna().sum()==14
    pack['acquisition'].loc[0,'current_trace']=''
    with pytest.raises(ValueError): supplements(pack,x,panel)
    src['trials'].loc[0,'valid_wsls']=True
    with pytest.raises(ValueError): transitions(src['trials'])


def test_morphology_and_icc():
    sim=simulate().set_index('scenario')
    assert not sim.loc[['one large','inverted shared','shared'],'opposed'].any()
    assert sim.loc[['signed copies','unequal opposite','all-8 CAR'],'opposed'].all()
    assert sim.loc['all-8 CAR','sum8']<1e-8
    assert repeat([np.array([k,k]) for k in range(5)])[0]==1


def test_all_contrasts_and_accounting(data,tmp_path):
    pack,src,e=data
    counts,panel,x=check(pack,e)
    assert not any(counts.values())
    for k,v in pack.items(): v.to_csv(tmp_path/(k+'.csv'),index=False)
    pack,counts,panel,x=preview(tmp_path,e,'demo-v1','demo-key')
    assert not any(counts.values())
    z=assemble(pack,src,panel,x)
    from secondary import prepare
    prepare(z['learning_input'],tmp_path,'synthetic')
    assert len(pd.read_csv(tmp_path/'synthetic_learning.csv'))==12
    assert z['flow'][EVENTS].sum().eq(22).all()
    assert z['eeg'].dropna(subset=['change']).study_id.nunique()==14
    assert z['eeg'].pre.count()==50 and z['eeg'].post.count()==62
    # Main study fixture remains sparse. Add invented sufficient-support test rows via a second R invocation.
    compare(z,tmp_path,'SYNTHETIC')
    read=lambda k:pd.read_csv(tmp_path/(k+'.csv'))
    coverage=read('coverage')
    assert (coverage[['first_only','both','second_only','neither']].sum(1)==16).all()
    assert len(coverage)==76
    assert coverage.query("subset=='assigned' and outcome=='win_stay' and contrast=='theta-sham'").both.item()==15
    mod=read('models')
    assert not mod.status.str.startswith('unavailable').any(),mod.status.value_counts()
    main=mod.query("subset=='assigned' and model=='main' and term=='active'")
    for name,expected in [('win_stay',-1),('lose_shift',1),('ssrt_ms',-1)]:
        effect=main[main.outcome==name]
        assert len(effect)==2 and (effect.estimate*expected>0).all()
        assert effect.formula.str.contains('allocation_visit').all()
    assert len(main[main.outcome.str.startswith(('follow','during'))])==8
    assert {'gsas_main','gsas_joint','gsas_interaction','cudit_interaction'}<=set(mod.model)
    assert mod.loc[mod.model.str.endswith('interaction'),'term'].eq('active:z').sum()==12
    assert len(list(tmp_path.glob('*.png')))==6
    g=read('model_input').query("kind=='gsas' and subset=='assigned' and run=='1'").copy()
    assert len(g)>10
    g['kind']='eeg'
    g['outcome']='test'
    g['contrast']='theta-sham'
    g=g[g.intended_arm!='beta']
    g=g[g.groupby('study_id').study_id.transform('size')==2]
    g['active']=g.intended_arm.eq('theta').astype(int)
    g['pre']=np.random.default_rng(SEED).normal(size=len(g))
    g['post']=g.pre*.4+g.active*2+g.allocation_visit*.3+np.random.default_rng(0).normal(size=len(g))*.01
    g.to_csv(tmp_path/'model_input.csv',index=False)
    import subprocess
    subprocess.run(['Rscript','--vanilla',str(HERE/'fit.R'),str(tmp_path)],check=True)
    assert abs(read('models').estimate.item()-2)<.03

def test_empty_optional_tables_and_no_complete_delivery(data):
    pack,src,e=data
    for k in ('acquisition','run_clock','mood','measures'):pack[k]=empty()[k]
    _,panel,x=check(pack,e)
    z=assemble(pack,src,panel,x)
    assert not z['flow'].verified.any() and z['flow'][['gsas','cudit']].isna().all().all()
    assert z['task_mood'].elapsed_min.isna().all() and z['post_mood'].rating.isna().all()
    assert z['flow'].adjacent.sum()>0 and z['flow'].task_ratings.sum()>0


def test_approved_roster_retains_never_observed_periods(data):
    pack,src,e=data
    a=pack['allocation'].iloc[:3].copy()
    a.participant='demo_unobserved'
    a.allocation_id='other'
    pack['allocation']=pd.concat([pack['allocation'],a],ignore_index=True)
    counts,panel,x=check(pack,e)
    assert not any(counts.values())
    z=assemble(pack,src,panel,x)
    missed=z['flow'].query("study_id=='demo_unobserved'")
    assert len(missed)==3 and not missed.index_observed.any()
    assert missed[['adjacent','ssrt','task_ratings','mood_totals']+EVENTS].sum().sum()==0
