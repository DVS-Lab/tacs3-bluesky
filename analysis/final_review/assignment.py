"""One checked study roster. Only the custodian allocation table can supply assignment."""
from context import *
from datetime import date
import hashlib
import re
import os
from itertools import permutations
from common import OSF
os.umask(0o077)

REC=['recorded_id','recorded_visit','collection_date']
CELL=['study_id','allocation_visit']
ARMS=['theta','beta','sham']
TASKS=['bandit','sst']
VISITS=['1','2','3']
EVENTS=['feedback_theta_enhancement','response_beta_erd']
POINTS=['pre','immediate','h1','h2','h3','h4']
FIELDS={
    'visits':'recorded_id recorded_visit collection_date study_id allocation_visit sequence_letter assigned_condition disposition source_ref',
    'decisions':'recorded_id recorded_visit collection_date attempt interrupted reason reviewer cohort_version',
    'allocation':'allocation_id participant randomization_date sequence visit intended_arm key_version source custodian',
    'schedule':'key_version sequence visit intended_arm source',
    'aliases':'alias participant evidence source_file',
    'acquisition':'participant session collection_date task run attempt operator_code system_code lead_set reference montage loaded_xml_sha256 build_sha256 actual_start actual_end interruption execution_log current_trace verified_delivery verified_by source',
    'measures':'participant collection_date instrument version recall_window item_or_total score scoring_rule missing_reason source',
    'mood':'participant session collection_date timepoint planned_min actual_min item rating scale_version missing_reason source',
    'run_clock':'participant session collection_date task run elapsed_min source',
}
FIELDS={k:v.split() for k,v in FIELDS.items()}
SOURCES=[OUT/(n+'.csv') for n in ('visits','bandit_visits','behavior/bandit_trials','behavior/sst_trials',
        'sst_runs','mood','master_manifest')]+[FOLLOW/(n+'.csv') for n in ('band_sensitivity','paired_sensitivity',
        'delivery_crosscheck','spatial_modes')]
HAND=OUT.parent/'assignment_handoff'
SOURCES += [HAND/'for_custodian/visits_to_confirm.csv',HAND/'private_checks/scope.json']
REN=dict(zip(VISIT,REC))


def require(ok,msg):
    if not ok: raise ValueError(msg)


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def empty():
    return {k:pd.DataFrame(columns=v) for k,v in FIELDS.items()}


def read_table(path,cols):
    x=pd.read_csv(path,encoding='utf-8-sig',dtype=str,keep_default_na=False)
    require(set(x)==set(cols),'Unexpected columns in '+path.name)
    return x[cols].apply(lambda s:s.str.strip())


def unique(x,keys):
    require(not x.duplicated(keys).any(),'Duplicate '+' / '.join(keys))


def filled(x,keys):
    require(x[keys].notna().all().all() and x[keys].ne('').all().all(),'Missing '+' / '.join(keys))


def subset(x,y,keys):
    require(x[keys].merge(y[keys].drop_duplicates(),on=keys,how='left',indicator=True)._merge.eq('both').all(),
            'Unknown '+' / '.join(keys))


def source_hashes():
    return {str(f.relative_to(OUT.parent)):sha(f) for f in SOURCES}


def neutral():
    verify()
    scope=json.loads((HAND/'private_checks/scope.json').read_text())
    for p,h in scope['inputs'].items():
        require(sha(OUT.parent/p)==h,'Previous snapshot mismatch')
    sheet=HAND/'for_custodian/visits_to_confirm.csv'
    require(sha(sheet)==scope['sheets']['for_custodian/visits_to_confirm.csv'],'Neutral worksheet changed')
    v=read_table(sheet,FIELDS['visits'])
    require(len(v)==50 and v.iloc[:,3:].eq('').all().all(),'Use untouched neutral worksheet')
    unique(v,REC)
    subset(v,load('visits.csv').rename(columns=REN),REC)
    for k in ['allocation','aliases','acquisition','measures','mood']:
        require(read_table(FOLLOW/'empty_contracts'/(k+'.csv'),FIELDS[k]).empty,'Nonempty template')
    return v


def stamp(path):
    return {p.name:sha(p) for p in sorted(path.glob('*.csv'))}


