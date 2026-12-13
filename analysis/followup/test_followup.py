"""Specific to the read-only Dec 11 audit. Do not import these from routine QA."""
from base import *
import numpy as np
import pandas as pd
import pytest, json, re
from review import grade

RESULTS=HERE/'results'


def test_reference_and_coverage():
    verify()
    original=(ROOT/'analysis/december_audit/results/ledger.csv').read_bytes()
    assert (RESULTS/'ledger.csv').read_bytes().startswith(original)
    d=read('tracker.csv')
    assert d.case_id.is_unique
    assert d[['evidence','trigger','possible','finding','outstanding','owner','status']].notna().all().all()
    assert len(read('retrieval_queue.csv'))==50
    for cat,n in {'NIC vs XML':29,'Extra numbered recording':7,'Repeated nominal visit':1,'Short interval':2,
                  'Alias candidate':3,'Opposed F3 signal':6,'Execution records':50,'Mood gap':8}.items():
        assert d.category.eq(cat).sum()==n
    assert not git('ls-files','audit_private')


def test_separate_evidence():
    d=read('delivery_crosscheck.csv')
    assert len(d)==194 and d.nic_sham.count()==121 and d.nic_step_type.count()==0
    assert d.extended.str.contains('rampSham').sum()==4 and d.earlier_extended.count()==5
    assert (d.earlier_extended.notna()==d.earlier_matching_blobs.notna()).all()
    assert d.verified_delivery.eq('unverified').all() and d.samples.dropna().eq(0).all()
    r=d[d.duplicated(RUN,False)]
    assert len(r)==14 and r.groupby(RUN).overlap_seconds.apply(lambda a:(a>0).sum()==1).sum()==6
    assert d.other_time_candidates.notna().sum()==3
    assert read('devices.csv').device_token.nunique()==1


def test_real_qa():
    q=read('qa_runs.csv')
    assert len(q)==8 and set(q.active_behavior)=={'PASS','MISSING','REVIEW REQUIRED'}
    for path in q.report:
        m=json.loads((Path(path)/'snapshot.json').read_text())
        assert all(sha(Path(path)/f)==h for f,h in m['products'].items())
        assert m['summary']['delivery']=='NOT YET EVALUABLE'


def test_refits():
    a=read('reloo.csv')
    assert a.groupby('model').size().eq(88).all()
    assert a.groupby('model').direct.count().eq(28).all()
    assert a.loc[a.k>.7,'direct'].notna().all()
    val=read('validation.csv').query("validation=='second_run'")
    assert val.groupby(['rep','model']).size().eq(42).all() and val.rep.nunique()==6
    assert read('strategy_recovery.csv').groupby('model').sim.nunique().eq(100).all()
    assert len(read('slowing.csv'))==88 and len(read('brief_changes.csv'))==40


def test_blinding_agreement_and_detector(tmp_path):
    packet=PRIVATE/'review_packet'
    k=read('review_key.csv')
    assert k.code.is_unique and len(k)==28 and k['clip'].nunique()==24
    s=(packet/'index.html').read_text(encoding='utf8')
    assert all(p not in s for p in k.recording)
    assert all((packet/(v+'.png')).is_file() for v in k.code)
    a=k[['code']].assign(label=k.stratum)
    with pytest.raises(ValueError):grade(k,a,a.iloc[1:],tmp_path)
    scores=grade(k,a,a.sample(frac=1,random_state=1),tmp_path)
    assert scores['raters']['kappa']==pytest.approx(1.) and scores['raters']['n']==24
    assert scores['A_repeat']['n']==4 and scores['v14_ocular']['n']==23
    assert 0<=scores['v14_spread']['sensitivity']<=1


def test_paired_contrast_independent_of_combined():
    d=read('band_sensitivity.csv')
    assert len(d)==112 and np.allclose(d.band_db,d.replay,atol=1e-6)
    a=read('paired_sensitivity.csv').query("method=='replay'")
    frozen=pd.read_csv(ROOT/'analysis/december_audit/results/ledger.csv').set_index('result')
    for ev,g in a.groupby('event'):
        assert len(g)==22 and g.participant.nunique()==14
        diff=g.groupby('participant').post_minus_pre.mean().mean()
        assert diff==pytest.approx(frozen.loc['power_post_pre_bandit_'+ev,'estimate'])
        assert np.allclose(g['post']-g['pre'],g.post_minus_pre)
    assert read('spatial_modes.csv').opposed.sum()==6


def test_public_products():
    d=pd.read_csv(RESULTS/'followup.csv')
    assert d.result.is_unique and d.estimate.notna().all()
    for r in d.itertuples():
        src=PRIVATE/r.input
        if not src.exists():src=OUT/r.input
        assert sha(src)==r.input_digest
    for p in RESULTS.iterdir():
        if p.suffix in ('.md','.html','.csv'):
            txt=p.read_text(encoding='utf8')
            assert not re.search(r'/(?:Users|private)/|sub-[GR]?\d{5}|[GR]1\d{4}(?!\d)|\.easy\b',txt)
        if p.suffix=='.html':
            for link in re.findall(r'(?:href|src)="([^"]+)"',txt):
                if not link.startswith('https://'):assert (p.parent/link).exists()
