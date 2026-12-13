"""Generalizable, local-only tests. No access to lab data or Git required."""
import subprocess
import pytest
from examples import fixture,PID,DAY
from run import *


def read(path):
    return json.loads((path/'snapshot.json').read_text(encoding='utf8'))


@pytest.mark.parametrize('task',['bandit','sst'])
def test_windows_cli_new_session(tmp_path,task):
    root=tmp_path/'Lab checkout'
    fixture(root,task,signal=True)
    env=dict(os.environ,PATH=str(Path(sys.executable).parent))
    args=[sys.executable,str(HERE/'run.py'),'--root',str(root),'--participant',PID,'--visit','1','--date',DAY,'--task',task]
    subprocess.run(args,cwd=root,env=env,check=True)
    out=root/'audit_private/session_qa'
    m=records(out)[0];folder=out/m['folder']
    if m['summary']['completeness']!='QA COMPLETE':
        for key in ('signal','events','coverage','mood','metadata'):
            print((folder/(key+'.csv')).read_text(encoding='utf8'))
    assert m['summary']['active_behavior']==PASS and m['summary']['completeness']=='QA COMPLETE'
    assert m['summary']['behavior_screen']==(PEND if task=='sst' else PASS)
    assert len(pd.read_csv(folder/'events.csv'))==8
    assert len(pd.read_csv(folder/'channels.csv'))==32
    assert pd.read_csv(folder/'metadata.csv').execution.eq(PEND).all()
    assert all('9876.54321' not in f.read_text(encoding='utf8') for f in folder.iterdir())
    assert pd.read_csv(out/'summary.csv').state.tolist()==['CURRENT']
    subprocess.run(args[:4]+['--refresh'],cwd=root,env=env,check=True)
    assert 'CURRENT' in (out/'index.html').read_text(encoding='utf8')


def test_additional_visit_changes_eligibility_and_staleness(tmp_path):
    root=tmp_path;out=root/'review'
    fixture(root,'sst')
    def check():return run(root,out,PID,1,DAY,'sst',True)
    a=check()
    assert read(a)['summary']['behavior_screen']==PEND
    assert pd.read_csv(a/'metrics.csv').eligible_ssrt_ms.isna().all()
    fixture(root,'sst',visit=2,day='2027-01-15')
    refresh(root,out)
    assert pd.read_csv(out/'summary.csv').state.iloc[0]=='STALE'
    b=check()
    assert a!=b and read(b)['summary']['behavior_screen']==PASS
    assert pd.read_csv(out/'summary.csv').state.tolist()==['CURRENT','SUPERSEDED']
    assert 'behavior_screen' in (b/'changes.csv').read_text()
    (b/'metrics.csv').write_text('changed')
    refresh(root,out)
    assert pd.read_csv(out/'summary.csv').state.iloc[0]=='INCOMPLETE'
    fixture(root,'bandit',visit=1,day='2027-01-17')
    c=check()
    assert read(c)['summary']['active_behavior']==CHECK
    assert pd.read_csv(c/'metrics.csv').eligible_ssrt_ms.isna().all()


def test_empty_duplicate_restart_identity_and_missing(tmp_path):
    root=tmp_path;out=root/'review'
    def check():return run(root,out,PID,1,DAY,'bandit',True)
    assert read(check())['summary']['active_behavior']==MISS
    one,two=fixture(root,'bandit')
    other=one.with_suffix('.tsv')
    d=pd.read_csv(one,dtype=str,keep_default_na=False)
    d.to_csv(other,sep='\t',index=False)
    p=check()
    assert pd.read_csv(p/'coverage.csv').copies.sum()==1 and len(pd.read_csv(p/'metrics.csv'))==2
    d.head(10).to_csv(other,index=False)
    p=check()
    assert 'too_few_bandit_trials' in (p/'inventory.csv').read_text()
    assert len(pd.read_csv(p/'metrics.csv'))==2 and read(p)['summary']['active_behavior']==CHECK
    d.loc[0,'rt']='391'
    d.to_csv(other,index=False)
    p=check()
    assert 'ambiguous_repeated_complete_run' in (p/'inventory.csv').read_text()
    assert len(pd.read_csv(p/'metrics.csv'))==1
    d['subject_id']='R19999'
    d.to_csv(other,index=False)
    p=check()
    assert 'identity_conflict' in (p/'inventory.csv').read_text()
    assert read(p)['summary']['active_behavior']==CHECK
    two.unlink()
    refresh(root,out)
    assert pd.read_csv(out/'summary.csv').iloc[0].state=='STALE'
    assert read(check())['summary']['active_behavior']==MISS


