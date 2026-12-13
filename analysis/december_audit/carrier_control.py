"""Replay archived development and locked tests independently of live data."""
import json
import subprocess
import sys
import tempfile
from common import V14, OUT, git, write_json


def main():
    with tempfile.TemporaryDirectory(dir=OUT) as d:
        from pathlib import Path
        root=Path(d)
        script='validation/experiments/validate_carrier_estimator.py'
        for f in [script]+['code/rhythm_validation_'+p for p in ['io.py','core.py','carrier.py','config.json']]:
            p=root/f
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(git('show',V14+':'+f))
        for mode in ['development','heldout']:
            args=[sys.executable,str(root/script),mode,'--out',str(root/mode)]
            if mode=='heldout':
                args+=['--lock',str(root/'development/lock.json')]
            subprocess.run(args,check=True,stdout=subprocess.DEVNULL)
            results=json.loads((root/mode/'results.json').read_text())
            print(mode,results['decision'],flush=True)
            write_json(OUT/('carrier_'+mode+'.json'),results)


if __name__=='__main__':
    main()
