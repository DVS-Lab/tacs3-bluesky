"""Executable checks on simulated signals and the pinned, blinded data products."""
import json
import re
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from common import OUT, HERE, BASE, VISIT, load, sha, git
from inventory import parse
from behavioral_analysis.sst import integration_ssrt


def test_exact_namespaces_and_leading_zeros():
    a=[parse(f'20261201150000_{i}-02_Bandit_pre-stim.easy') for i in ['G01234','R01234','01234']]
    assert len({x['participant'] for x in a})==3
    assert all(x['session']=='2' and x['phase']=='pre' for x in a)
    assert parse('G01234_visit1_SST_run2.neprot')['run']=='2'


def test_integrate_rank_and_missing_go():
    assert integration_ssrt([.2,.4,.5],.75,[.2,.3],1)==pytest.approx(.25)
    assert np.isnan(integration_ssrt([.2,.3],1,[.2],0))


def test_learning_reset_and_repetition():
    from learning import trajectory
    x=np.array([0,0])
    y=np.ones(2,int)
    p=np.array([0.,0.,0.])
    ll=trajectory(p,False,True,x,y,x,np.empty((0,2)),False)
    assert ll==pytest.approx(-np.log(2)-np.logaddexp(0,-.25))
    p[-1]=1
    assert trajectory(p,False,True,x,y,x,np.empty((0,2)),False)>ll
    x[0]=-1
    assert trajectory(p,False,True,x,y,x,np.empty((0,2)),False)==pytest.approx(-np.log(2))


def test_clock_failures_are_explicit():
    from spectra import io,cfg
    with pytest.raises(io.InputError,match='overlap'):
        io.alignment_qc([dict(event_sec=10,eligible=True)],pd.DataFrame(),np.arange(4),cfg)
    with pytest.raises(io.InputError,match='reversed'):
        io.clock_qc(np.array([1.,1.,1.002]),500,cfg)
    with pytest.raises(io.InputError,match='unit'):
        io.seconds([1700000000000],'s','unix')


def test_historical_wavelets_unchanged():
    from spectra import avi,jamie
    raw=np.random.default_rng(7).normal(size=(4,1750,8))
    a=avi.morlet_tfr(raw,500,[5,15],ch_idx=[0,2,4])
    b=jamie.morlet_tfr(raw,500,[5,15],ch_idx=[0,2,4])
    np.testing.assert_allclose(a,b,atol=1e-10)
    np.testing.assert_allclose(avi.preprocess(raw[0],500,jamie.REF_IDX),jamie.preprocess(raw[0],500,jamie.REF_IDX))


def test_impedance_semantics():
    from delivery import impedance
    assert impedance.classify(150000)=='exact_150000'
    assert impedance.classify(150001)=='above_threshold_other'
    assert impedance.classify(0)=='zero_uninterpreted'
    meta,rows,errors=impedance.parse_export(Path('/fake/20261201000000_X_ImpVal.txt'),Path('/fake'),data=b'0 150000')
    assert len(rows)==8 and len(errors)==1 and not any(r['structurally_valid'] for r in rows)


def test_current_and_historical_snapshots():
    d=load('master_manifest.csv')
    assert d.source_file.is_unique and d.sha256.str.fullmatch('[0-9a-f]{64}').all()
    assert len(d)==3143
    assert d[d.kind=='eeg'].sha256.nunique()==544
    assert set(d.delivery_verified)=={'unverified'} and set(d.intended_assignment)=={'unavailable'}
    for row in d[d.kind.isin(['behavior','eeg','device_record','protocol','standalone_impedance','continuous_impedance'])].itertuples():
        assert sha(HERE.parents[1]/row.source_file)==row.sha256
    assert json.loads((OUT/'november.json').read_text())['transitions']==10137
    assert git('rev-parse',BASE+':analysis/behavioral_analysis')==git('rev-parse','e5514a6:behavioral_analysis')


def test_ssrt_gate_after_date_hold():
    d=load('sst_runs.csv')
    valid=d[~d.date_conflict]
    stops=valid.groupby('participant').n_stops.sum()
    np.testing.assert_array_equal(valid.usable_stops,valid.participant.map(stops))
    mask=d.ssrt_eligible & ~d.date_conflict & d.usable_stops.ge(50)
    assert mask.equals(d.analysis_eligible)
    assert (len(d),d.ssrt_eligible.sum(),mask.sum(),d[mask].participant.nunique())==(93,92,88,19)
    assert (d.n_displayed+d.early==d.n_stops).all()
    assert not d[['n_ssd_state_mismatch','n_ssd_timing_mismatch']].any().any()
    assert d[mask][VISIT].drop_duplicates().shape[0]==45


