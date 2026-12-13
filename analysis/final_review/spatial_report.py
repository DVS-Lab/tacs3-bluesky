"""Aggregate technical figure. Dated sources and crosswalk stay private."""
from f3 import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import base64

def main():
    verify()
    d=pd.read_csv(PRIVATE/'spatial.csv',dtype={'participant':str})
    c=pd.read_csv(PRIVATE/'channels.csv')
    a=d[d.filtered_opposed]
    b=d[d.linked&~d.filtered_opposed&d.participant.isin(a.participant)]
    assert len(a)==6 and a.participant.nunique()==b.participant.nunique()==4
    counts=c[c.stage=='filtered'].merge(d[['file_id','later','linked']],on='file_id',validate='many_to_one')
    save(counts.groupby(['later','linked','channel']).flag.agg(['size','sum']).reset_index(),'channels_count.csv',True)
    names=LABELS[:-1]+['Cheek']
    rows=[]; co=[]; slopes=[]; channels=[]; summary=[]
    for label,frame in [('Opposed',a),('Other files · same IDs',b),('Other linked',d[d.linked&~d.filtered_opposed])]:
        agg=frame.select_dtypes(include='number').drop(columns=['file_id']).median().to_dict()
        summary.append(dict(group=label,n=len(frame),labels=frame.participant.nunique(),**agg))
        for stage in ['raw','filtered']:
            z=c[(c.stage==stage)&c.file_id.isin(frame.file_id)]
            channels.append(z.groupby('channel')[['sd','link','ratio','peak','slow','line']].median().reset_index().assign(group=label,stage=stage))
            arrays={key:[] for key in ['r','cov','scaled']}
            for i in frame.file_id:
                with np.load(PRIVATE/'spatial'/f'{i}.npz') as data:
                    cov=data[stage+'_cov']
                    arrays['cov'].append(cov)
                    arrays['r'].append(data[stage+'_r'])
                    arrays['scaled'].append(cov[0]*7/cov[0,0])
            for key in ['r','cov']:
                med=np.median(arrays[key],axis=0)
                for idx,line in enumerate(med):
                    rows.append(dict(group=label,stage=stage,metric=key,channel=LABELS[idx],**dict(zip(LABELS,line))))
            if stage=='filtered':
                co.append(np.median(arrays['r'],axis=0))
                slopes.append(np.array(arrays['scaled']))
    save(pd.DataFrame(rows),'matrices.csv',True)
    save(pd.concat(channels),'lead_summary.csv',True)
    save(pd.DataFrame(summary),'spatial_summary.csv',True)
    matched=d[d.linked&d.participant.isin(a.participant)]
    save(matched.groupby(['participant','filtered_opposed'])[['filtered_relative','filtered_link','filtered_retained','filtered_erank']].median().reset_index(),'same_label.csv')
    q=load('impedance.csv')
    q=q[q.current & q.timestamp.ge('2026-10-01')]
    stats=q.groupby(['export_type',q.timestamp.str[:10].gt(CUT).rename('later'),'channel']).ever.agg(['size','sum']).reset_index()
    save(stats,'check_coverage.csv',True)
    # Preserve date comparisons once per exact ID and day.
    v=prev('reference_dates.csv')
    v['era']=np.where(v.date>CUT,'later','through Nov 18')
    v['check']=np.select([v.checks.isna(),v.flagged.gt(0)],['absent','flag'],'no flag')
    save(v.groupby(['era','check']).opposed.agg(['size','sum']).reset_index(),'date_coverage.csv',True)
    ss=prev('channel1.csv')
    files=a[['date','participant','task','phase','source_file','sha256','fraction','filtered_relative','filtered_link','filtered_sum8']].sort_values('date')
    save(files,'affected.csv')
    info=load('eeg_quality.csv')
    detail=files.merge(info[['source_file','info']],on='source_file',validate='one_to_one')
    detail['info_sha256']=detail['info'].map(lambda p:sha(ROOT/p))
    save(detail,'affected_evidence.csv')
    local=files[['date','participant','task','phase','fraction','filtered_relative','filtered_link']].copy()
    local['fraction']=(local.fraction*100).round().astype(int)
    local.columns=['Date','Recorded label','Task','Phase','Flagged windows (%)','SD ratio','Median r']
    (PRIVATE/'F3_dates.html').write_text("""<!doctype html><meta charset=utf-8><title>Private F3 evidence</title>
    <style>body{font:16px/1.5 system-ui;color:#17384c;max-width:940px;margin:2em auto}td,th{padding:6px 12px;border-bottom:1px solid #bcc}img{width:100%}</style>
    <h1>F3 evidence · Internal only</h1><p>December 13 review of the December 11 snapshot. Share only the aggregate technical note externally after review. The six files span five label-dates. Flags use complete 10-second windows.</p>"""+
    local.round(3).to_html(index=False,border=0)+"""<p>Look up affected_evidence.csv for original EEG and sidecar hashes. Compare the exact-label calendar dates below with the operator reference and save history. Times come from filenames, with time zone unverified. Do not infer wiring from these tables.</p>"""+
    v[v.opposed][['date','participant','checks','flagged']].sort_values('date').to_html(index=False,border=0)+
    '<img src="../../analysis/final_review/F3.png" alt="Aggregate correlation and amplitude comparison">',encoding='utf8')
    # No individual waveforms, IDs or dates in the aggregate image.
    fig=plt.figure(figsize=(11.8,6.1),facecolor='white')
    ink='#193b51'
    fig.text(.04,.92,'One lead opposes the other scalp channels',weight='bold',color=ink,fontsize=20)
    fig.text(.04,.86,'Pre/post EEG   •   1–45 Hz   •   same four recorded IDs   •   median correlations in the original reference',color='#506c7d',fontsize=11)
    for i,title in enumerate(['6 unusual files','38 other files']):
        ax=fig.add_axes([.065+.295*i,.275,.237,.46])
        im=ax.imshow(co[i][:6,:6],vmin=-1,vmax=1,cmap='RdBu_r')
        ax.set_xticks(range(6),names[:6])
        ax.set_yticks(range(6),names[:6])
        ax.set_title(title,fontsize=12,color=ink,pad=12,weight='bold')
        ax.tick_params(length=0,labelsize=9,pad=6)
        ax.spines[:].set_visible(False)
    cb=fig.colorbar(im,cax=fig.add_axes([.132,.178,.39,.021]),orientation='horizontal',ticks=[-1,-.5,0,.5,1])
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=9,length=0,pad=4)
    ax=fig.add_axes([.695,.275,.266,.46])
    ax.set_title('How each lead tracks F3',fontsize=12,color=ink,pad=12,weight='bold')
    ax.axvline(0,color='#90a5ad',lw=1)
    ax.axvline(-1,color='#0c7773',lw=1.5,ls='--')
    y=np.arange(7)
    m=slopes[0][:,1:]
    ax.hlines(y,m.min(0),m.max(0),color='#953644',lw=2)
    ax.scatter(np.median(m,axis=0),y,s=48,color='#953644',zorder=4)
    ax.set_yticks(y,names[1:])
    ax.set_xlim(-1.45,1.24)
    ax.set_ylim(6.6,-.6)
    ax.set_xticks([-1,0,1])
    ax.set_xlabel('Slope scaled to F3 = +7',fontsize=10)
    ax.spines[['top','left','right']].set_visible(False)
    ax.tick_params(length=0,pad=6,labelsize=10)
    fig.text(.04,.052,'Right panel   •   Median and range in the six files. A simple eight-channel average would project a single F3 source at −1 on every other lead.',fontsize=9,color=ink)
    fig.savefig(HERE/'F3.png',dpi=160)
    plt.close(fig)
    # Standalone aggregate note. Never embed a native clip, file stem or visit key.
    picture=base64.b64encode((HERE/'F3.png').read_bytes()).decode('ascii')
    note="""<!doctype html><html lang=en><meta charset=utf-8>
    <meta name=viewport content="width=device-width, initial-scale=1">
    <title>Starstim | F3 recording question</title>
    <style>body{font:16px/1.46 system-ui;color:#17364a;max-width:920px;margin:3% auto;padding:0 4%}
    h1{font-size:28px;line-height:1.2}h2{font-size:20px;margin:.9em 0 .25em}
    p{margin:.35em 0}small{color:#426376}img{display:block;width:100%}
    @media print{body{font-size:10pt}h1{font-size:16pt}h2{font-size:12pt}img{width:88%}}</style>
    <small>BlueSky · Technical review dated December 13, 2026 · Aggregate EEG diagnostics</small>
    <h1>What could produce a seven-to-one F3 pattern in exported EEG?</h1>
    <p>In six of 234 readable pre/post recordings, F3 has a median 6.98 times the SD of five other scalp leads and a median correlation of −0.975 with them. The other five move together. This appears after identical 1–45 Hz filtering in the exported reference, before any offline reference subtraction. Each of the four affected recorded IDs has other files without the same pattern.</p>
    <img src="data:image/png;base64,"""+picture+"""" alt="F3 correlations and regression slopes">
    <p>A single large component projected through an eight-lead mean can mimic the scalp pattern. The cheek varies, and the eight exported signals do not sum to zero. Simple inversion alone did not reproduce both features in simulations. A hardware cause has not been established.</p>
    <h2>Recording and check history</h2>
    <p>F3 was listed first, the reference-filter field read OFF and the eighth input was labeled EXT on these files. The operator reports a cheek electrode and separate ear leads. Channel-1 checks reached 150000 on four of the five affected ID-dates. The waveform and recorded sentinel values disappear after November 18 despite continued exports. The cutoff is retrospective. We cannot link an individual check to a specific recording segment.</p>
    <h2>Questions for Neuroelectrics</h2>
    <ol><li>Which common-reference or channel operations occur before export with the reference filter OFF? How do the separate ear connections and eighth input enter those operations?</li>
    <li>Could one atypical input produce these relative gains on the scalp channels? Which native diagnostic records would distinguish reference coupling, contact, saturation or another export transformation?</li>
    <li>What does 150000 encode in standalone and continuous logs? Are failed checks and retries stored automatically, and can the export omit them?</li></ol>
    <small>Observational review only. No participant files, protocol changes or device-readiness determination.</small></html>"""
    (PRIVATE/'F3_for_review.html').write_text(note,encoding='utf8')


if __name__=='__main__': main()
