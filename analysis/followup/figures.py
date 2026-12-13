"""Aggregate distributions for the public report. No ID traces leave private storage."""
from base import *
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd
import html, re

DEST=HERE/'results'
DARK='#183549'; BLUE='#12657e'; GOLD='#b94f24'; GREEN='#057468'; GREY='#596f7a'


def page(title,subtitle):
    plt.rcParams.update({'font.size':10,'axes.titleweight':'bold','axes.labelcolor':DARK,
                         'axes.edgecolor':'#bad0d7','text.color':DARK,'xtick.color':DARK,'ytick.color':DARK,
                         'axes.spines.right':False,'axes.spines.top':False,'axes.spines.left':False})
    fig,axes=plt.subplots(1,2,figsize=(11,4.85))
    fig.subplots_adjust(left=.09,right=.975,bottom=.22,top=.70,wspace=.38)
    fig.text(.04,.91,title,weight='bold',fontsize=17)
    fig.text(.04,.845,subtitle,color=GREY,fontsize=11)
    for ax in axes:
        ax.grid(axis='y',color='#dce6e8',lw=.7)
        ax.set_axisbelow(True)
        ax.tick_params(axis='both',length=0,pad=6)
    return fig,axes


def save(fig,name,note):
    fig.text(.04,.043,'DEC 11  •  EARLIER SNAPSHOT     '+note,color=GREY,fontsize=9)
    fig.savefig(DEST/(name+'.png'),dpi=150,facecolor='white')
    plt.close(fig)


