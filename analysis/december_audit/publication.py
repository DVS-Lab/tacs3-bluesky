"""Render a GitHub-readable audit and self-contained private HTML using aggregate data only."""
from html import escape
import re
import base64
from common import HERE, OUT
PUBLIC=HERE/'results'


def html(md):
    items=[]
    def inline(s):
        s=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',escape(s))
        s=re.sub(r'\x60([^\x60]+)\x60',r'<code>\1</code>',s)
        return re.sub(r'\[([^]]+)\]\(([^)]+)\)',r'<a href="\2">\1</a>',s)
    for block in md.strip().split('\n\n'):
        block=block.strip()
        if not block: continue
        if block.startswith('#'):
            tag='h'+str(len(block)-len(block.lstrip('#')))
            title=block.lstrip('# ')
            link=title.lower().split()[0]
            items.append(f'<{tag} id="{link}">{inline(title)}</{tag}>')
        elif block.startswith('!['):
            label,path=block[2:-1].split('](')
            items.append(f'<img src="{escape(path)}" alt="{escape(label)}">')
        elif block.startswith('|'):
            lines=block.splitlines()
            body=[]
            for i,line in enumerate(lines):
                if i==1: continue
                cell='td' if i else 'th'
                body.append('<tr>'+''.join(f'<{cell}>{inline(x.strip())}</{cell}>' for x in line.strip('|').split('|'))+'</tr>')
            items.append('<div><table>'+''.join(body)+'</table></div>')
        else:
            items.append('<p>'+inline(block)+'</p>')
    return """<!doctype html><html lang="en"><meta charset="utf-8"><title>BlueSky | December scientific audit</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{font:17px/1.56 system-ui,sans-serif;max-width:1010px;color:#1a3047;margin:3em auto;padding:0 5%}
h1,h2,h3{line-height:1.2}h1{font-size:2.3em}h2{margin-top:2em;color:#006b68;border-top:2px solid #adc7cc;padding-top:1em}
h3{margin-top:1.6em}a{color:#006666}div{overflow:auto}table{border-collapse:collapse;width:100%;font-size:.89em}
td,th{padding:8px 10px;vertical-align:top;text-align:left;border-bottom:1px solid #dae4eb}th{background:#eaf1f5}
img{width:100%;margin-top:1em}code{font-size:.88em;overflow-wrap:anywhere}p{max-width:90ch}
@media print{body{font-size:10pt;margin:0}h2{break-before:page}img,tr,h3{break-inside:avoid}h3{break-after:avoid}}</style>
<body><nav>""" + ' · '.join(f'<a href="#{t.lower()}">{t}</a>' for t in ['Coverage','Behavior','Learning','EEG','Frequencies','Waveforms','Delivery','Registration','Handoff'])+'</nav>'+ '\n'.join(items)+'</body></html>'


def table(headers,rows):
    line=lambda row:'| '+' | '.join(map(str,row))+' |'
    return '\n'.join([line(headers),line(['---']*len(headers))]+[line(r) for r in rows])


def publish(f):
    def stats(m):
        rows=[]
        for key,title in m:
            r=f.loc[key]
            scale=100 if r.unit=='fraction' else 1
            u='%' if scale==100 else r.unit
            fmt=lambda x:format(x*scale,'.1f' if scale==100 else '.2f')
            rows.append([title, int(r.n_labels),int(r.observations),fmt(r.estimate),f'{fmt(r.lower)} to {fmt(r.upper)}',u])
        return table(['Measure','IDs','Rows','Mean or effect','95% interval','Unit'],rows)
    content=['# BlueSky scientific audit · December 2026',
        'DVS Lab · Data through December 11 · Blinded, offline analysis · Main commit 8d9cfdd506',
        '**Decision**  Continue the behavioral study and verify delivery before estimating treatment effects. The data support task engagement and group-level neural responses. They do not yet support a precise individual stimulation frequency, a claim of efficacy or learning-rate asymmetry.',
        '[Numerical ledger](ledger.csv) · [Reproduction guide](../README.md)']
    for path in sorted(HERE.glob('section_*.md')):
        for block in path.read_text().split('\n\n'):
            if block.startswith('@stats'):
                content.append(stats([line.split(' ',1) for line in block.splitlines()[1:] if line]))
            elif block.startswith('@registration'):
                d=load_section()
                content.append(table(d[0],d[1:]))
            elif block.strip():
                content.append(block.strip())
    md='\n\n'.join(content)+'\n'
    (PUBLIC/'README.md').write_text(md)
    h=html(md)
    (PUBLIC/'index.html').write_text(h)
    for p in PUBLIC.glob('*.png'):
        h=h.replace('src="'+p.name+'"','src="data:image/png;base64,'+base64.b64encode(p.read_bytes()).decode()+'"')
    for name in ['ledger.csv','preregistration.csv','../README.md']:
        h=h.replace('href="'+name+'"','href="'+(PUBLIC/name).resolve().as_uri()+'"')
    (OUT/'scientific_audit.html').write_text(h)


def load_section():
    import csv
    with open(HERE/'registration.tsv') as stream: rows=list(csv.reader(stream,delimiter='\t'))
    with open(PUBLIC/'preregistration.csv','w',newline='') as out:
        csv.writer(out,lineterminator='\n').writerows(rows)
    return rows
