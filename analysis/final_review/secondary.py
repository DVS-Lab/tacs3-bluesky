"""Run-level input checks and synthetic-only tests for the preregistered learning contrasts."""
from assignment import *
from scipy.special import expit


def design(d):
    groups=list(d.groupby(['study_id','allocation_visit','run','source_file']))
    who=[]; arm=[]
    choices=np.full((len(groups),max(len(g) for _,g in groups)),-1,dtype=np.int64)
    rewards=choices.copy()
    good=choices.copy()
    for k,(_,g) in enumerate(groups):
        require(g.trial_num.is_monotonic_increasing and g.flower1.nunique()==g.flower2.nunique()==1,'Check ordered runs')
        who.append(g.study_id.iloc[0])
        arm.append(['sham','theta','beta'].index(g.intended_arm.iloc[0]))
        choices[k,:len(g)]=np.where(g.valid_choice,g.choice-1,-1)
        rewards[k,:len(g)]=g.reward_valid.fillna(-1).astype(int)
        good[k,:len(g)]=(g.current_good==g.flower2).astype(int)
    require(np.isin(rewards[choices>=0],[0,1]).all(),'Invalid feedback')
    return choices,rewards,good,np.unique(who,return_inverse=True)[1],np.array(arm)


def prepare(trials,dest,mode):
    # Do not run new inferential RL fits until the blinded predictive gate is resolved.
    if trials.empty: return
    from learning import sample, MODELS
    data=design(trials)
    who,arm=data[-2:]
    cases=[]
    for other in (0,2):
        use=np.intersect1d(who[arm==1],who[arm==other])
        name='theta-'+('sham' if other==0 else 'beta')
        cases.append(dict(contrast=name,matched=len(use),status='interpretation withheld'))
    pd.DataFrame(cases).to_csv(dest/'learning_support.csv',index=False)
    if mode!='synthetic':return
    require(trials.study_id.str.startswith('demo_').all(),'Simulation only')
    tests=[]
    for model in MODELS:
        u,ll,offset=sample(model,data,SEED,warm=50,draws=80)
        require(np.isfinite(ll).all(),'Nonfinite synthetic likelihood')
        for other,name in [(0,'theta-sham'),(2,'theta-beta')]:
            use=np.intersect1d(who[arm==1],who[arm==other])
            for j in range(2 if model.startswith('dual') else 1):
                def rates(a):return expit(u[:,use,j]+offset[:,a,None,j])
                diff=(rates(1)-rates(other)).mean(1)
                require(len(diff)==80 and np.isfinite(diff).all(),'Unexpected synthetic contrast')
                tests.append(dict(model=model,contrast=name,rate=j,matched=len(use),draws=len(diff),status='synthetic shape check only'))
    pd.DataFrame(tests).to_csv(dest/'synthetic_learning.csv',index=False)
