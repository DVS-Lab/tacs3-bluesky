"""Generate wholly invented fixtures. Write examples only from disposable directories."""
from run import *

PID='G19999'
DAY='2027-01-08'
CASES=dict(bandit=['ordinary','side_bias','conflict'],sst=['ordinary','waiting','race','incomplete','timing'])


def fixture(root,task,scenario='ordinary',visit=1,day=DAY,signal=False):
    rng=np.random.default_rng(310)
    subj='sub-'+PID
    paths=[]
    for i,k in enumerate(SLOTS):
        main=k.startswith('run')
        folder=root/('data/'+subj if main else 'stimulation/pre-stimulation-participant-responses')
        folder.mkdir(exist_ok=True,parents=True)
        stem=f'{subj}_ses-{visit}_run-{i}' if main else f'{subj}-{visit}'
        stamp=day+f'_{10+i}-00-00'
        f=folder/(stem+'_task-'+task+'_'+(stamp+'_events' if main else k+'_'+stamp)+'.csv')
        n=(230 if main else 115) if task=='bandit' else (91 if main else 54)
        t=datetime.fromisoformat(day+f'T{10+i}:00:00+00:00').timestamp()
        seconds=600 if main else 300
        stim=t+np.linspace(1,seconds-3,n)
        if task=='bandit':
            preferred=np.where(np.arange(n)//23%2==0,1,2)
            choice=np.where(rng.random(n)<.7,preferred,3-preferred)
            if scenario=='side_bias':choice[:]=1
            df=pd.DataFrame(dict(trial_num=np.arange(n)+1,choice=choice,flower1=10,flower2=20,
                slot1_position='left',slot2_position='right',current_good=preferred*10,
                reward=(rng.random(n)<np.where(preferred==choice,.78,.22)).astype(int),rt=rng.integers(250,780,n),
                trial_start_unix_time=stim*1000,choice_onset_unix_time=(stim+.5)*1000,feedback_onset_unix_time=(stim+1)*1000,
                run_start_task_time=0,run_end_task_time=seconds,run_end_unix_time=(t+seconds)*1000))
        else:
            state=.25;rows=[];stops=0
            for j,on in enumerate(stim):
                stop=j%4==1
                response=not stop or stops%2==1
                scheduled=state
                if stop:
                    state=np.clip(state+(-.05 if response else .05),.05,.9)
                    stops+=1
                rt=float(rng.normal(.56,.05)) if not stop else .38 if response else ''
                if scenario=='race' and stop and response:rt=.78
                if scenario=='waiting' and not stop:rt+=.55*j/n
                delay=scheduled+(.12 if scenario=='timing' and j==1 else 0)
                rows.append(dict(trialNumber=j+1,stop=int(stop),response=int(response),rt=rt,
                    ssd=round(state,3) if scenario!='timing' or j!=2 else .85,
                    stim_onset=on,stop_onset=on+delay if stop else '',iti_offset=on+3,run_start_unix=t,
                    go_correct=int(not stop),stop_success=int(stop and not response)))
            df=pd.DataFrame(rows)
        if main:
            df['run']=i
            for j in range(1,11):
                df['panas_valence_'+str(j)]='positive' if j<=5 else 'negative'
                df['panas_rating_'+str(j)]=rng.integers(1,6)
            paths.append(f)
        if scenario=='conflict' and i==2:continue
        if scenario=='incomplete' and i==2:df=df.head(14)
        df.to_csv(f,index=False)
        if scenario=='conflict' and i==1:
            df.loc[0,'rt']=311
            df.to_csv(f.with_name(f.name.replace('00-00_events','03-00_events')),index=False)
        if signal:
            write_eeg(root,task,k,t,seconds,visit)
    return paths


def write_eeg(root,task,k,start,seconds,visit):
    folder=root/'stimulation/stimulation-data'
    folder.mkdir(exist_ok=True,parents=True)
    name=datetime.fromtimestamp(start,timezone.utc).strftime('%Y%m%d%H%M%S')+f'_{PID}-{visit}_'+task+(
        '-'+k[-1] if k.startswith('run') else '_'+k)
    labels=['F3','Fp1','FCz','FT7','F4','P4','P3','EXT']
    msec=int(1000*start)
    n=500*seconds
    meta=f"""EEG montage:
{chr(10).join(f'Channel {j+1}: {x}' for j,x in enumerate(labels))}
Accelerometer
EEG units: nV
EEG sampling rate: 500 Samples/second
Number of EEG channels: 8
StartDate (firstEEGtimestamp): {msec}
Number of records of EEG: {n}
Number of packets lost: 0
Number of records of Stimulation: 0
Ftacs (Hz): 9876.54321
"""
    (folder/(name+'.info')).write_text(meta,encoding='ascii')
    template=np.zeros((5000,13),dtype=np.int64)
    template[:,:8]=np.random.default_rng(37).integers(-7000,7000,(5000,8))
    with (folder/(name+'.easy')).open('w',encoding='ascii') as stream:
        for i in range(0,n,5000):
            template[:,-1]=msec+2*(i+np.arange(5000,dtype=np.int64))
            np.savetxt(stream,template,fmt='%d',delimiter='\t')


def generate():
    dest=HERE/'examples'
    dest.mkdir(exist_ok=True)
    for task,cases in CASES.items():
        for name in cases:
            with tempfile.TemporaryDirectory() as td:
                root=Path(td)
                full=name=='ordinary'
                fixture(root,task,name,signal=full)
                if full and task=='sst':fixture(root,task,visit=2,day='2027-01-15')
                folder=run(root,root/'audit_private/test',PID,1,DAY,task,not full,'SYNTHETIC • '+name)
                shutil.copyfile(folder/'report.html',dest/(task+'_'+name+'.html'))


if __name__=='__main__':generate()
