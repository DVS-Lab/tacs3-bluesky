"""Private acceptance testing against actual blinded sessions, separate from routine tests."""
from base import *
import json, subprocess, numpy as np, pandas as pd


def main():
    verify()
    v=load('visits.csv')
    cases=[v.sort_values('collection_date').iloc[-1],v[v.date_conflict].iloc[-1]]
    extra=read('delivery_crosscheck.csv')
    cases.append(extra[extra.other_time_candidates.str.contains('SST',na=False)].iloc[0])
    cases.append(v[v.date_conflict].iloc[0])
    rows=[]
    for i,r in enumerate(cases):
        for task in ['bandit','sst']:
            out=PRIVATE/'qa_validation'
            q=[sys.executable,str(ROOT/'analysis/lab_qa/run.py'),'--participant',r.participant,
               '--visit',r.session,'--date',r.collection_date,'--task',task,'--output',str(out)]
            path=Path(subprocess.check_output(q,text=True).splitlines()[0]).parent
            saved=json.loads((path/'snapshot.json').read_text())
            for f,h in saved['products'].items():assert sha(path/f)==h
            screen=saved['summary']
            metrics=pd.read_csv(path/'metrics.csv')
            if i in [1,3]:
                assert 'Repeated visit' in (path/'issues.csv').read_text()
                assert screen['behavior_screen']!='PASS'
            if i==3:assert screen['active_behavior']=='MISSING'
            if i==0:
                assert screen['active_behavior']=='PASS' and len(metrics)==2
                selected=load('behavior/run_metrics.csv')
                frozen=selected[(selected.participant==r.participant)&(selected.session==r.session)&(selected.collection_date==r.collection_date)&
                                (selected.phase=='active')&(selected.task==task)].sort_values('run')
                if task=='bandit':
                    for col,field in [('accuracy','choice_accuracy'),('win_stay','p_stay_win'),('lose_shift','p_shift_loss')]:
                        np.testing.assert_allclose(metrics[col],frozen[field])
                else:
                    runs=load('sst_runs.csv')
                    frozen=runs[(runs.participant==r.participant)&(runs.session==r.session)&(runs.collection_date==r.collection_date)].sort_values('run')
                    np.testing.assert_allclose(metrics.eligible_ssrt_ms,frozen.ssrt_ms)
                    assert pd.read_csv(path/'events.csv').query("slot.str.startswith('run')",engine='python').missing.sum()==0
            if i==1:assert screen['active_behavior']=='REVIEW REQUIRED'
            if i==2:assert screen['completeness']=='INCOMPLETE / REVIEW'
            rows.append(dict(report=path.as_posix(),**screen))
    pd.DataFrame(rows).to_csv(PRIVATE/'qa_runs.csv',index=False)
    print('Real session checks',len(rows))


if __name__=='__main__':main()
