"""Local blinded QA. No Git executable or snapshot lock required."""
from checks import *
import argparse, base64, io, os, platform, html, uuid
from datetime import datetime, timezone
import scipy, matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt

VERSION='1.2'
ESC=html.escape
STYLE="""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font:16px/1.45 system-ui;color:#132e40;max-width:1140px;margin:3% auto;padding:0 2%}
h1{font-size:29px}h2{margin:1.6em 0 .3em}table{border-collapse:collapse;font-size:14px;width:100%}
th,td{padding:7px 11px;text-align:left!important;white-space:nowrap;border-bottom:1px solid #c8d7de}
th{background:#eaf1f4}section{overflow:auto}img{width:100%;max-width:1000px}b{color:#08655a}
header{border-top:5px solid #087267;background:#eef7f4;padding:14px}a{color:#045c91}
strong{color:#a23614}small{color:#405665}</style>"""


def software():
    sources=[*HERE.glob('*.py'),*(ROOT/'analysis/behavioral_analysis').glob('*.py'),
             *(ROOT/'analysis/december_audit'/f for f in ('common.py','behavior.py','inventory.py','signals.py')),
             ROOT/'analysis/behavioral_analysis/config.json']
    return dict(version=VERSION,python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,
                scipy=scipy.__version__,matplotlib=matplotlib.__version__,
                source={f.relative_to(ROOT).as_posix():sha(f) for f in sorted(sources)})


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def plot(task,frames):
    if not frames:return ''
    fig,axes=plt.subplots(len(frames),2,figsize=(11,2.85*len(frames)),squeeze=False,layout='constrained')
    a,b='#14638c','#c45122'
    for (k,d),(left,right) in zip(frames.items(),axes):
        if task=='bandit':
            trial=np.arange(1,len(d)+1)
            left.scatter(trial,d.chosen_flower,s=9,label='Chosen',color=a)
            left.step(trial,pd.to_numeric(d.current_good),where='mid',color=b,label='Better flower',lw=1.5)
            for i in trial[d.is_reversal]:left.axvline(i,c='gray',alpha=.4,ls=':')
            left.set(ylabel='Flower ID',xlabel='Trial',title=k+' • Choices and reversals')
            right.hist(d.rt_ms.dropna(),bins=18,color=a)
            right.set(xlabel='Response time (ms)',ylabel='Choices',title='Valid responses')
        else:
            st=d[d.is_stop]
            for col,label,style,color in [('planned_ssd_s','Scheduled','-',a),('ssd_saved_s','Saved','--',b),('observed_ssd_s','Onset','o','#188357')]:
                left.plot(np.arange(1,len(st)+1),1000*st[col],style,color=color,ms=3,label=label)
            left.set(ylabel='Delay (ms)',xlabel='Stop trial',title=k+' • Staircase')
            for g,label,color in [(d[d.go_accuracy_value.eq(1)],'Correct go',a),(st[st.responded],'Failed stop',b)]:
                right.hist(1000*g.rt_s.dropna(),bins=np.arange(0,1550,50),alpha=.65,color=color,label=label)
            right.set(xlabel='Response time (ms)',ylabel='Trials',title='Response distributions')
            right.legend(fontsize=8)
        left.legend(fontsize=8,loc='best',ncol=3)
        for ax in (left,right):ax.spines[['top','right']].set_visible(False)
    out=io.BytesIO()
    fig.savefig(out,dpi=100,format='png')
    plt.close(fig)
    return '<img alt="Run trajectories and response-time distributions" src="data:image/png;base64,'+base64.b64encode(out.getvalue()).decode()+'">'


def table(rows):
    if not len(rows):return '<p>No observations in this snapshot.</p>'
    frame=pd.DataFrame(rows)
    frame.columns=[c.replace('_',' ') for c in frame]
    s=frame.to_html(index=False,border=0,na_rep='—',float_format=lambda v:f'{v:.3f}'.rstrip('0').rstrip('.'))
    for word in [CHECK,MISS,'STALE','SUPERSEDED']:s=s.replace('>'+word+'<','><strong>'+word+'</strong><')
    return '<section>'+s+'</section>'


