"""All labels, choices, times, scores and devices here are invented."""
from assignment import *
from datetime import timedelta


def fixture():
    rng=np.random.default_rng(SEED)
    pack=empty()
    tables={k:[] for k in pack}
    src={k:[] for k in ('trials','bandit','sst','mood','eeg','settings')}
    orders=dict(zip('ABCDEF',permutations(ARMS)))
    for letter,order in orders.items():
        for period,arm in zip(VISITS,order):
            tables['schedule'].append(['demo-key',letter,period,arm,'fiction'])
    for i in range(16):
        sid=f'demo_{i:02d}'
        alias='old_'+sid
        if i==0: tables['aliases'].append([alias,sid,'invented',''])
        letter='ABCDEF'[i%6]
        for name,val in [('GSAS',rng.integers(1,32)),('CUDIT-R',rng.integers(1,25))]:
            tables['measures'].append([sid,'2030-01-01',name,'sim','baseline','baseline_total',str(val),'sim','','fake'])
        base=rng.normal()
        for j,period in enumerate(VISITS):
            arm=orders[letter][j]
            day=str(date(2030,2,1)+timedelta(days=9*j))
            rec=[alias if i==j==0 else sid,period,day]
            key=dict(zip(REC,rec))
            tables['allocation'].append([f'alloc{i}',sid,'2030-01-01',letter,period,arm,'demo-key','fiction','test'])
            tables['visits'].append(rec+[sid,period,letter,'','index','fake'])
            tables['decisions'].append(rec+['primary','yes' if i==1 and j==0 else 'no','documented','sim','demo-v1'])
            src['bandit'].append(dict(**key,eligible=not (i==15 and j==1),reasons='one_side' if i==15 and j==1 else '',sensitivity=True))
            for k,point in enumerate(POINTS):
                for scale in ['pa','na']:
                    if i==2 and k==2:continue
                    tables['mood'].append(rec+[point,str(60*(k-1)),str(60*(k-1)),scale,str(int(np.clip(14+2*base+rng.normal()*2,5,25))),'demo','','fake'])
            npaired=3 if i<2 else 2 if i<6 else 1 if i<14 else 0
            for phase in ['pre','post']:
                if j>=npaired and not (phase=='pre' and 6<=i<9 and j==1 or phase=='post' and 5<=i<14 and j==2):
                    continue
                for event in EVENTS:
                    src['eeg'].append(dict(**key,recording=sid+period+phase,event=event,phase=phase,opposed=i==0 and j==0,
                        replay=rng.normal()+base+(.2 if phase=='post' and arm=='theta' else 0)))
            for task in TASKS:
                for run in [1,2]:
                    slot=dict(key,task=task,run=run)
                    order=run+2*((task=='bandit')==(i%2==0))
                    src['settings'].append(dict(**slot,programmed_xml='dummy',recorded_nic='dummy'))
                    if i<10 and i!=1:
                        tables['acquisition'].append(rec+[task,str(run),'primary','op','pc','leads','ref','test',
                            '1'*64,'2'*64,day+'T11:00',day+'T11:10','no','log','trace','yes','review','fake'])
                    if task=='sst' and i==15 and j==2: continue
                    src['mood'].append(dict(**slot,pa=rng.normal(15+base,2),na=rng.normal(10+base,2),panas_ok=i!=14,
                        task_order=1+(order>2),run_order=order,elapsed_min=order*11))
                    tables['run_clock'].append(rec+[task,str(run),str(order*11+rng.uniform()),'fake'])
                    if task=='bandit':
                        reward=rng.binomial(1,.6,100)
                        choice=1
                        for u,w in enumerate(reward):
                            last=reward[u-1] if u else np.nan
                            stay=rng.binomial(1,1/(1+np.exp(-(.7*base+(1 if last==1 else -.4)-.4*(arm=='theta')+j*.12))))
                            if u and not stay:choice=3-choice
                            src['trials'].append(dict(**key,run=run,trial_num=u+1,source_file=sid+period+str(run),reward_valid=w,
                                choice=choice,flower1=1,flower2=2,current_good=1+(u//25)%2,
                                prev_reward=last,valid_choice=True,valid_wsls=u>0,stay=stay,shift=1-stay))
                    else:
                        delay=.275+rng.normal(0,.012)
                        failed=rng.integers(9,16)
                        limit=91-rng.integers(0,4)
                        for u in range(91):
                            stop=u<24
                            rx=.39 if stop else .59+.035*base-.025*(arm=='beta')+.008*j
                            src['sst'].append(dict(**slot,is_stop=stop,responded=(not stop or u<failed) and u<limit,
                                go_accuracy_value=np.nan if stop else float(u<limit and rng.random()<.94),
                                rt_s=rx+rng.normal(0,.055) if (not stop or u<failed) and u<limit else np.nan,
                                observed_ssd_s=delay,ssd_used_s=delay,ssd_saved_s=delay,invalid_event=False,
                                missing_stop_signal=False,ssd_timing_mismatch=False,ssd_state_mismatch=False,
                                response_before_stop_display=False,bet=1))
    for j,kind in enumerate(['repeat','fragment']):
        rec=['demo_00','1','2030-02-0'+str(2+j)]
        tables['visits'].append(rec+['demo_00','1','','',kind,'fake'])
        tables['decisions'].append(rec+[kind,'unknown','documented','sim','demo-v1'])
    for k,rows in tables.items(): pack[k]=pd.DataFrame(rows,columns=FIELDS[k])
    return pack,{k:pd.DataFrame(rows) for k,rows in src.items()}
