"""Rebuild the November sample from tracked source bytes, without using a later data cutoff."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import pandas as pd

NOVEMBER = 'e5514a6778e53d0611f8514f3ee62cf2a3819fee'


def replay(out):
    old = out / 'november'
    old.mkdir(parents=True, exist_ok=True)
    selected = ('behavioral_analysis', 'data', 'pilot_data', 'stimulation/pre-stimulation-participant-responses',
                'stimulation/calculated-theta-beta', 'stimulation/protocols/generated', 'code')
    with subprocess.Popen(['git','archive',NOVEMBER,*selected],stdout=subprocess.PIPE) as process:
        with tarfile.open(fileobj=process.stdout,mode='r|') as archive:
            for member in archive:
                if member.isfile() and Path(member.name).suffix.lower() in {'.csv','.tsv','.json','.py','.txt','.neprot'}:
                    archive.extract(member, old, filter='data')
        if process.wait():
            raise RuntimeError('November archive unavailable')
    target = old/'results'
    subprocess.run([sys.executable,'-m','behavioral_analysis','--no-plots','--root',str(old),
                    '--output',str(target)],check=True,cwd=old,stdout=subprocess.DEVNULL)
    d = pd.read_csv(target/'session_metrics.csv',dtype={'participant':str,'session':str})
    d = d[(d.phase=='active') & (d.cohort=='experimental_candidate')]
    b = d[d.task=='bandit']
    s = d[d.task=='sst']
    metrics = dict(commit=NOVEMBER, runs=len(pd.read_csv(target/'run_metrics.csv').query(
        'phase=="active" & cohort=="experimental_candidate"')), visits=len(d[['participant','session','collection_date']].drop_duplicates()),
        bandit=len(b), sst=len(s), pooled_ssrt=int(s.ssrt_valid.sum()),
        transitions=int((b.n_win_transitions+b.n_loss_transitions).sum()),
        accuracy=b.choice_accuracy.mean(),win_stay=b.p_stay_win.mean(),lose_shift=b.p_shift_loss.mean(),
        inhibition=s.p_respond_stop.rsub(1).mean(),ssrt=s.loc[s.ssrt_valid==True,'ssrt_ms'].mean())
    (out/'november.json').write_text(json.dumps(metrics,indent=2))
    print(metrics)


if __name__=='__main__':
    replay(Path(sys.argv[1]).resolve())
