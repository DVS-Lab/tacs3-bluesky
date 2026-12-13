"""Append aggregate results to a copy. Preserve all previous bytes."""
from context import *
from common import BASE
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def read(name):return pd.read_csv(HERE/(name+'.csv'))


def figure():
    fig,axes=plt.subplots(1,2,figsize=(11,4.9))
    fig.subplots_adjust(left=.075,right=.975,top=.68,bottom=.25,wspace=.42)
    ink='#17374b'
    fig.text(.04,.90,'EEG consistency depends on when we measure it',fontsize=18,weight='bold',color=ink)
    fig.text(.04,.818,'Bandit   •   Blinded, December 11 snapshot   •   More trials help within a recording. Stability across visits remains uncertain.',fontsize=10.2,color='#4d6575')
    ax,bx=axes
    for band,color,off in [('theta','#007c68',.09),('beta','#205581',-.09)]:
        curve=read('trial_curve').query('minimum==100')
        curve=curve[curve.event.str.contains(band)]
        ax.plot(curve.n,curve.half_r,'o-',label=band.title()+'   ·   '+str(int(curve.units.iloc[0]))+' files',color=color,lw=2)
        g=read('splits').query("variant=='replay' and unit in ['file','change']")
        g=g[g.event.str.contains(band)].set_index('unit').loc[['file','change']]
        h=read('baseline').query("variant=='replay'")
        h=h[h.event.str.contains(band)]
        mid=np.r_[g.half_r,h.icc]
        lo=np.r_[g.lo,h.lo]
        hi=np.r_[g.hi,h.hi]
        bx.errorbar(mid,np.array([2.,1.,0.])+off,xerr=[mid-lo,hi-mid],color=color,fmt='o',capsize=3,ms=6,lw=1.6)
    for a in axes:
        a.spines[['top','right']].set_visible(False)
        a.tick_params(labelsize=9)
    ax.set(xticks=[20,40,60,80,100],ylim=(0,1),xlabel='Total trials drawn per recording',ylabel='Median half-to-half correlation')
    ax.grid(axis='y',alpha=.18)
    ax.set_title('Same recordings at every trial count',fontsize=11,weight='bold',color=ink,pad=12)
    ax.legend(frameon=False,fontsize=9)
    bx.set(yticks=[2,1,0],yticklabels=['Recording\n56 files','Post − pre\n22 visits','Pre vs pre\n7 IDs'],xlim=(-.9,1),ylim=(-.46,2.46))
    bx.set_xlabel('Coefficient and 95% bootstrap interval')
    bx.axvline(0,c='#778c97',ls=':',zorder=0)
    bx.set_title('Internal consistency and repeat visits',fontsize=11,weight='bold',color=ink,pad=12)
    fig.text(.04,.077,'Top two rows use random halves of the available trials. The bottom row uses across-visit ICC. A negative ICC indicates poor repeatability.',fontsize=9.2,color=ink)
    fig.savefig(HERE/'reliability.png',dpi=145)
    plt.close(fig)


def main():
    verify()
    figure()
    previous=HERE.parent/'followup/results/ledger.csv'
    events=prev('band_sensitivity.csv')
    keep=events[~events.recording.isin(prev('spatial_modes.csv').query('opposed').recording)]
    complete=keep.pivot(index=VISIT+['event'],columns='phase',values='replay').dropna().reset_index()
    support=[]
    for domain,d in [('Bandit',load('bandit_visits.csv').query('eligible and not date_conflict')),
                     ('SST',load('sst_runs.csv').query('analysis_eligible')),
                     ('EEG',prev('paired_sensitivity.csv').query("method=='replay'")),
                     ('EEG without opposed',complete)]:
        dated=d.drop_duplicates(VISIT)
        assert not dated.duplicated(['participant','session']).any()
        n=dated.groupby('participant').size()
        assert n.between(1,3).all()
        support.append(dict(domain=domain,labels=len(n),visits=n.sum(),one=(n==1).sum(),two=(n==2).sum(),
                            three=(n==3).sum(),multiple=(n>=2).sum(),all_possible_period_pairs=(n*(n-1)//2).sum()))
    save(pd.DataFrame(support),'support.csv',True)
    rows=[]
    def add(name,unit,n,estimate,source,code,note,labels=None,lo=None,hi=None):
        rows.append(dict(result=name,unit=unit,n_labels=labels,observations=n,estimate=estimate,lower=lo,upper=hi,
                         decision=note,input=source,code=code+'.py',snapshot=BASE,input_digest=sha(HERE/source)))
    for result in support:
        add('multi_visit_'+result['domain'].replace(' ','_'),'labels',result['visits'],result['multiple'],'support.csv','publish',
            'Two or more usable visits before identity and assignment review. Not a matched treatment count.',result['labels'])
    for r in read('splits').query("variant=='replay' and unit in ['file','pre','change']").itertuples():
        add('split_'+r.event+'_'+r.unit,'Pearson r',r.units,r.half_r,'splits.csv','reliability',
            'Median random split. Resample recorded IDs. Internal consistency only.',r.labels,r.lo,r.hi)
    for r in read('baseline').query("variant=='replay'").itertuples():
        add('repeat_'+r.event,'ICC(1,1)',r.visits,r.icc,'baseline.csv','reliability',
            'Exploratory absolute agreement of repeated pre recordings. Low precision.',r.labels,r.lo,r.hi)
    for r in read('robustness').query("method in ['without_opposed','alt_base','narrow','early','late']").itertuples():
        add('review_'+r.event+'_'+r.stage+'_'+r.method,'dB',r.observations,r.mean_db,'robustness.csv','reliability',
            'Blinded label means. Exploratory sensitivity only.',r.labels,r.lo,r.hi)
    for name in ['filtered_relative','filtered_link','filtered_pc1','filtered_sum8']:
        add('opposed_'+name,'median',6,read('spatial_summary').iloc[0][name],'spatial_summary.csv','spatial_report',
            'Selected waveform group. No cause inferred.',4)
    add('opposed_expanded_screen','files',234,6,'channels_count.csv','spatial_report','All readable pre/post exports.')
    add('session_checks_behavior_pass','reports',8,4,'qa_counts.csv','qa_history','All eight incomplete. No delivery confirmation.')
    old=previous.read_bytes()
    assert old.endswith(b'\n') and pd.read_csv(previous).columns.tolist()==list(rows[0])
    out=HERE/'ledger.csv'
    out.write_bytes(old+pd.DataFrame(rows).to_csv(index=False,header=False,float_format='%.9g').encode())
    assert out.read_bytes().startswith(old) and len(pd.read_csv(out))==len(pd.read_csv(previous))+len(rows)


if __name__=='__main__':main()
