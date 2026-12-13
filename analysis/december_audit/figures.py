"""Group summaries are publishable. All individual traces stay in the ignored output."""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from common import OUT, HERE, VISIT, load

PUBLIC=HERE/'results'
NAVY='#192F47'
A='#007777'
B='#B94821'
G='#56718D'
DIM='#506379'
PALE='#EAF1F5'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.edgecolor':'#C6D2DB',
    'axes.spines.top':False,'axes.spines.right':False,'text.color':NAVY,'axes.labelcolor':DIM,
    'xtick.color':DIM,'ytick.color':DIM,'axes.titleweight':'bold','axes.titlesize':12,
    'figure.constrained_layout.use':True,'pdf.fonttype':42,'axes.titlepad':12,'axes.titlelocation':'left'})


def save(f,name,private=False):
    loc=OUT if private else PUBLIC
    f.savefig(loc/(name+'.png'),dpi=200,bbox_inches='tight',pad_inches=.14)
    plt.close(f)


def ribbon(ax,x,lines,color,label):
    values=np.asarray(lines)
    y=np.nanmean(values,axis=0)
    rng=np.random.default_rng(702)
    w=rng.multinomial(len(values),np.ones(len(values))/len(values),size=2000)
    z=w@np.nan_to_num(values)/(w@np.isfinite(values)).clip(1)
    lo,hi=np.quantile(z,[.025,.975],axis=0)
    ax.fill_between(x,lo,hi,color=color,alpha=.15,lw=0)
    ax.plot(x,y,color=color,label=label,lw=2)
    return y


def grid(ax):
    ax.grid(axis='y',color=PALE,lw=1)
    ax.set_axisbelow(True)


def behavior(z,e):
    b=load('behavior/reversals.csv').query('phase=="active"').merge(z[z.accuracy.notna()][VISIT],on=VISIT)
    q=b.pivot_table(index='participant',columns='offset',values='accuracy')
    fig,axes=plt.subplots(1,2,figsize=(11,3.8),gridspec_kw={'width_ratios':[1.2,1]})
    ax=axes[0]
    ax.axvline(-.5,ls='--',color=G,lw=1)
    ax.axhline(.5,ls=':',color=G)
    y=ribbon(ax,q.columns,q,A,'Higher-probability option')
    ax.scatter(q.columns,y,s=17,color=A,zorder=3)
    ax.set(title='A    Choice after a reversal',xlabel='Trial relative to change in reward probabilities',
           ylabel='Chose the better option',ylim=(.05,1.01),xticks=[-5,0,5,10,15])
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.text(.1,.1,'New contingencies',color=G,fontsize=9)
    ax=axes[1]
    labels=['Stayed after a win','Switched after a loss','Stop success','Correct go response']
    names=['bandit_p_win','bandit_p_loss','sst_p_success','sst_go_accuracy']
    for pos,(key,label) in enumerate(zip(names,labels)):
        m=e.loc[key]
        color=A if pos<2 else G
        ax.errorbar(m.estimate,3-pos,xerr=[[m.estimate-m.lower],[m.upper-m.estimate]],color=color,
                    fmt='o',capsize=4,lw=2,markersize=7)
        ax.text(.03,3-pos+.13,label,fontsize=10)
        ax.text(.03,3-pos-.18,f'{m.estimate:.1%}',color=color,weight='bold')
    ax.set(yticks=[],ylim=(-.55,3.6),xlim=(0,1.04),title='B    Feedback and inhibition',xlabel='Mean across recorded IDs')
    ax.grid(axis='x',color=PALE)
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    grid(axes[0])
    save(fig,'performance')
    fig,axes=plt.subplots(2,2,figsize=(11,6))
    for ax,col,label in zip(axes.ravel(),['accuracy','p_win','p_loss','ssrt_ms'],
                            ['Accuracy','Win-stay','Lose-shift','Run-mean SSRT (ms)']):
        d=z.pivot(index='participant',columns='session',values=col).reindex(columns=['1','2','3'])
        ax.plot([1,2,3],d.to_numpy().T,color=G,marker='o',alpha=.4,lw=1,ms=3)
        ax.plot([1,2,3],d.mean(),color=B,marker='o',lw=2)
        ax.set(xticks=[1,2,3],title=label,xlabel='Recorded visit number')
        grid(ax)
    save(fig,'individual_trajectories',True)


