"""Blinded by default. No assignment or authorization is bundled."""
from outcomes import *
from comparisons import compare
import argparse
from datetime import datetime,timezone
import platform

CODE=['context.py','assignment.py','outcomes.py','comparisons.py','fit.R','study.py','invented.py','secondary.py']
def new(label):
    d=PRIVATE/label/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    d.mkdir(mode=0o700,exist_ok=False,parents=True)
    return d


def blinded():
    blank=neutral()
    src=blinded_sources()
    checks=check_blinded(src,blank)
    target=new('neutral')
    pack=empty()
    pack['visits']=blank
    pack['decisions']=blank[REC].reindex(columns=FIELDS['decisions'],fill_value='')
    for k,v in pack.items(): v.to_csv(target/(k+'.csv'),index=False)
    (target/'scope.json').write_text(json.dumps(source_hashes(),indent=2))
    (target/'checks.json').write_text(json.dumps(checks,indent=2))
    print(checks)
    print(target)


def preview(folder,expected,cohort,key):
    pack={name:read_table(folder/(name+'.csv'),cols) for name,cols in FIELDS.items()}
    counts,panel,x=validate(pack,expected,cohort,key)
    if not any(counts.values()): supplements(pack,x,panel)
    return pack,counts,panel,x


def confirm(folder,evidence,panel,counts,mode):
    require(not any(counts.values()),'Incomplete roster, unresolved dates or missing assignments')
    release=json.loads((folder/'approval.json').read_text())
    for f in ['analyst','approved_by','authorization_ref','cohort_change_log','roster_source']:
        require(isinstance(release.get(f),str) and release[f].strip(),'Missing release evidence')
    require(release.get('state')=='approved' and release.get('mode')==mode and
            release.get('digest')==fingerprint(evidence),'Unapproved, stale or wrong-mode release')
    require(release['roster_size']==panel.study_id.nunique() and release['index_dates']==int(panel.index_observed.sum())
            and panel.index_observed.any(),'Cohort size mismatch')


def execute(pack,src,panel,x,mode,evidence):
    result=assemble(pack,src,panel,x)
    d=new(mode)
    provenance=dict(mode=mode,inputs=evidence,registration=OSF,python=platform.python_version(),pandas=pd.__version__,
                    code={k:sha(HERE/k) for k in CODE})
    (d/'provenance.json').write_text(json.dumps(provenance,indent=2))
    compare(result,d,mode.upper())
    from secondary import prepare
    prepare(result['learning_input'],d,mode)
    (d/'COMPLETE.json').write_text(json.dumps({p.name:sha(p) for p in d.iterdir()},indent=2))
    return d


def synthetic():
    from invented import fixture
    pack,src=fixture()
    expected=pack['visits'][REC]
    counts,panel,x=validate(pack,expected,'demo-v1','demo-key')
    require(not any(counts.values()),'Synthetic inputs incomplete')
    return execute(pack,src,panel,x,'synthetic',dict(seed=SEED))


def restricted(args):
    require(args.folder and args.cohort and args.key_version,'Supply restricted folder and both versions')
    folder=args.folder.resolve()
    require(folder.is_relative_to(PRIVATE.resolve()) and folder.is_dir(),'Use a restricted final_review subfolder')
    for name in [k+'.csv' for k in FIELDS]+['scope.json','approval.json']:
        require(not (folder/name).is_symlink(),'No linked inputs')
    scope=source_hashes()
    require(json.loads((folder/'scope.json').read_text())==scope,'Update source scope under review first')
    evidence=dict(snapshot=scope,returned=stamp(folder),cohort=args.cohort,key=args.key_version,
                  software={k:sha(HERE/k) for k in CODE})
    expected=neutral()
    pack,counts,panel,x=preview(folder,expected,args.cohort,args.key_version)
    require(evidence['returned']==stamp(folder),'Sources changed during import')
    print(json.dumps({**counts,'roster_size':panel.study_id.nunique(),'index_dates':int(panel.index_observed.sum()),
                      'digest':fingerprint(evidence)},default=int))
    if args.mode=='check': return
    confirm(folder,evidence,panel,counts,'authorized')
    evidence['approval']=sha(folder/'approval.json')
    src=blinded_sources()
    check_blinded(src,expected)
    require(scope==source_hashes(),'Frozen inputs changed during import')
    print(execute(pack,src,panel,x,'authorized',evidence))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',nargs='?',choices=['blinded','synthetic','check','authorized'],default='blinded')
    cli.add_argument('--folder',type=Path)
    cli.add_argument('--cohort')
    cli.add_argument('--key-version')
    args=cli.parse_args()
    if args.mode=='blinded': blinded()
    elif args.mode=='synthetic': print(synthetic())
    else: restricted(args)
