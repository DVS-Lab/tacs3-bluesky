"""Restricted contemporaneous evidence and empty input contracts. Never ingest a key here."""
from base import *
import re, json, hashlib
import pandas as pd
import numpy as np


def main():
    verify()
    imp=load('impedance.csv').query("current and observations>0 and timestamp>='2026-10-01'").copy()
    last=imp.query("channel==1 and ever and export_type=='standalone'").timestamp.max()
    imp['era']=np.where(imp.timestamp<=last,'to last flag','after last flag')
    imp['day']=imp.timestamp.str[:10]
    s=imp.query("channel==1 and export_type=='standalone'").copy()
    s['ohms']=[float((ROOT/f).read_text().split()[0]) for f in s.source_file]
    s.to_csv(PRIVATE/'channel1.csv',index=False)
    print(last,s.groupby('era').agg(n=('ever','size'),flags=('ever','sum'),days=('day','nunique'),ids=('participant','nunique')))
    print('unflagged median',s.query('not ever and ohms>0').groupby('era').ohms.median())
    print('shared labels',len(set(s.query('ever').participant)&set(s.query('timestamp>@last').participant)))
    print(s.groupby(['day','participant']).ever.sum().nlargest(3).to_list())
    summary=imp.groupby(['era','export_type','channel']).agg(files=('ever','size'),any_flag=('ever','sum'),observations=('observations','sum'),zeros=('zeros','sum'))
    summary.to_csv(PRIVATE/'impedance_periods.csv')
    print(summary.query("channel in [1,5,8]"))
    devices=[]
    for m in json.loads((OUT/'device_metadata.json').read_text()):
        if m['timestamp']<'2026-10-01':continue
        txt=(ROOT/m['source_file']).read_text(errors='replace')
        identifier=re.search(r'Device ID: *([^\r\n]+)',txt)
        tag=hashlib.sha256(identifier[1].strip().encode()).hexdigest() if identifier and identifier[1].strip() else None
        devices.append(dict(source_file=m['source_file'],era='to last flag' if m['timestamp']<=last else 'after last flag',
                            device_token=tag,nic=m['nic_version'],firmware=m['firmware'],
                            montage='|'.join(x['location'] for x in m['channels'].values())))
    devices=pd.DataFrame(devices)
    devices.to_csv(PRIVATE/'devices.csv',index=False)
    print(devices.groupby('era').nunique())
    print(devices.device_token.nunique(),devices.groupby(['era','montage']).size().nlargest(6))
    # Candidate associations include competing attempts, with no outcome-based tie breaking.
    b=load('behavior/manifest.csv').query("cohort=='experimental_candidate' and phase=='active'").copy()
    b=b[~b.exclusion_reason.fillna('').str.startswith('duplicate_export_of:')]
    r=read('delivery_crosscheck.csv')
    pairs=[]
    for t in r.to_dict('records'):
        for _,a in b[b.collection_date==t['collection_date']].iterrows():
            if pd.isna(a.start_unix_s) or pd.isna(a.end_unix_s):continue
            overlap=min(t['clock_end'],a.end_unix_s)-max(t['clock_start'],a.start_unix_s)
            if overlap<=0:continue
            pairs.append(dict(record=t['source_file'],attempt=a.source_file,nic_sha=t['sha256'],behavior_sha=a.sha256,
                              matched_labels=all(t[k]==a[k] for k in RUN),selected=a.selected,reason=a.exclusion_reason,
                              overlap_seconds=overlap,covered=overlap/(a.end_unix_s-a.start_unix_s)))
    pairs=pd.DataFrame(pairs)
    pairs.to_csv(PRIVATE/'time_intersections.csv',index=False)
    print(pairs[(~pairs.matched_labels|~pairs.selected)&(pairs.overlap_seconds>30)][['matched_labels','reason','overlap_seconds','covered']].to_string(index=False))
    folder=PRIVATE/'empty_contracts'
    folder.mkdir(exist_ok=True)
    contracts=dict(allocation='allocation_id participant randomization_date sequence visit intended_arm key_version source custodian',
        enrollment='participant consent_status enrollment_status randomized_status planned_visit session collection_date disposition disposition_reason source',
        aliases='alias participant evidence source_file',
        mood='participant session collection_date timepoint planned_min actual_min item rating scale_version missing_reason source',
        measures='participant collection_date instrument version recall_window item_or_total score scoring_rule missing_reason source',
        conduct='participant session collection_date record_type assessed status coded_result follow_up source',
        acquisition='participant session collection_date task run attempt operator_code system_code lead_set reference montage loaded_xml_sha256 build_sha256 actual_start actual_end interruption execution_log current_trace verified_delivery verified_by source')
    for k,cols in contracts.items():
        if not (folder/(k+'.csv')).exists():pd.DataFrame(columns=cols.split()).to_csv(folder/(k+'.csv'),index=False)
    print(load('mood.csv').panas_ok.value_counts())


if __name__=='__main__':main()