def validate(pack,expected,cohort,key):
    """Return pending counts for valid partial receipts. Never release a partial roster."""
    require(bool(cohort and key),'Missing cohort or key version')
    for field in [cohort,key]:
        require(bool(re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_.-]*',field)),'Supply a coded version')
    x=pack['visits'].copy()
    decisions=pack['decisions'].copy()
    a=pack['allocation'].copy().rename(columns={'participant':'study_id','visit':'allocation_visit'})
    sch=pack['schedule'].copy().rename(columns={'visit':'allocation_visit'})
    alias=pack['aliases']
    unique(expected,REC)
    for d in [x,decisions]:
        unique(d,REC)
        subset(d,expected,REC)
    for d in [a,sch]:
        require(d.key_version.eq(key).all(),'Schedule version mismatch')
        require(d.allocation_visit.isin(VISITS).all(),'Period outside roster')
        require(d.intended_arm.isin(ARMS+['']).all(),'Unknown assignment')
        filled(d,['source'])
    unique(a,CELL)
    filled(a,['allocation_id','study_id','randomization_date','custodian'])
    require(a.study_id.str.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]*').all(),'Invalid study identifier')
    for k in a.randomization_date.unique(): date.fromisoformat(k)
    # Allocation ID identifies the original randomized person across all periods.
    unique(a[['allocation_id','study_id']].drop_duplicates(),['allocation_id'])
    unique(a[['allocation_id','study_id','randomization_date','sequence']].drop_duplicates(),['study_id'])
    unique(sch,['sequence','allocation_visit'])
    require(sch.sequence.isin(list('ABCDEF')).all() and a.sequence.isin(['',*list('ABCDEF')]).all(),'Invalid sequence')
    if len(sch):
        filled(sch,['intended_arm'])
        require(all(set(s.intended_arm)==set(ARMS) for _,s in sch.groupby('sequence')),'Incomplete schedule permutation')
        require(len(set(tuple(s.sort_values('allocation_visit').intended_arm) for _,s in sch.groupby('sequence')))==sch.sequence.nunique(),
                'Conflicting schedule letters')
    schedule=sch.set_index(['sequence','allocation_visit']).intended_arm.to_dict()
    for i,row in a.iterrows():
        if row.sequence:
            arm=schedule.get((row.sequence,row.allocation_visit))
            require(arm is not None,'Custodian schedule needed for supplied letter')
            require(row.intended_arm in ('',arm),'Original schedule and assignment disagree')
            a.loc[i,'intended_arm']=arm
    unique(a[a.intended_arm!=''],['study_id','intended_arm'])
    require(x.disposition.isin(['','pending','index','repeat','fragment','interrupted','out_of_scope']).all(),'Invalid disposition')
    pending=x.disposition.isin(['','pending'])
    require(x.loc[pending,'assigned_condition'].eq('').all(),'Pending date has treatment')
    x=x[~pending].copy()
    filled(x,['source_ref'])
    require(decisions.cohort_version.isin(['',cohort]).all(),'Conflicting cohort revisions')
    require(decisions.interrupted.isin(['','yes','no','unknown']).all(),'Bad interruption code')
    reviewed=decisions[decisions.reviewer.ne('')]
    filled(reviewed,['reason','attempt','interrupted','cohort_version'])
    x=x.merge(reviewed,on=REC,how='left',validate='one_to_one')
    require(x.loc[x.disposition.eq('interrupted'),'interrupted'].fillna('yes').eq('yes').all(),'Interruption conflict')
    exclude=x.disposition.eq('out_of_scope')
    require(x.loc[exclude,['assigned_condition','sequence_letter','allocation_visit']].eq('').all().all(),'Treatment on excluded record')
    y=x[~exclude].copy()
    filled(y,CELL)
    require(y.allocation_visit.isin(VISITS).all(),'Invalid crosswalk period')
    unique(y[['recorded_id','study_id']].drop_duplicates(),['recorded_id'])
    unique(y[y.attempt.notna()],CELL+['attempt'])
    unique(alias,['alias'])
    filled(alias,['alias','participant','evidence'])
    require(alias.source_file.eq('').all(),'File-specific identity needs a separately reviewed source rebuild')
    require(not set(alias.alias).intersection(alias.participant),'Alias chain or cycle')
    lookup=alias.set_index('alias').participant.to_dict()
    require(not set(alias.alias).intersection(a.study_id),'Alias cannot also identify a different randomized person')
    require(all(lookup.get(p,p)==s for p,s in zip(y.recorded_id,y.study_id)),'Missing or conflicting identity evidence')
    idx=y[y.disposition=='index'].copy()
    unique(idx,CELL)
    unique(idx,['study_id','collection_date'])
    for _,g in idx.groupby('study_id'):
        require(g.sort_values('collection_date').allocation_visit.is_monotonic_increasing,'Period dates reversed')
    link=y.merge(a,on=CELL,how='left',validate='many_to_one')
    for r in link.itertuples():
        if pd.notna(r.randomization_date):
            require(r.randomization_date<=r.collection_date,'Visit predates allocation')
            require(not r.sequence_letter or r.sequence_letter==r.sequence,'Conflicting letter on visit')
            require(not r.assigned_condition or r.assigned_condition==r.intended_arm,'Conflicting assignment on visit')
        require(r.assigned_condition in ['',*ARMS] and r.sequence_letter in ['',*list('ABCDEF')],'Invalid crosswalk annotation')
    counts=dict(pending_dates=len(expected)-x.reviewer.notna().sum(),
                unmatched_attempts=int(link.allocation_id.isna().sum()),missing_arms=int(a.intended_arm.eq('').sum()),
                missing_periods=3*a.study_id.nunique()-len(a),no_roster=int(not len(a)))
    # The original randomized roster anchors denominators, including never observed periods.
    panel=a.merge(idx[REC+CELL+['attempt','interrupted']],on=CELL,how='left',validate='one_to_one')
    panel['index_observed']=panel.recorded_id.notna()
    panel['days_between']=panel.groupby('study_id').collection_date.transform(
        lambda z:pd.to_datetime(z).sort_values().diff().dt.days) if len(panel) else np.nan
    panel['spacing_review']=panel.days_between.lt(7)
    return counts,panel,x
