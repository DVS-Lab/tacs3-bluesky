"""One pair-specific estimator for all domains. Write only to the restricted run folder."""
from assignment import *
import subprocess
from scipy.stats import t as student
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

THETA=[('theta','sham'),('theta','beta')]
BETA=[('beta','sham'),('beta','theta')]
EEG=THETA+[('beta','sham')]
COLORS={'theta':'#087e70','beta':'#265b99','sham':'#846634'}


def interval(y):
    y=pd.Series(y).dropna()
    n=len(y)
    m=y.mean()
    ci=student.ppf(.975,n-1)*y.sem() if n>1 else np.nan
    return dict(n=n,mean=m,lower=m-ci,upper=m+ci)


def pair(d,a,b):
    z=d[d.intended_arm.isin([a,b])].copy()
    z=z[z.groupby('study_id').intended_arm.transform('nunique')==2].copy()
    z['active']=z.intended_arm.eq(a).astype(int)
    return z


def endpoints(z):
    d=z['trial']
    for w,y,name in [(1,'stay','win_stay'),(0,'shift','lose_shift')]:
        yield name,d[d.prev_reward==w],y,THETA,'logit'
    s=z['sst']
    ok=s[s.ssrt_eligible.eq(True)]
    for field in ('ssrt_ms','p_success','p_respond','go_rt_ms','go_accuracy','omission_rate'):
        yield field,ok[ok.run!='pooled'],field,BETA,('stop' if field in ['p_success','p_respond'] else 'run')
    yield 'pooled_sensitivity',ok[ok.run=='pooled'],'ssrt_ms',BETA,'pooled'
    for event in EVENTS:
        e=z['eeg'][z['eeg'].event==event]
        yield event,e,'change',EEG,'eeg'
        yield event+'_omit_opposed',e[~e.opposed],'change',EEG,'eeg'
    for scale in ['pa','na']:
        m=z['task_mood'].dropna(subset=['elapsed_min','task_order','run_order'])
        yield 'during_'+scale,m,scale,THETA,'during'
        q=z['post_mood']
        yield 'follow_'+scale,q[(q['item']==scale)&(q.timepoint!='pre')].dropna(subset=['baseline']),'rating',THETA,'follow'


def draw(dest,data,contrasts,tag):
    for kind,names in [('EEG',EVENTS),('behavior',['win_stay','lose_shift','ssrt_ms'])]:
        fig,axes=plt.subplots(len(names),3,figsize=(12,3.6*len(names)),squeeze=False)
        for i,name in enumerate(names):
            for j,ax in enumerate(axes[i]):
                if (name,j) not in data:
                    ax.axis('off')
                    continue
                f,a,b=data[name,j]
                col='change' if kind=='EEG' else 'value'
                title={'feedback_theta_enhancement':'Feedback theta','response_beta_erd':'Choice beta'}.get(name,name.replace('_',' '))
                ax.set_title(title+'   ·   '+a+' − '+b,fontsize=11)
                ax.spines[['right','top']].set_visible(False)
                if f.empty:
                    ax.text(.5,.5,'No matched participants',ha='center',transform=ax.transAxes)
                    continue
                if kind=='EEG':
                    for off,arm in [(0,a),(3,b)]:
                        h=f[f.intended_arm==arm]
                        ax.plot([off,off+1],h[['pre','post']].to_numpy().T,color=COLORS[arm],alpha=.25,lw=1)
                        for x,k in [(off,'pre'),(off+1,'post')]:
                            iv=interval(h[k])
                            ax.plot(x,iv['mean'],'o',color=COLORS[arm])
                            if iv['n']>1:ax.vlines(x,iv['lower'],iv['upper'],color=COLORS[arm],lw=2)
                    ax.set_xticks([0,1,3,4],[a+' pre','post',b+' pre','post'],fontsize=8)
                    ax.axhline(0,color='#8296a2',ls=':',zorder=0)
                    ax.set_ylabel('Event vs baseline (dB)')
                else:
                    wide=f.groupby(['study_id','intended_arm'])[col].mean().unstack()
                    ax.plot([0,1],wide[[a,b]].to_numpy().T,lw=1,alpha=.45,color=COLORS[a])
                    ax.set_xticks([0,1],[a,b])
                    ax.set_xlim(-.3,1.3)
                    ax.set_ylabel('ms' if name=='ssrt_ms' else 'Proportion')
                ax.set_xlabel(contrasts[name,j],fontsize=9)
        fig.suptitle(tag+'   •   '+kind+'   |   matched participants within each panel',fontsize=13)
        fig.text(.5,.013,'Lines follow the same participant. Δ is the mean paired difference with its 95% interval.'+
                 (' For EEG, compare post minus pre between assignments.' if kind=='EEG' else ''),ha='center',fontsize=9)
        fig.tight_layout(rect=(0,.045,1,.96))
        fig.savefig(dest/(kind+'.png'),dpi=150)
        plt.close(fig)


