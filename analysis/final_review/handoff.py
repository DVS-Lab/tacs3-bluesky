"""Condense the priority-one register into restricted, dated retrievals."""
from context import *
from html import escape
from functools import lru_cache
import re

STYLE="""<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1">
<title>BlueSky | Restricted review</title>
<style>body{max-width:1050px;margin:3em auto;padding:0 3%;font:16px/1.5 system-ui;color:#193445}
h1,h2{line-height:1.2}h2{margin-top:2em}article{padding:6px 20px 20px;margin:15px 0;border-left:4px solid #16796b;background:#f2f6f7;break-inside:avoid}
summary{cursor:pointer;color:#145880}summary:hover{text-decoration:underline}
code{font-size:12px;overflow-wrap:anywhere}p{margin:.5em 0}a{color:#095878}small{color:#426170}
@media print {details{display:none}}</style>"""

@lru_cache(None)
def original(path):
    file=(ROOT/path).resolve()
    if not file.is_relative_to(ROOT) or not file.is_file(): raise ValueError('Review source path')
    return sha(file)


def slot(row):
    return row.task.upper()+' '+str(int(row.run))


def render(g,record,device):
    issues=[];facts=[];requests=[];owners=set(); impact=set()
    def get(category):return g[g.category.eq(category)]
    def add(name,fact,request,owner,domain):
        issues.append(name)
        facts.append(fact)
        requests.append(owner+' — '+request)
        owners.update(owner.split(' + '))
        impact.update(domain)
    def slots(rows):return ', '.join(sorted({slot(z) for z in rows.itertuples()}))
    repeat=get('Repeated nominal visit')
    if len(repeat):
        add('One visit number on two dates','Both dates held. '+repeat.trigger.iloc[0]+'.',
            'Identify the index date and the disposition of the other attempt from the original visit log.',
            'Ryan + Avi',['behavior','EEG','assignment'])
    gap=get('Short interval')
    if len(gap):
        add('Short interval',gap.trigger.iloc[0]+'. No automatic exclusion.',
            'Record the scheduling deviation or source date correction. No repeat date calculation.',
            'Ryan',['documentation','SST spacing sensitivity'])
    candidates=get('Time candidate')
    if len(candidates):
        add('Time overlap with another label or run',' / '.join(candidates.trigger)+'. No relabeling.',
            'Supply the dated run-order sheet linking the file stems to their original slots.','Ryan + Jacob',
            ['behavior','EEG linkage','delivery'])
    missing=get('Missing run evidence')
    if len(missing):
        add('Unusable or absent run evidence',' '.join(slot(z)+' — '+z.finding.split('. No reassignment')[0]+'.'
            for z in missing.itertuples()),'For '+slots(missing)+', supply the original complete export if one exists, or mark uncollected, aborted or unavailable.','Ryan + Avi',
            ['behavior','delivery'])
    extra=get('Extra numbered recording')
    if len(extra):
        partial=extra.computed_status.eq('PARTIAL').sum()
        add('Multiple device files','%s. A unique overlap exists for %d of %d slots. '%(slots(extra),partial,len(extra))+
            ('Both parts overlap for the remaining slot.' if partial<len(extra) else 'The timing match is already recorded.'),
            'Confirm interrupted and completed attempts in the run log. No rescoring.','Avi',['EEG linkage','delivery'])
    mismatch=get('NIC vs XML')
    if len(mismatch):
        n=device.earlier_extended.notna().sum()
        add('Device and saved protocol differ',slots(mismatch)+'. '+str(n)+' of '+str(len(mismatch))+
            ' differences have an earlier compatible version. Fields include '+', '.join(sorted(set('+'.join(mismatch.trigger.str.split(' → ').str[-1]).split('+'))))+'.',
            'Link the actual loaded XML hash or contemporaneous protocol copy to the shared build log.','Avi + Jacob',['delivery'])
    opposed=get('Opposed F3 signal')
    if len(opposed):
        add('Opposite F3 waveform',str(len(opposed))+' recordings met the spatial screen. Keep original polarity.',
            'Link any dated reference, contact or cable exception to the shared F3 timeline.','Avi + Jacob',['EEG sensitivity'])
    if len(get('Execution records')):
        facts.append(f"{int(record.numbers)} numbered device files, {int(record.blocks)} with settings. Delivery unverified.")
        impact.add('delivery')
    return dict(issue=' · '.join(issues),known=' '.join(facts),needed=' | '.join(requests),
                reviewers=', '.join(sorted(owners)),affects=', '.join(sorted(impact)))