@pytest.mark.parametrize('task,case,needle',[('sst','race','race'),('sst','waiting','slowing'),
    ('sst','incomplete','incomplete_or_unexpected'),('sst','timing','technical'),('bandit','side_bias','one_side'),
    ('bandit','conflict','ambiguous_repeated')])
def test_examples(tmp_path,task,case,needle):
    fixture(tmp_path,task,case)
    folder=run(tmp_path,tmp_path/'review',PID,1,DAY,task,True)
    assert read(folder)['summary']['active_behavior']!=PASS
    assert needle in (folder/'report.html').read_text(encoding='utf8')


def test_exclusion_boundaries(tmp_path):
    one,_=fixture(tmp_path,'bandit')
    rec=load_recording(one,tmp_path)
    select_records([rec],CFG)
    d,_=score_bandit(rec)
    g=d.head(100).copy()
    g['choice_accuracy']=0.
    g['rt_ms']=200.
    g['valid_choice']=True
    g['choice']=[1]*95+[2]*5
    g['chosen_flower']=g.choice*10
    assert bandit_visit(g)['eligible']  # low learning, exactly 95%, 200 ms
    g.loc[95,'choice']=1
    assert 'one_side' in bandit_visit(g)['reasons']
    g['rt_ms']=199
    assert 'rt' in bandit_visit(g)['reasons']
    g['rt_ms']=200; g.loc[80:,'valid_choice']=False
    assert 'valid_under_80pct' not in bandit_visit(g)['reasons']
    g.loc[79,'valid_choice']=False
    assert 'valid_under_80pct' in bandit_visit(g)['reasons']
    g['prev_reward']=1
    assert 'no_transitions' in bandit_visit(g)['reasons']


def test_opposed_f3_screen():
    x=np.random.default_rng(17).normal(size=(3000,1))
    data=x+np.random.default_rng(11).normal(size=(3000,6))*.05
    assert f3_screen(data)['opposed']==PASS
    data[:,0]*=-7
    assert f3_screen(data)['opposed']==CHECK
    data[:,0]=0
    assert f3_screen(data)['opposed']==PEND

@pytest.mark.parametrize('task',['sst','bandit'])
def test_missing_sidecar_keeps_behavior_and_marks_stale(tmp_path,task):
    out=tmp_path/'review'
    fixture(tmp_path,task,signal=True)
    def check():return run(tmp_path,out,PID,1,DAY,task)
    first=check()
    p=next((tmp_path/'stimulation/stimulation-data').glob('*.info'))
    p.rename(p.with_suffix('.missing'))
    refresh(tmp_path,out)
    assert pd.read_csv(out/'summary.csv').state.iloc[0]=='STALE'
    second=check()
    s=read(second)['summary']
    assert s['active_behavior']==PASS and s['completeness']=='INCOMPLETE / REVIEW' and s['delivery']==PEND
    assert 'no unique sidecar' in (second/'signal.csv').read_text()
    assert (first/'metrics.csv').read_bytes()==(second/'metrics.csv').read_bytes()


def test_same_path_changed_and_legacy_identity(tmp_path):
    out=tmp_path/'review'
    a,b=fixture(tmp_path,'bandit')
    def check(pid=PID):return run(tmp_path,out,pid,1,DAY,'bandit',True)
    check()
    a.write_bytes(a.read_bytes()+b'\n')
    refresh(tmp_path,out)
    assert pd.read_csv(out/'summary.csv').state.iloc[0]=='STALE'
    current=check()
    assert read(current)['summary']['scored_runs']==2
    # Preserve unprefixed IDs. Even complete files cannot settle identity.
    for src in (a,b):
        src.with_name(src.name.replace(PID,'19999')).write_bytes(src.read_bytes().replace(PID.encode(),b'19999'))
    legacy=check('19999')
    assert 'Verify legacy' in (legacy/'issues.csv').read_text()
    assert read(legacy)['summary']['active_behavior']!=PASS
    manifest=read(current)
    manifest['files']={}
    (current/'snapshot.json').write_text(json.dumps(manifest))
    refresh(tmp_path,out)
    assert 'INCOMPLETE' in pd.read_csv(out/'summary.csv').state.tolist()