def main():
    data=pd.read_csv(DEST/'followup.csv').set_index('result')
    fig,(a,b)=page('Participants adapted faster than either learning model predicted',
        '88 runs across 21 recorded IDs  •  Equal weight per ID  •  Shading spans 95% of simulated group outcomes')
    cols=['reversal_0_0','reversal_1_2','reversal_3_5','reversal_6_10','reversal_11_15']
    for m,label,color in [('single_k','One rate',GOLD),('dual_k','Two rates',BLUE)]:
        src=read(m+'_ppc.csv').set_index('metric')
        x=np.arange(5)
        g=src.loc[cols]
        a.fill_between(x,g.lo.to_numpy(),g.hi.to_numpy(),color=color,alpha=.13)
        a.plot(x,g.pred,color=color,label=label,lw=2,ls='--' if m=='single_k' else '-')
    a.plot(x,g.observed,'o-',lw=2.5,color=DARK,label='Observed')
    a.set_xticks(x,['0','1–2','3–5','6–10','11–15'])
    a.set(xlabel='Trials since the better flower changed',ylim=(.10,.85))
    a.set_title('Choice accuracy after reversal',loc='left',pad=12)
    a.yaxis.set_major_formatter(PercentFormatter(1))
    a.legend(frameon=False,fontsize=9)
    g=src.loc[['lose_shift','two_losses_shift','win_stay','two_wins_stay']]
    x=np.arange(4)
    b.vlines(x,g.pred,g.observed,color='#b5c8cc',lw=2)
    b.plot(x,g.observed,'o',color=DARK,label='Observed')
    b.errorbar(x,g.pred,yerr=[g.pred-g.lo,g.hi-g.pred],fmt='s',color=BLUE,label='Two rates',capsize=4)
    b.set_xticks(x,['Loss','Two losses','Win','Two wins'])
    b.set(xlim=(-.42,3.42),ylim=(.30,1.02))
    b.yaxis.set_major_formatter(PercentFormatter(1))
    b.set_title('Switch after losses, stay after wins',loc='left',pad=12)
    b.text(1.12,.545,'63% vs 44%',color=GOLD,weight='bold')
    b.legend(frameon=False,loc='lower right',fontsize=9)
    save(fig,'learning','Two outcomes refer to consecutive choices of the same flower. Both models include choice repetition.')
    fig,(a,b)=page('Slower responses within runs and faster responses after the task',
        'Active runs and short pre/post assessments measure different changes. Neither comparison uses assignment.')
    slowing=read('slowing.csv')
    counts=slowing['mean']
    bins=np.arange(-90,241,30)
    a.hist(counts,bins=bins,color=BLUE,edgecolor='white')
    a.axvline(0,color=GREY,ls=':',lw=1.4)
    a.axvline(39.25624,color=GOLD,lw=2)
    a.set_title('Go RT change within 88 active runs',loc='left',pad=12)
    a.set(xlabel='Second half minus first half (ms)',ylabel='Runs')
    a.text(.98,.86,'+39 ms per ID',color=GOLD,weight='bold',ha='right',transform=a.transAxes)
    brief=read('brief_changes.csv')
    both=(brief.go_rt_mean_ms<0)&(brief.stop_success_rate<0)
    categories=[both,(brief.go_rt_mean_ms<0)&~both,(brief.go_rt_mean_ms>=0)&(brief.stop_success_rate<0),
                (brief.go_rt_mean_ms>=0)&(brief.stop_success_rate>=0)]
    values=[c.sum() for c in categories]
    b.bar(range(4),values,color=[GOLD,BLUE,BLUE,BLUE],width=.72)
    for i,v in enumerate(values):b.text(i,v+.5,str(v),ha='center',weight='bold')
    b.set_xticks(range(4),['Faster\nLower','Faster\nSame / up','Same / slower\nLower','Same / slower\nSame / up'],fontsize=9)
    b.set(ylabel='Pairs',xlabel='Go speed and stopping success after the task',ylim=(0,max(values)+4))
    b.set_title('Direction of change in 40 visit pairs',loc='left',pad=12)
    save(fig,'stopping','19 active and 20 paired IDs. Visits repeat within IDs. The orange line shows the ID-weighted mean.')
    total=pd.read_csv(DEST/'ledger.csv').set_index('result')
    fig,(a,b)=page('The task responses were present before and after the session',
        'Bandit task  •  22 visits with both recordings across 14 recorded IDs  •  All conditions pooled')
    for ax,band,ev,heading,col in [(a,'theta','feedback_theta_enhancement','Theta after feedback',GREEN),
                                   (b,'beta','response_beta_erd','Beta around the choice',BLUE)]:
        keys=[band+'_paired_pre',band+'_paired_post','power_post_pre_bandit_'+ev]
        g=total.loc[keys]
        ax.axhline(0,color=GREY,ls='--',lw=1)
        ax.axvspan(1.55,2.45,color='#edf2f4')
        for j,r in enumerate(g.itertuples()):
            ax.errorbar(j,r.estimate,yerr=[[r.estimate-r.lower],[r.upper-r.estimate]],fmt='o',ms=7,color=col if j<2 else DARK,capsize=4,lw=2)
            ax.text(j,r.upper+.14,f'{r.estimate:+.2f}',ha='center',weight='bold',color=DARK)
        ax.set_xticks([0,1,2],['Pre EEG','Post EEG','Post − pre'])
        ax.set_title(heading,loc='left',pad=11)
        ax.set(ylim=(-1.22,2.0),xlim=(-.45,2.45),ylabel='Task response (dB)')
    save(fig,'prepost','Intervals show 95% uncertainty. Both post − pre intervals include zero. Stimulation conditions remain blinded.')
    fig,(a,b)=page('EEG power around each event relative to its own trial baseline',
        'Bandit task  •  Pre and post recordings combined  •  Rows show different ways of processing the same task data')
    for ax,key,title,color in [(a,'theta','Theta after feedback',GREEN),(b,'beta','Beta around the choice',BLUE)]:
        labels=['Replay','Native','P3/P4','0.3–40 Hz','Both proxies','Tight clock','−50 ms','+50 ms']
        keys=['replay','native','posterior','low','guarded','clock10','minus50','plus50']
        g=data.loc[[key+'_'+k for k in keys]]
        y=np.arange(len(keys))[::-1]
        ax.grid(False)
        ax.grid(axis='x',color='#dce6e8',lw=.7)
        ax.axvline(0,c=GREY,ls=':',lw=1.4)
        ax.errorbar(g.estimate,y,xerr=[g.estimate-g.lower,g.upper-g.estimate],color=color,fmt='o',capsize=3)
        ax.set_yticks(y,[f'{l} ({int(n)})' for l,n in zip(labels,g.n_labels)],fontsize=9)
        ax.set(xlabel='Event window minus within-trial baseline (dB)',xlim=(-1.4,1.4),ylim=(-.65,7.65))
        ax.set_title(title,loc='left',pad=12)
    fig.subplots_adjust(left=.15,wspace=.53)
    save(fig,'bands','Parentheses give ID counts. Intervals resample IDs. A stimulation effect requires a comparison across assigned conditions.')
    fig,(a,b)=page('High scalp correlation can hide an unusual F3 signal',
        '178 pre/post files linked to exactly one recorded visit and task  •  Six scalp leads  •  No treatment grouping')
    r=read('reference.csv')
    a.hist([r.raw_r,r.filtered_r],bins=np.linspace(-1,1,17),label=['Acquisition','1–45 Hz'],color=[GREY,BLUE])
    a.legend(frameon=False)
    a.set(xlabel='Median pairwise correlation',ylabel='Recordings')
    a.set_title('Scalp correlation distribution',loc='left',pad=12)
    b.hist([r.ratio[r.filtered_r<=.9],r.ratio[r.filtered_r>.9]],stacked=True,color=[BLUE,GOLD],
           bins=np.linspace(0,1,11),edgecolor='white',label=['r ≤ 0.90','r > 0.90'])
    b.set(xlabel='Share of variance remaining',ylabel='Recordings')
    b.legend(frameon=False)
    b.set_title('After subtracting the scalp average',loc='left',pad=12)
    save(fig,'reference','Six recordings in orange retained over 97% of variance. F3 moved opposite to the other five channels.')
    def block(s):
        if s.startswith('# '):return '<h1>'+html.escape(s[2:])+'</h1>'
        if s.startswith('## '):return '<h2>'+html.escape(s[3:])+'</h2>'
        img=re.fullmatch(r'!\[([^]]+)\]\(([^)]+)\)',s)
        if img:return '<img src="'+img[2]+'" alt="'+html.escape(img[1])+'">'
        s=re.sub(r'\*\*([^*]+)\*\*',r'<b>\1</b>',html.escape(s))
        return '<p>'+re.sub(r'\[([^]]+)\]\(([^)]+)\)',r'<a href="\2">\1</a>',s)+'</p>'
    page_text=(DEST/'README.md').read_text(encoding='utf8').strip().split('\n\n')
    (DEST/'index.html').write_text("""<!doctype html><meta charset=utf-8>
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>BlueSky follow-up</title>
    <style>body{max-width:1020px;margin:3% auto;font:18px/1.55 system-ui;padding:0 3%;color:#183549}p{max-width:870px}
    h1{font-size:32px}h2{border-top:2px solid #cce2e3;padding-top:22px;margin-top:42px}a{color:#00628a}img{width:100%}
    @media print{img{break-inside:avoid}h2{break-after:avoid}}</style>"""+'\n'.join(map(block,page_text)),encoding='utf8')
    index="""<!doctype html><meta charset=utf-8><title>Restricted analysis • Dec 11</title><style>
    body{max-width:1050px;margin:3% auto;font:17px/1.5 system-ui;color:#183549}img{width:100%}a{color:#045f7a}
    </style><h1>Restricted follow-up • Earlier Dec 11 snapshot</h1>
    <p>Blinded analysis. Delivery, identity and artifact adjudication are incomplete. Valid only for the frozen source manifest.</p>
    <p><a href="queue.html">Retrieval queue</a> · <a href="tracker.html">Case details</a> ·
    <a href="qa_validation/index.html">Real session checks</a> · <a href="review_packet/index.html">Blinded rating packet</a> ·
    <a href="../../analysis/followup/results/index.html">Aggregate findings</a></p>
    <h2>Individual trajectories</h2><p>Choose a recorded label to see eligible go time distributions, stop delays, success, stopping latency and learning. Blank panels mean no eligible run.</p>"""
    index+=' · '.join('<a href="trajectories/'+p.name+'">'+html.escape(p.stem)+'</a>' for p in sorted((PRIVATE/'trajectories').glob('*.png')))
    index+='<h2>Restricted diagnostic files</h2>'+''.join(f'<p><a href="{p.name}">{p.stem.replace("_"," ")}</a></p>' for p in sorted(PRIVATE.glob('*.csv')))
    (PRIVATE/'index.html').write_text(index,encoding='utf8')


if __name__=='__main__':main()