def test_mixed_models_heldout_and_registered_pairs():
    x=load('mixed_models.csv')
    assert set(x.source)=={'simulation','blinded'}
    assert not x[x.source=='blinded'].term.str.contains('treatment|arm|cudit|gsas').any()
    assert (x[x.model=='blinded_latency'].n==88).all()
    assert x[x.source=='simulation'].model.nunique()==27
    assert x[x.model=='bandit_h1_tswin'].participants.iloc[0]>x[x.model=='bandit_h1_tbwin'].participants.iloc[0]
    assert x.query('model=="sst_h1_bs" and term=="treatment"').estimate.iloc[0]<0
    assert x.query('model=="bandit_h1_tsloss" and term=="treatment"').estimate.iloc[0]>0
    assert x.query('model=="bandit_h1_tswin" and term=="treatment"').estimate.iloc[0]<0
    d=load('learning_trials.csv')
    assert d.valid_wsls.sum()==20005
    assert not d.groupby('source_file').head(1).valid_wsls.any()
    assert load('mood.csv').panas_ok.sum()==180
    for model in ['single','dual','single_k','dual_k']:
        h=load('held_'+model+'.csv')
        assert len(h)==42 and d[d.source_file.isin(h.source_file)].run.eq(2).all()
    assert len(json.loads((OUT/'model_recovery.json').read_text()))==16


def test_identical_carrier_inputs_and_real_failures():
    c=load('carriers.csv')
    keys=['recording','event']
    assert len(c)==1208 and not c.duplicated(keys+['method']).any()
    assert c.groupby(keys).hash_eeg.nunique(dropna=False).eq(1).all()
    assert c.groupby(keys).events.nunique(dropna=False).eq(1).all()
    assert c.individualized_frequency_hz.isna().all()
    assert c[c.method=='v14'].stage.eq('unstable_or_absent').sum()==153
    j=json.loads((OUT/'jobs.json').read_text())['jobs']
    recovered=[job for job in j if job.get('match_evidence')=='unique_nonoverlapping_absolute_clock']
    assert len(recovered)==8
    for r in recovered:
        assert set(r['restart_overlap'])==set(r['behavior_candidates'])
        assert sum(v>0 for v in r['restart_overlap'].values())==1 and r['restart_overlap'][r['events']]>=.8
    assert json.loads((OUT/'carrier_heldout.json').read_text())['decision']['passed']


def test_injection_and_retention():
    c=load('spectral_challenge.csv')
    assert c.query('mode=="oscillation"').theta_hz.between(5,7).all()
    assert c.query('mode=="pink_noise"').beta_hz.notna().sum()==24
    e=load('erp_pairs.csv')
    assert e[['n_a','n_b']].min().min()>=10
    assert not e.duplicated(VISIT+['method','phase']).any()
    d=load('injections.csv')
    syn=d.query("recording=='synthetic_background' and method=='seg' and mode=='frontal_erp'")
    assert syn.after.all() and syn.error.abs().max()<.01
    assert d.query("recording!='synthetic_background' and before and method=='local' and mode=='fp1_spread'").after.sum()==47
    assert len(e.query("method=='local_1hz'"))==63 and len(e.query("method=='cheek_first'"))==2
    assert np.isfinite(np.load(OUT/'waves.npz')['wave']).all()


def test_delivery_and_imputed_evidence():
    v=load('visit_delivery.csv')
    assert len(v)==50 and v.delivered_current.eq('unverified').all()
    p=load('protocol_history.csv')
    assert p.current.sum()==286 and len(p)==368
    x=load('run_delivery.csv')
    assert x.earlier_matching_blobs.notna().sum()==5
    i=load('impedance.csv').query('current')
    assert len(i)==473*8
    assert i[i.export_type=='standalone'].info_file.isna().all()
    assert i[i.observations==0].ever.eq(False).all()
    assert i.query("channel==1 and export_type=='standalone' and period=='2026-12'").ever.sum()==0


def test_ledger_and_publication():
    p=HERE/'results'
    x=pd.read_csv(p/'ledger.csv')
    assert x.result.is_unique and x.input_digest.notna().all() and np.isfinite(x.estimate).all()
    assert x.n_labels.dropna().min()>=4
    assert x.set_index('result').loc['sst_ssrt_ms','estimate']==pytest.approx(231.96529)
    assert x.set_index('result').loc['bandit_accuracy','estimate']==pytest.approx(.702,abs=.001)
    for file in p.iterdir():
        if file.suffix=='.png': continue
        text=file.read_text()
        assert not re.search(r'\b[GR]\d{4,}\b|/Users/|\.easy\b|sub-\d{4,}|@stats|@registration|\.neprot\b',text)
    assert (p/'index.html').read_text().count('<img ')==5
    assert len(pd.read_csv(p/'preregistration.csv'))==16