def erp():
    pairs=load('erp_pairs.csv').query('method=="local_1hz"')
    waves=np.load(OUT/'waves.npz')
    x=1000*waves['times']
    fig,axes=plt.subplots(1,2,figsize=(11,3.9),sharey=True)
    for ax,phase,label in zip(axes,['pre','post'],['Before','After']):
        p=pairs[pairs.phase==phase]
        ax.axvspan(200,400,color=PALE)
        ax.axvline(0,color=G,ls='--',lw=.9)
        ax.axhline(0,color=G,lw=.8)
        for ix,title,color in [('wave_index_a','Gain',A),('wave_index_b','Loss',B)]:
            d=np.stack([waves['wave'][a[ix].to_numpy()].mean(0) for _,a in p.groupby('participant')])
            ribbon(ax,x,d,color,title)
        ax.set(title=f'{label}   ·   {p.participant.nunique()} IDs, {len(p)} recordings',
               xlim=(-500,1000),xlabel='Time from feedback (ms)',xticks=[-500,-250,0,250,500,750,1000])
        ax.legend(loc='lower left',frameon=False,ncol=2)
    axes[0].set_ylabel('F3 voltage (µV, positive up)')
    m=max(abs(v) for ax in axes for v in ax.get_ylim())
    axes[0].set_ylim(-1.15*m,m)
    save(fig,'feedback')
    ids=pairs.groupby(VISIT).phase.nunique().reset_index().query('phase==2')
    g=pairs.merge(ids[VISIT],on=VISIT)
    fig,axes=plt.subplots(1,2,figsize=(11,3.7))
    ax=axes[0]
    for phase,label,color in [('pre','Before',A),('post','After',B)]:
        rows=g[g.phase==phase]
        dif=np.stack([(waves['wave'][a.wave_index_a]-waves['wave'][a.wave_index_b]).mean(0)
                      for _,a in rows.groupby('participant')])
        ribbon(ax,x,dif,color,label)
    ax.set(title='A    Gain minus loss, paired visits',xlabel='Time from feedback (ms)',ylabel='F3 voltage (µV)',xlim=(-500,1000))
    ax.axvspan(200,400,color=PALE,zorder=-2)
    ax.legend(frameon=False,ncol=2)
    ax=axes[1]
    q=load('erp_means.csv').query('method=="local_1hz" and n>=10 and kind=="go_correct"')
    q=q.merge(load('recording_links.csv').query('status=="one_recorded_match"')[['recording']])
    d=np.stack([waves['wave'][a.wave_index].mean(0) for _,a in q.groupby('participant')])
    ribbon(ax,x,d,G,'Correct go')
    ax.set(title='B    Correct go responses',xlabel='Time from response (ms)',ylabel='F3 voltage (µV)',xlim=(-500,1000))
    for ax in axes:
        ax.axhline(0,color=G,lw=.8)
        ax.axvline(0,color=G,ls='--',lw=.9)
    save(fig,'paired')


def diagnostic(e):
    fig,axes=plt.subplots(1,2,figsize=(11,3.7))
    ax=axes[0]
    d=load('eeg_quality.csv').query('status=="checked" and phase in ["pre","post"]')
    bins=np.linspace(-.5,1,31)
    for col,label,color in [('raw_r','Raw',G),('filtered_r','1–45 Hz',A),('average_r','Rereferenced',B)]:
        ax.hist(d[col],bins,histtype='step',lw=2,color=color,label=label)
    ax.set(title='A    Shared signal across channels',xlabel='Median pairwise correlation per recording',ylabel='Recordings')
    ax.legend(frameon=False,fontsize=9)
    grid(ax)
    ax=axes[1]
    rows=['power_bandit_feedback_theta_enhancement','power_bandit_response_beta_erd','power_sst_response_beta_erd']
    for i,key in enumerate(rows):
        r=e.loc[key]
        ax.errorbar(r.estimate,2-i,xerr=[[r.estimate-r.lower],[r.upper-r.estimate]],color=A if i==0 else G,
                    fmt='o',lw=2,capsize=4)
    ax.set(yticks=[2,1,0],yticklabels=['Feedback θ\nBandit','Choice β\nBandit','Correct go β\nSST'],
           xlim=(-1.75,1.5),ylim=(-.6,2.6),title='B    Fixed-band task responses',xlabel='Change relative to baseline (dB)')
    ax.axvline(0,ls='--',color=G,lw=1)
    grid(ax)
    save(fig,'signals')
    fig,axes=plt.subplots(1,2,figsize=(11,3.4))
    d=load('impedance_summary.csv').query('denominator=="all_paths" and channel==1')
    for ax,mode,title in zip(axes,['standalone','continuous'],['Standalone checks','During recording']):
        p=d[d.export_type==mode].set_index('period').loc[['pre-Oct','2026-10','2026-11','2026-12']]
        y=p.any_flag/p.files
        ax.bar(range(4),y,color=[G,G,B,A],width=.6)
        for i,(f,n) in enumerate(zip(p.any_flag,p.files)):
            ax.text(i,f/n+.012,f'{f}/{n}',ha='center',fontsize=10,weight='bold')
        ax.set(ylim=(0,.44),title=title,xticks=range(4),xticklabels=['Before Oct','Oct','Nov','Dec to date'])
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        grid(ax)
    axes[0].set_ylabel('Exports with a channel 1 flag')
    save(fig,'impedance')


def build(z,ledger):
    PUBLIC.mkdir(exist_ok=True)
    e=ledger.set_index('result')
    behavior(z,e)
    erp()
    diagnostic(e)


if __name__=='__main__':
    build(load('trajectory.csv'),load('estimates.csv'))
