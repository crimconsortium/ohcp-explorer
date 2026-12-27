"""The PDF copy of a transcript, made from its Markdown file and never edited by hand.

This is the dataset's own PDF maker (pdfs.py, 2026-12-01), kept as it was so new PDFs look like the existing ones.
Needs: pip install -e ".[follow]"
"""
import datetime
import html
import os
import re

import markdown
import yaml
from weasyprint import CSS, HTML

REPO = "https://github.com/crimconsortium/criminologystories"

CSS_TXT = """
@page { size: Letter; margin: 0.9in 0.9in 0.85in 0.9in;
  @bottom-left { content: string(name) " · Oral History of Criminology Project"; font: 8pt 'Noto Sans'; color: #666; }
  @bottom-right { content: "Page " counter(page) " of " counter(pages); font: 8pt 'Noto Sans'; color: #666; } }
@page :first { @bottom-left { content: none; } }
body { font-family: 'Noto Serif', 'DejaVu Serif', serif; font-size: 10.5pt; line-height: 1.5; color: #111; }
.head { display: flex; gap: 18pt; align-items: flex-start; border-bottom: 1.5pt solid #222; padding-bottom: 12pt; margin-bottom: 14pt; }
.head img { width: 1.25in; height: auto; border-radius: 2pt; }
.kicker { font: 600 8.5pt 'Noto Sans'; letter-spacing: .08em; text-transform: uppercase; color: #8a1c1c; margin: 0 0 4pt; }
h1 { font-family: 'Noto Sans'; font-size: 20pt; line-height: 1.15; margin: 0 0 8pt; string-set: name content(); }
table.meta { font: 8.5pt/1.4 'Noto Sans'; border-collapse: collapse; }
table.meta td { padding: 1pt 8pt 1pt 0; vertical-align: top; }
table.meta td.k { color: #666; white-space: nowrap; }
a { color: #1a4f8b; text-decoration: none; word-break: break-all; }
.kw { font: 9pt/1.4 'Noto Sans'; color: #333; margin: 0 0 12pt; }
.body p { margin: 0 0 7pt; orphans: 2; widows: 2; }
.body h1, .body h2, .body h3 { font-family: 'Noto Sans'; font-size: 12pt; margin: 14pt 0 6pt; string-set: none; }
.body strong { font-family: 'Noto Sans'; font-size: 9.5pt; }
.body sup { font-size: 8pt; vertical-align: baseline; color: #555; }
.body img { max-width: 100%; }
.foot { margin-top: 18pt; border-top: .75pt solid #999; padding-top: 8pt; font: 8pt/1.45 'Noto Sans'; color: #444; }
"""

def esc(s): return html.escape(str(s))


def build(root, slug):
    """Rebuild one PDF from transcripts/<slug>.md. An unchanged transcript gives an identical file."""
    path = f"{root}/transcripts/{slug}.md"
    txt = open(path, encoding='utf-8').read()
    _, fm, body = txt.split('---\n', 2)
    m = yaml.safe_load(fm)
    lines = body.lstrip().split('\n')
    # drop the H1 title, the "Video:" lines and the Keywords line from the body; they go in the header
    kw = ''
    keep = []
    for ln in lines:
        if ln.startswith('# ') and not keep: continue
        if re.match(r'^Video: \[', ln): continue
        if ln.startswith('Keywords:') and not kw: kw = ln[len('Keywords:'):].strip(); continue
        keep.append(ln)
    keep = [re.sub(r'(?<=\S)</sup>\[<sup>', '</sup> [<sup>', ln) for ln in keep]
    body_html = markdown.markdown('\n'.join(keep), extensions=['extra'])
    body_html = body_html.replace('<a href="<', '<a href="').replace('>">', '">')
    recs = m.get('recordings') or []
    rows = []
    for i, r in enumerate(recs, 1):
        lab = f'Recording {i}' if len(recs) > 1 else 'Recording'
        bits = [esc(r.get('caption') or '')]
        if r.get('length'): bits.append(f"length {esc(r['length'])}")
        rows.append(f'<tr><td class="k">{lab}</td><td>{" · ".join(b for b in bits if b)}<br>'
                    f'<a href="{esc(r.get("video_url",""))}">{esc(r.get("video_url",""))}</a></td></tr>')
    words = sum(int(r.get('transcript_words') or 0) for r in recs)
    rows.append(f'<tr><td class="k">Web page</td><td><a href="{esc(m["page_url"])}">{esc(m["page_url"])}</a></td></tr>')
    if words: rows.append(f'<tr><td class="k">Transcript</td><td>{words:,} words</td></tr>')
    por = m.get('portrait')
    img = ''
    if por:
        p = os.path.normpath(os.path.join(os.path.dirname(path), por))
        if os.path.exists(p): img = f'<img src="file://{os.path.abspath(p)}">'
    kicker = 'Oral History of Criminology Project' + (' · Panel' if m.get('type') == 'panel' else ' · Interview')
    doc = f"""<html><head><meta charset="utf-8"><title>{esc(m['name'])} · Oral History of Criminology Project</title>
<meta name="author" content="Oral History of Criminology Project"><meta name="dcterms.created" content="{esc(m.get('archived',''))}"><meta name="dcterms.modified" content="{esc(m.get('archived',''))}"></head><body>
<div class="head">{img}<div><p class="kicker">{kicker}</p><h1>{esc(m['name'])}</h1><table class="meta">{''.join(rows)}</table></div></div>
{f'<p class="kw"><b>Keywords:</b> {esc(kw)}</p>' if kw else ''}
<div class="body">{body_html}</div>
<div class="foot">Transcript and page text © Oral History of Criminology Project, shared under CC BY-NC-SA 4.0
(<a href="https://creativecommons.org/licenses/by-nc-sa/4.0/">creativecommons.org/licenses/by-nc-sa/4.0</a>).
Copied from <a href="{esc(m['page_url'])}">{esc(m['page_url'])}</a> on {esc(m.get('archived',''))}. The website is the official version.
This PDF is generated from <a href="{REPO}/blob/main/transcripts/{slug}.md">transcripts/{slug}.md</a>; to report an error, use the
<a href="{REPO}/issues/new?template=transcript-correction.yml">correction form</a> or email consortium@crimrxiv.com.</div>
</body></html>"""
    out = f'{root}/transcripts/pdf/{slug}.pdf'
    # fixed timestamps so an unchanged transcript rebuilds to an identical PDF
    d = str(m.get('archived') or '2026-12-01')
    os.environ['SOURCE_DATE_EPOCH'] = str(int(datetime.datetime.strptime(d, '%Y-%m-%d').replace(tzinfo=datetime.timezone.utc).timestamp()))
    HTML(string=doc, base_url=os.path.dirname(os.path.abspath(path))).write_pdf(
        out, stylesheets=[CSS(string=CSS_TXT)],
        pdf_identifier=slug.encode(), uncompressed_pdf=False)
    return out
