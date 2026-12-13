"""Reevaluate both frozen carrier estimators with identical v1.4 input and clock checks."""
import copy
import importlib.util
import json
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from common import OUT, ROOT, write_json

sys.path.insert(0,str(OUT/'v14'))
import rhythm_validation_io as io


def engine(version):
    spec=importlib.util.spec_from_file_location('engine_'+version,OUT/version/'rhythm_validation_core.py')
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module,json.loads((OUT/version/'rhythm_validation_config.json').read_text())


def pair(job):
    cfg=json.loads((OUT/'v14/rhythm_validation_config.json').read_text())
    return io.load_pair(ROOT,job,cfg['preprocessing'])


def cases(job):
    if job['task']=='bandit':
        return ['response_beta_erd','feedback_theta_enhancement']
    return ['response_beta_erd','stop_success_beta_enhancement','stop_failure_beta_enhancement']


def process(job):
    rows=[]
    try:
        raw,t,fs,names,events,clock=pair(job)
        error=None
    except io.InputError as exc:
        error=str(exc)
    for version in ['v12','v14']:
        mod,cfg=engine(version)
        problem=error
        if not problem:
            try:
                clean,filt,roi,refs,qc=mod.preprocess(raw,fs,names,cfg['preprocessing'])
            except io.InputError as exc:
                problem=str(exc)
        for name in cases(job):
            row=dict(subject=job['subject'],session=job['session'],phase=job['phase'],task=job['task'],
                     recording=job['id'],eeg=job['eeg'],events=job['events'],event=name,method=version,
                     hash_eeg=job['sha256'].get('eeg'),status='input_error')
            rows.append(row)
            if problem:
                row['error']=problem
                continue
            try:
                logs=io.select_events(events,job['task'],name,job['clock_domain'],job)
                row.update(io.alignment_qc(logs,events,t,cfg['preprocessing']))
                spec=cfg['estimands'][name]
                # The two modules import different versions under the same library name.
                sys.path.insert(0,str(OUT/version))
                sys.modules.pop('rhythm_validation_carrier',None)
                try:
                    result,arrays,epochs,times=mod.estimate(clean,filt,t,fs,names,roi,refs,logs,spec,cfg,
                                                          **({'raw':raw} if version=='v14' else {}))
                finally:
                    sys.path.pop(0)
                row.update({k:result.get(k) for k in ('n_eligible','n_retained','candidate_hz','individualized_frequency_hz',
                    'reliable','effect_db','ocular_screen_status','ocular_channel','bootstrap_detection_fraction',
                    'contrast_extremum_hz_descriptive','bootstrap_ci_hz','splits','failure_reasons','data_adequacy_reasons',
                    'reference_channels','roi_channels','exclusions','target_identifiability_reasons')})
                band=(arrays['freqs']>=spec['band_hz'][0]) & (arrays['freqs']<=spec['band_hz'][1])
                row['band_db']=float(arrays['trials'][:,band].mean()) if len(epochs) else None
                row['status']='pass' if result['reliable'] else 'qc_fail'
                row['stage']=('eligible_count' if result['n_eligible']<cfg['reliability']['min_epochs'] else
                              'quality_or_yield' if result.get('data_adequacy_reasons') else
                              'passed' if result['reliable'] else 'unstable_or_absent')
                if version=='v14':
                    log_path=OUT/'events'/(job['id']+'_'+name+'.csv')
                    pd.DataFrame(logs).to_csv(log_path,index=False)
            except io.InputError as exc:
                row.update(error=str(exc),**exc.diagnostics)
                if str(exc)=='no_eligible_events':
                    row.update(status='qc_fail',stage='eligible_count',n_eligible=0,n_retained=0)
    return rows


def main():
    (OUT/'events').mkdir(exist_ok=True)
    jobs=json.loads((OUT/'jobs.json').read_text())['jobs']
    rows=[]
    with ProcessPoolExecutor(max_workers=3) as pool:
        for i,result in enumerate(pool.map(process,jobs)):
            rows.extend(result)
            if i%10==0:
                print(i+1,flush=True)
                pd.DataFrame(rows).to_csv(OUT/'carrier_partial.csv',index=False)
    d=pd.DataFrame(rows)
    assert not d.duplicated(['recording','method','event']).any()
    d.to_csv(OUT/'carriers.csv',index=False)
    print(d.groupby(['method','status']).size())


if __name__=='__main__':
    main()