def report(m,tables,frames,example=''):
    p,v,day,task,quick=m['query']
    title=task.upper()+' • '+p+' • visit '+str(v)+' • '+day
    result=STYLE+'<title>'+title+'</title><header><b>'+ESC(example or 'Restricted • Local QA')+'</b><h1>'+title+'</h1>'
    result+=('<p>Illustration only • synthetic earlier snapshot</p>' if example else
             '<p>Saved snapshot • see the <a href="../../../index.html">cumulative index</a> for current status. Refresh before use.</p>')
    result+=table([m['summary']])+'<p>No assignment or delivery conclusion. This report never authorizes stimulation.</p></header>'
    def part(label,key,note=''):
        return '<h2>'+label+'</h2><p>'+note+'</p>'+table(tables[key])
    result+=part('Session history','history','Exact ID only. Negative intervals indicate later dates.')+part('Review notes','issues')
    result+=part('Expected files','coverage','One pre, two active runs and one post. Equivalent copies count once. Seconds are blank if unavailable.')
    result+=part('Active runs','metrics','Scroll sideways for all measures. Rates are proportions. P10 and P90 bound the central 80% of responses.')
    result+=plot(task,frames)
    if task=='bandit':
        result+=part('Visit decision','visit','Previous outcomes reset at run boundaries. Switching after two losses on the same flower is descriptive. Poor learning alone is allowed. Eligibility here covers behavioral criteria only.')
    else:
        result+=part('Pooled visit sensitivity only','visit','Use the run estimates first. Raw SSRT is arithmetic only. The person needs at least 50 stop trials across usable visits. Recorded onsets do not prove physical display. Positive slowing means later go responses were slower.')
    result+=part('Questionnaire coverage','mood','Ten consistent items per active run. Other assessment times require separate records.')
    result+=part('EEG quality','signal','Filtered r is the median scalp correlation. Review values over 0.90, gaps, flat leads or fewer than six good scalp channels. On pre/post EEG, opposed flags unusually large F3 activity moving opposite to the other leads. This is an exploratory review signal only. See channels.csv.')
    result+=part('Event timing','events','Inside counts use the exported EEG time range. A missing residual means no independent clock comparison. Overlap alone cannot verify synchronization.')
    result+=part('Run records','metadata','A sidecar or nonzero counter alone cannot establish delivery. Refer missing blocks or interruptions to Jacob.')
    result+=part('Changes since preceding same-mode check','changes','Input and decision changes. Prior snapshots remain available.')
    result+='<p><small>'+m['created']+' UTC • QA '+VERSION+' • '+m['snapshot']+'</small></p>'
    return result


def records(out):
    return [json.loads(p.read_text(encoding='utf8')) for p in sorted((out/'runs').glob('*/*/snapshot.json'))]


def atomic(path,content):
    tmp=path.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    tmp.write_text(content,encoding='utf8')
    tmp.replace(path)


def refresh(root,out):
    out.mkdir(exist_ok=True,parents=True)
    seen=set(); rows=[]; sw=software()
    for m in reversed(records(out)):
        q=tuple(m['query'])
        folder=out/m['folder']
        if q in seen:state='SUPERSEDED'
        elif m['snapshot']!=digest([m['files'],m['software'],m['query']]):state='INCOMPLETE'
        elif any(not (folder/f).is_file() or sha(folder/f)!=h for f,h in m['products'].items()):state='INCOMPLETE'
        elif sw!=m['software'] or snapshot(root,*q)!=m['files']:state='STALE'
        else:state='CURRENT'
        seen.add(q)
        rows.append(dict(state=state,participant=q[0],visit=q[1],date=q[2],task=q[3],mode='behavior' if q[4] else 'full',
                         **m['summary'],time_utc=m['created'],report=m['folder']+'/report.html'))
    rows=[dict(state=row.pop('state'),report=row.pop('report'),**row) for row in rows]
    body=table(rows)
    for row in rows:
        path=row['report']
        body=body.replace('>'+path+'<','><a href="'+path+'">Open</a><')
    atomic(out/'summary.csv',pd.DataFrame(rows).to_csv(index=False))
    atomic(out/'index.html',STYLE+'<title>Session QA</title><h1>Restricted session QA</h1><p>Checked '+utc()+
           ' UTC. Refresh after file changes. Current means inputs match at check time. An incomplete session can be current. Delivery remains unevaluated.</p>'+body)


