"""Replay the eight previously current QA cases into a distinct local index."""
from context import *
import subprocess

def main():
    verify()
    before=FOLLOW/'qa_validation'
    history = pd.read_csv(before/'summary.csv',dtype={'participant':str,'visit':str}).query("state=='CURRENT'")
    out = PRIVATE/'qa_validation'
    assert len(history)==8
    for item in history.itertuples():
        folder=(before/item.report).parent
        meta=json.loads((folder/'snapshot.json').read_text())
        assert all(sha(folder/file)==value for file,value in meta['products'].items())
        cmd=[sys.executable,str(HERE.parent/'lab_qa/run.py'),'--output',str(out),
             '--participant',item.participant,'--visit',item.visit,'--date',item.date,'--task',item.task]
        new=Path(subprocess.check_output(cmd,text=True).splitlines()[0]).parent
        updated=json.loads((new/'snapshot.json').read_text())
        assert updated['files']==meta['files']
        assert all(sha(new/file)==value for file,value in updated['products'].items())
        assert updated['summary']==meta['summary']
        assert (new/'metrics.csv').read_bytes()==(folder/'metrics.csv').read_bytes()
    df=pd.read_csv(out/'summary.csv').query("state=='CURRENT'")
    assert len(df)==8 and df.delivery.eq('NOT YET EVALUABLE').all()
    assert df.completeness.eq('INCOMPLETE / REVIEW').all()
    save(df.groupby(['task','active_behavior','behavior_screen','completeness','delivery']).size().rename('reports').reset_index(),'qa_counts.csv',True)

if __name__=='__main__': main()