def main():
    verify()
    tracker=prev('tracker.csv')
    t=tracker[tracker.priority==1].copy()
    assert len(t)==115 and t.case_id.is_unique
    q=prev('retrieval_queue.csv')
    assert q.priority.eq(1).sum()==18 and not q.duplicated(VISIT).any()
    t=t.merge(q[VISIT+['priority','numbers','blocks']].rename(columns={'priority':'tier'}),on=VISIT,
              how='left',validate='many_to_one')
    device=prev('delivery_crosscheck.csv')
    ordered=t[t.tier.eq(1)|t.category.eq('Missing run evidence')].drop_duplicates(VISIT).sort_values(['tier','collection_date'])
    assert len(ordered)==21
    cards=[]; evidence=[]; mapping=[]
    html=STYLE+"""<h1>BlueSky · Resolve one visit at a time</h1>
    <b>Restricted team copy · December 13, 2026 · Data through December 11</b>
    <p>Start with the 18 dated folders below. Three additional folders have five missing-run entries. Do not send this file to the manufacturer or add it to Git. The 115 priority entries are reconciled once each in case_map.csv. Open a card’s evidence for original paths and SHA-256 hashes verified locally. No need to recompute file matches.</p>
    <h2>Collect once for the whole study</h2>
    <p><b>Ryan</b> — Obtain the approved coded ID crosswalk and original period roster from the custodian. Resolve the three unprefixed labels listed below. Document whether an absent upload means never collected, interrupted, withheld or lost. Preserve both recorded labels and every attempt.</p>
    <p><b>Avi</b> — Export the original attempt and interruption log for all 50 dated visits, the native NIC execution timeline and independent delivered-current evidence where available. Include actual start/end times with clock basis. Identify the executable and loaded protocol by file hash and deployment range once per workstation change. Record unknowns as unknown.</p>
    <p><b>Jacob</b> — Match those versions to repository history once. Review NIC export settings and counter semantics with Neuroelectrics. Document reference wiring, cable changes and any change to save/retry practice around November 18. Use the separate F3 note. Verify execution evidence independently before marking a run verified.</p>
    <p><b>Interpretation</b> — The shared execution request covers the 32 dated visits outside the first 18 as well. No positive sample evidence does not establish that nothing ran. Preserve assigned outcomes separately. Scheduling exceptions need documentation. File mismatches alone cannot exclude behavior or identify treatment.</p>
    <p>Record a coded source, reviewer, date and decision in the existing restricted case_updates.csv process. Leave source files untouched. See the <a href="../followup/tracker.html">original evidence register</a> for other priorities.</p>"""
    def match(frame,row):
        return frame[np.logical_and.reduce([frame[k].eq(row[k]) for k in VISIT])]
    def refs(g,bundle):
        lines={}
        for r in g.itertuples():
            mapping.append(dict(case_id=r.case_id,bundle=bundle,category=r.category,status=r.status))
            for line in r.evidence.splitlines():
                path,h=re.fullmatch(r'(.+) \[([0-9a-f]{64})\]',line).groups()
                if original(path)!=h:raise ValueError('Source hash changed. Reconcile before retrieval.')
                lines[path]=h
                evidence.append(dict(bundle=bundle,case_id=r.case_id,source_file=path,sha256=h))
        return '<details><summary>Evidence · '+str(len(lines))+' files</summary>'+''.join(
            '<p><code>'+escape(path)+'<br>'+h+'</code></p>' for path,h in sorted(lines.items()))+'</details>'
    for i,(_,record) in enumerate(ordered.iterrows()):
        bundle='V%02d'%(i+1)
        if i==0:html+='<h2>First 18 folders</h2>'
        if i==18:html+='<h2>Three additional folders with missing run evidence</h2>'
        g=match(t,record)
        if i>=18:g=g[g.category.eq('Missing run evidence')]
        card=render(g,record,match(device,record))
        cards.append(dict(bundle=bundle,**record[VISIT].to_dict(),**card))
        html+=f"<article><h3>{bundle} · {escape(record.participant)} · visit {record.session} · {record.collection_date}</h3>"
        html+='<b>'+escape(card['issue'])+'</b><p>'+escape(card['known'])+'</p>'
        for ask in card['needed'].split(' | '):html+='<p>'+escape(ask)+'</p>'
        html+='<p><small>Review scope · '+escape(card['affects'])+'</small></p>'+refs(g,bundle)+'</article>'
    html+='<h2>Shared evidence</h2>'
    for name,g in t[t.category.eq('Alias candidate')].groupby('participant'):
        html+='<p>Ryan — confirm or keep separate '+escape(name)+' and G'+escape(name)+'. A shared suffix is insufficient.</p>'+refs(g,'identity_'+name)
    html+='<p>Remaining session execution sources for bulk matching</p>'+refs(t[t.category.eq('Execution records')&~t.tier.eq(1)],'execution')
    m=pd.DataFrame(mapping)
    assert len(cards)==21 and len(m)==len(t) and set(m.case_id)==set(t.case_id)
    save(m,'case_map.csv')
    save(pd.DataFrame(cards),'visits_review.csv')
    save(pd.DataFrame(evidence),'source_evidence.csv')
    (PRIVATE/'handoff.html').write_text(html+'</html>',encoding='utf8')
    print(len(cards),len(m),original.cache_info().currsize)


if __name__=='__main__':main()
