"""Run from the repository root. Replays use only versioned sources."""
import argparse
import os
import platform
from importlib.metadata import version
import subprocess
import sys
from common import BASE, ROOT, OUT, HERE, V12, V14, IMP, BANDIT, OSF, sha, git, write_json


def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=['inventory','behavior','models','signals','rhythms','events','delivery','report','verify','all'],default='all')
    args=parser.parse_args()
    os.chdir(ROOT)
    OUT.mkdir(parents=True,exist_ok=True)
    os.environ.update(PYTHONPATH=str(ROOT/'analysis'),MPLBACKEND='Agg',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    if git('diff','--name-only',BASE,'--','data','stimulation','pilot_data','code','analysis/behavioral_analysis','analysis/Avi theta_beta_analysis','analysis/Jamie theta_beta_analysis'):
        raise ValueError('Study source files differ from the December snapshot')
    def call(*args):
        print('Running',*args,flush=True)
        subprocess.run([sys.executable,*args],check=True)
    def stage(name):
        return args.stage in (name,'all')
    if stage('inventory'):
        (OUT/'complete.json').unlink(missing_ok=True)
        call('analysis/december_audit/common.py')
        call('-m','behavioral_analysis','--root',str(ROOT),'--output',str(OUT/'behavior'),'--no-plots')
        call('analysis/december_audit/inventory.py')
        call('analysis/december_audit/history.py',str(OUT))
    for name,files in [('behavior',['behavior']),('models',['models','learning']),('signals',['signals']),
                       ('rhythms',['carriers','spectra','timing','carrier_control']),('events',['events','challenge']),('delivery',['delivery']),('report',['report'])]:
        if stage(name):
            for module in files:
                call(str(HERE/(module+'.py')))
    if stage('verify'):
        os.environ['TACS3_REAL_ROOT']=str(ROOT)
        call('-m','pytest','-q','-rs','analysis/december_audit/test_audit.py','analysis/behavioral_analysis/tests')
        r_version=subprocess.check_output(['Rscript','-e','cat(R.version.string,as.character(packageVersion("lme4")))'],text=True)
        deps=[line.split('==')[0] for line in (HERE/'requirements.txt').read_text().splitlines() if line]
        write_json(OUT/'complete.json',dict(snapshot=BASE,verification_commit=git('rev-parse','HEAD').decode().strip(),
            verification_scope=args.stage,r_and_lme4=r_version,worktree_changes=git('status','--porcelain','--','analysis/december_audit').decode(),
            results_sha256={p.name:sha(p) for p in (HERE/'results').iterdir() if p.is_file()},
            code_sha256={p.name:sha(p) for p in HERE.iterdir() if p.suffix in {'.py','.R','.json','.txt','.md','.tsv'}},
            references=[V12,V14,IMP,BANDIT],registration_hashes=OSF,system=platform.platform(),
            python=sys.version,packages={p:version(p) for p in deps},manifest_sha256=sha(OUT/'master_manifest.csv')))


if __name__=='__main__':
    run()
