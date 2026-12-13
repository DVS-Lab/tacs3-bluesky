"""Frozen scientific inputs and local-only derivatives. No acquisition modules imported."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'audit_private/december'
BASE = '8d9cfdd506407c5fd3085e756017483bf034e361'
V12 = '7c772d0fd7139be0bdbf46f9885946d6775d7f3a'
V14 = '47c90826180c9d78d49d672b208d049f66a45db8'
IMP = '9a6214bb60bf3e97c8b1d76e38bfbe87e82163e8'
BANDIT = '0d254c5a56ac93f0fb02b541da5873bec7d2a3fc'
OSF = {'dg6yt':'84e1218ee213e47dd90cc0b8adc3bc021350191df6d2752e2b818da722917c19',
       'wcbu3':'efcb5ffe66388a87649fe7a18396ffa6d8060c6fbabf6818ae4229ba764eda53'}
VISIT = ['participant','session','collection_date']
sys.path.insert(0,str(ROOT/'analysis'))


def git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args])


def sha(path):
    with open(path,'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(path, content):
    path.write_text(json.dumps(content, indent=2, allow_nan=False, default=str)+'\n')


def load(name):
    import pandas as pd
    return pd.read_csv(OUT/name, dtype={'participant':str,'subject':str,'session':str,'raw_participant':str},
                       low_memory=False)


def materialize():
    """Read only reviewed analysis modules from previous commits, with content checks."""
    files = ['code/rhythm_validation_'+key for key in ('io.py','core.py','carrier.py','config.json')]
    sources = {'v12':(V12, files), 'v14':(V14,files+['code/build_rhythm_manifest.py','validation/pilot_manifest.json']),
               'imp':(IMP,['impedance_analysis/core.py'])}
    hashes = {}
    for folder,(commit,names) in sources.items():
        dest = OUT/folder
        dest.mkdir(parents=True,exist_ok=True)
        for name in names:
            path = dest/Path(name).name
            data = git('show',commit+':'+name)
            path.write_bytes(data)
            hashes[commit+':'+name] = sha(path)
    write_json(OUT/'method_sources.json',hashes)


def inventory_jobs():
    sys.path.insert(0,str(OUT/'v14'))
    from build_rhythm_manifest import build
    tree = git('ls-tree','-r','-z',BASE).decode().split('\0')[:-1]
    blobs = {e.split('\t',1)[1]:e.split('\t',1)[0].split()[2] for e in tree}
    scoped = [p for p in blobs if (p.startswith('stimulation/stimulation-data/') and
              Path(p).suffix.lower() in {'.easy','.info'}) or
              (p.startswith('stimulation/pre-stimulation-participant-responses/') and
               Path(p).suffix.lower() in {'.csv','.tsv'})]
    seed = json.loads((OUT/'v14/pilot_manifest.json').read_text())
    names = {Path(j[k]).name for j in seed['jobs'] for k in ('eeg','events','metadata') if j.get(k)}
    archive = sorted(p for p in blobs.keys()-set(scoped) if Path(p).name in names)
    manifest, inventory = build(ROOT, scoped, seed, archive, blobs)
    # Resolve restarts only when every candidate has a clock, one has at
    # least 80% overlap and every other one has exactly zero overlapping events.
    import numpy as np
    import pandas as pd
    import re
    from rhythm_validation_io import validate_identity, InputError
    for job in manifest['jobs']:
        if job.get('missing_reason')!='ambiguous_behavior' or not job.get('metadata'):
            continue
        text=(ROOT/job['metadata']).read_text(errors='replace')
        start=re.search(r'firstEEGtimestamp\):\s*(\d+)',text)
        count=re.search(r'Number of records of EEG:\s*(\d+)',text)
        if not start or not count or 'EEG sampling rate: 500 ' not in text:
            continue
        lo=int(start[1])
        hi=lo+2*(int(count[1])-1)
        col='feedback_onset_unix_time' if job['task']=='bandit' else 'stim_onset_unix_time'
        scores={}
        for candidate in job['behavior_candidates']:
            table=pd.read_csv(ROOT/candidate,sep='\t' if candidate.endswith('.tsv') else ',',
                              dtype={'subject_id':str,'session_id':str})
            times=pd.to_numeric(table.get(col,pd.Series(dtype=float)),errors='coerce').dropna()
            if len(times) and (np.diff(times)>0).all():
                scores[candidate]=float(times.between(lo,hi).mean())
        job['restart_overlap']=scores
        if len(scores)!=len(job['behavior_candidates']) or sum(x>0 for x in scores.values())!=1 or max(scores.values())<.8:
            continue
        winner=max(scores,key=scores.get)
        try:
            validate_identity(dict(job,events=winner),pd.read_csv(ROOT/winner,sep='\t' if winner.endswith('.tsv') else ',',
                             dtype={'subject_id':str,'session_id':str}))
        except InputError:
            continue
        job['events']=winner
        job['sha256']['events']=sha(ROOT/winner)
        job['match_evidence']='unique_nonoverlapping_absolute_clock'
        del job['missing_reason']
    write_json(OUT/'jobs.json',manifest)
    write_json(OUT/'job_evidence.json',inventory)


if __name__=='__main__':
    materialize()
    inventory_jobs()
