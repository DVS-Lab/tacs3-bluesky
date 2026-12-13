"""Reproduce the blinded follow-up. Routine QA is analysis/lab_qa/run.py."""
from base import *
import argparse, json, os, subprocess

STAGES=['evidence','review','reference_modes','reconcile','check_sessions','behavioral','prediction','strategy','neural','ledger','figures']


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',choices=STAGES+['all','verify'],default='all')
    choice=parser.parse_args().stage
    verify()
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MPLBACKEND='Agg')
    for stage in STAGES:
        if choice in ['all',stage]:
            print(stage,flush=True)
            subprocess.run([sys.executable,str(HERE/(stage+'.py'))],cwd=ROOT,env=env,check=True)
    if choice in ['all','verify']:
        for suite in ['analysis/december_audit/test_audit.py','analysis/lab_qa/test_session.py','analysis/followup/test_followup.py']:
            subprocess.run([sys.executable,'-m','pytest','-q',suite],cwd=ROOT,env=env,check=True)
        files=list((HERE/'results').glob('*'))+list(HERE.glob('*.py'))
        write_json(PRIVATE/'verified.json',dict(frozen=BASE,reviewed=FROZEN,manifest=sha(OUT/'master_manifest.csv'),
                                                code_and_results={p.relative_to(ROOT).as_posix():sha(p) for p in files}))


if __name__=='__main__':main()