def utc():
    return datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%f')


def run(root,out,pid,visit,day,task,quick=False,example=''):
    pid=participant_id(pid)
    if not re.fullmatch('[GR]?[0-9]{1,10}',pid) or not 1<=visit<=99 or task not in ('bandit','sst'):
        raise ValueError('Check coded participant, visit and task')
    if date.fromisoformat(day).isoformat()!=day:raise ValueError('Date must use YYYY-MM-DD')
    q=[pid,visit,day,task,quick]
    files=snapshot(root,*q)
    sw=software()
    summary,tables,frames=analyze(root,files,*q)
    if snapshot(root,*q)!=files:raise RuntimeError('Inputs changed during check. Rerun after upload completes.')
    stamp=utc()
    folder=Path('runs')/('-'.join(map(str,q)))/stamp
    path=out/folder
    prior=[r for r in records(out) if r['query']==q]
    m=dict(created=stamp,query=q,software=sw,files=files,snapshot=digest([files,sw,q]),summary=summary,folder=folder.as_posix(),
           decisions=dict(expected=SLOTS,configuration=CFG,person_stop_min=50,clock_review_ms=20,filtered_r=.9,
                          policy='No forced links, no treatment coding. See task guide for thresholds.'))
    changes=[]
    if prior:
        last=prior[-1]
        for name,x,y in [('input',last['files'],files),('decision',last['summary'],summary)]:
            for key in sorted(set(x)|set(y)):
                if x.get(key)!=y.get(key):changes.append(dict(kind=name,item=key,before=x.get(key,'absent'),now=y.get(key,'absent')))
        if last['software']!=sw:changes.append(dict(kind='software',item='code or runtime changed'))
    tables['changes']=changes or [dict(note='Unchanged' if prior else 'First check')]
    path.mkdir(parents=True,exist_ok=False)
    for name,rows in tables.items():
        (pd.DataFrame(rows) if rows else pd.DataFrame(columns=['no_records'])).to_csv(path/(name+'.csv'),index=False)
    pd.DataFrame(files.items(),columns=['source','sha256']).to_csv(path/'inputs.csv',index=False)
    (path/'report.html').write_text(report(m,tables,frames,example),encoding='utf8')
    m['products']={p.name:sha(p) for p in path.iterdir()}
    atomic(path/'snapshot.json',json.dumps(m,indent=2))
    refresh(root,out)
    return path


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root',type=Path,default=ROOT)
    cli.add_argument('--output',type=Path)
    cli.add_argument('--participant')
    cli.add_argument('--visit',type=int)
    cli.add_argument('--date')
    cli.add_argument('--task',choices=['sst','bandit'])
    cli.add_argument('--behavior-only',action='store_true')
    cli.add_argument('--refresh',action='store_true')
    args=cli.parse_args()
    root=args.root.resolve()
    out=(args.output or root/'audit_private/session_qa').resolve()
    if out.is_relative_to(root) and not out.is_relative_to(root/'audit_private'):
        cli.error('Within a checkout, use the ignored audit_private directory.')
    if args.refresh:refresh(root,out)
    elif not all([args.participant,args.visit,args.date,args.task]):cli.error('Supply participant, visit, date and task.')
    else:
        path=run(root,out,args.participant,args.visit,args.date,args.task,args.behavior_only)
        print(path/'report.html')
    print(out/'index.html')
