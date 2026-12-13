"""Fit the two blinded task checks. Validate registered formulas on separate synthetic observations."""
import subprocess
from common import HERE, ROOT

if __name__=='__main__':
    subprocess.run(['Rscript',str(HERE/'models.R')],cwd=ROOT,check=True)
