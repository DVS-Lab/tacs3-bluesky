"""Compare wall-clock limits, residuals and restarts without correcting a clock."""
from pathlib import Path
import json
import re
import numpy as np
import pandas as pd
from common import OUT,ROOT,load,VISIT
from spectra import base


def main():
    jobs=json.loads((OUT/'jobs.json').read_text())['jobs']
    rows=[]
    for j in jobs:
        if not j.get('metadata'): continue
        meta=(ROOT/j['metadata']).read_text(errors='replace')
        lo=re.search(r'firstEEGtimestamp\):\s*(\d+)',meta)
        n=re.search(r'Number of records of EEG:\s*(\d+)',meta)
        if not lo or not n or 'EEG sampling rate: 500 ' not in meta: continue
        start=int(lo[1])/1000
        end=start+(int(n[1])-1)/500
        paths=set(j.get('behavior_candidates',[]))
        if j.get('events'): paths.add(j['events'])
        for path in sorted(paths):
            f=pd.read_csv(ROOT/path,sep='\t' if path.endswith('.tsv') else ',',low_memory=False)
            for stem in ['feedback','choice','stim','stop','response']:
                k=stem+'_onset_unix_time'
                l=stem+'_onset_lsl_time'
                if k not in f: continue
                unix=pd.to_numeric(f[k],errors='coerce')/1000
                u=unix.dropna()
                if u.empty:continue
                z=dict(base(j),column=k,events=path,selected=path==j.get('events'),n_observed=len(u),
                    first_minus_start=u.min()-start,last_minus_end=u.max()-end,duration=end-start,
                    span=u.max()-u.min(),fraction_in_file=u.between(start,end).mean(),
                    monotonic=(np.diff(u)>0).all(),before=int((u<start).sum()),after=int((u>end).sum()),
                    median_interval=u.diff().median(),next_under_1s=int((u.diff()<1).sum()))
                if l in f:
                    offset=(unix-pd.to_numeric(f[l],errors='coerce')).dropna()
                    if len(offset)>2:
                        z.update(max_residual=(offset-offset.median()).abs().max(),
                                 largest_jump=offset.diff().abs().max(),end_to_start=offset.iloc[-1]-offset.iloc[0])
                rows.append(z)
    pd.DataFrame(rows).to_csv(OUT/'clock_review.csv',index=False)
    s=load('spectra.csv')
    keys=VISIT+['task','phase']
    d=s.merge(load('visits.csv')[VISIT+['date_conflict']],on=VISIT,how='left',validate='many_to_one',indicator=True)
    d['status']=np.select([d._merge.eq('left_only'),d.date_conflict.eq(True),d.duplicated(keys,False)],
                         ['no_exact_visit','visit_conflict','repeated_recording'],'one_recorded_match')
    d.drop(columns=['_merge']).to_csv(OUT/'recording_links.csv',index=False)
    print(d.status.value_counts())


if __name__=='__main__':
    main()