def change_plot(dest,plots,captions,tag):
    fig,axes=plt.subplots(2,3,figsize=(12,7.4),squeeze=False)
    for i,name in enumerate(EVENTS):
        for j in range(3):
            ax=axes[i,j]
            f,a,b=plots[name,j]
            ax.set_title(('Feedback theta' if i==0 else 'Choice beta')+'   ·   '+a+' − '+b,fontsize=11)
            ax.spines[['right','top']].set_visible(False)
            if f.empty:
                ax.text(.5,.5,'No matched participants',ha='center',transform=ax.transAxes)
                continue
            values=f.pivot(index='study_id',columns='intended_arm',values='change')[[a,b]]
            ax.axhline(0,color='#99aab2',ls=':',zorder=0)
            ax.plot([0,1],values.to_numpy().T,color='#6d8898',alpha=.55,marker='o',lw=1,ms=3)
            diff=values[a]-values[b]
            point=interval(diff)
            ax.scatter(2+np.linspace(-.06,.06,len(diff)),diff,s=15,alpha=.55,c='#314958')
            if len(diff)>1:ax.vlines(2.16,point['lower'],point['upper'],color=COLORS[a],lw=2)
            ax.scatter(2.16,point['mean'],s=45,c=COLORS[a])
            ax.set_xticks([0,1,2],[a,b,'Difference'])
            ax.set_xlim(-.25,2.47)
            ax.set_xlabel(captions[name,j],fontsize=9)
            ax.set_ylabel('Post − pre (dB)')
    fig.suptitle(tag+'   |   EEG change within matched participants',fontsize=14)
    fig.text(.5,.013,'One line per participant. Dots at right show individual differences and the paired mean with its 95% interval.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.04,1,.95))
    fig.savefig(dest,dpi=145)
    plt.close(fig)


def compare(z,dest,tag,fit=True):
    for k,v in z.items():v.to_csv(dest/(k+'.csv'),index=False)
    rows=[];points=[];models=[];coverage=[];byarm=[]
    for subset_name in ['assigned','verified_only']:
        plots={}; captions={}
        for name,frame,col,contrasts,kind in endpoints(z):
            frame=frame[frame.verified] if subset_name=='verified_only' else frame
            d=frame.dropna(subset=[col]).copy()
            d['value']=d[col]
            for arm in ARMS:
                t=d[d.intended_arm==arm]
                byarm.append(dict(subset=subset_name,outcome=name,arm=arm,rows=len(t),
                                  **interval(t.groupby('study_id').value.mean())))
            for j,(a,b) in enumerate(contrasts):
                f=pair(d,a,b)
                lab=dict(subset=subset_name,outcome=name,contrast=a+'-'+b)
                detail=f.groupby(['study_id','intended_arm']).value.mean().unstack().reindex(columns=[a,b])
                diff=detail[a]-detail[b]
                info=interval(diff)
                rows.append(dict(**lab,**info))
                for person,row in detail.iterrows():
                    points.append(dict(**lab,study_id=person,first=row[a],second=row[b],difference=row[a]-row[b]))
                count=[d.loc[d.intended_arm==arm,'study_id'].nunique() for arm in [a,b]]
                universe=z['flow'].study_id.nunique()
                n=len(diff)
                coverage.append(dict(**lab,roster=universe,first_only=count[0]-n,second_only=count[1]-n,
                                     both=n,neither=universe-sum(count)+n,rows=len(f)))
                plots[name,j]=f,a,b
                captions[name,j]=f"n = {n}   |   Δ {info['mean']:.2f} [{info['lower']:.2f}, {info['upper']:.2f}]" if n>1 else 'n = 1   |   interval unavailable'
                if len(f):
                    f=f.assign(**lab,kind=kind)
                    models.append(f.reindex(columns=['subset','outcome','contrast','kind','study_id','active','allocation_visit',
                        'run','value','n_stops','pre','post','cudit','gsas','run_order','task_order','bandit_first','elapsed_min','baseline','timepoint']))
        draw(dest,plots,captions,tag+'   •   '+subset_name)
        change_plot(dest/(subset_name+'_changes.png'),plots,captions,tag+'   •   '+subset_name)
        for k in ['EEG','behavior']:(dest/(k+'.png')).rename(dest/(subset_name+'_'+k+'.png'))
    for k,items in [('contrasts',rows),('matched_scores',points),('coverage',coverage),('by_arm',byarm)]:
        pd.DataFrame(items).to_csv(dest/(k+'.csv'),index=False)
    if fit and z['sst'].ssrt_eligible.eq(True).any():
        s=z['sst']
        g=s[s.ssrt_eligible.eq(True)&s.run.ne('pooled')].copy()
        for label,scope in [('assigned',g),('verified_only',g[g.verified])]:
            if not scope.empty:
                models.append(scope.assign(subset=label,outcome='ssrt_ms',contrast='joint',kind='gsas',
                                value=scope.ssrt_ms)[['subset','outcome','contrast','kind','study_id','allocation_visit',
                                'run','value','gsas','intended_arm']])
    if models and fit:
        pd.concat(models).to_csv(dest/'model_input.csv',index=False)
        with (dest/'fit.log').open('w') as log:
            subprocess.run(['Rscript','--vanilla',str(HERE/'fit.R'),str(dest)],stdout=log,stderr=log,check=True)
    return pd.DataFrame(rows)
