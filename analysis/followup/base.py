"""Read-only access to the December snapshot. Separate private outputs."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'analysis/december_audit'))
from common import BASE,OUT,VISIT,load,sha,git,write_json
FROZEN='cab5f70bfb0feca283d8e77b0198052bd3bfdfc0'
PRIVATE=ROOT/'audit_private/followup'
PRIVATE.mkdir(exist_ok=True,parents=True)
RUN=VISIT+['task','run']


def read(path):
    import pandas as pd
    return pd.read_csv(PRIVATE/path,dtype={'participant':str,'session':str},low_memory=False)


def verify():
    import json
    if json.loads((OUT/'complete.json').read_text())['snapshot']!=BASE:
        raise ValueError('Rebuild the frozen December inputs first.')
    if sha(OUT/'master_manifest.csv')!=json.loads((OUT/'complete.json').read_text())['manifest_sha256']:
        raise ValueError('December manifest drift')
    if git('diff','--name-only',FROZEN,'--','analysis/december_audit','analysis/behavioral_analysis'):
        raise ValueError('Frozen analysis code has changed')
