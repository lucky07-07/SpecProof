"""Make an offline, inspectable sponsor evidence page from confirmed records."""
from pathlib import Path
import json,html,datetime
def get(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def date(t):return datetime.datetime.fromisoformat(t)
def esc(x):return html.escape(str(x))
trace=get('submission/evidence/trace.json')
grades=get('submission/evidence/hosted.json')
audit=get('trust/docs/production-smoke.json')
assert trace['trace']==audit['run']['trace']
steps=''
for s in trace['spans']:
    duration=(date(s['end_time'])-date(s['start_time'])).total_seconds()
    steps+=f'<tr><td style="padding-left:{s["level"]*24}px">{esc(s["name"])}</td><td>{esc(s["start_time"][11:23])}</td><td>{duration:.3f} s</td></tr>'
results=''
for name,grade in grades['groundedness'].items():
    results+=f'<article><strong>SpecProof {esc(name[1:])} &nbsp; {esc(grade.get("score",grade["status"]))} / 1</strong><p>{esc(grade.get("reason","No reason returned."))}</p></article>'
page=f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SpecProof | Future AGI evidence</title><style>
*{{box-sizing:border-box}}body{{font:20px/1.42 "Segoe UI",sans-serif;color:#11332e;margin:0 auto;padding:36px 53px;max-width:1480px}}
main{{display:grid;grid-template-columns:1fr 1fr;gap:68px}}h1{{font-size:40px;margin:0}}h2{{font-size:29px;margin:24px 0 5px}}
p{{margin:9px 0}}strong{{font-size:23px;color:#096345}}article:first-of-type strong{{color:#a23729}}
article{{padding:18px 0 10px;border-top:1px solid #c2d3d0}}table{{width:100%;border-collapse:collapse;font-size:19px}}td,th{{padding:9px 0;text-align:left;border-bottom:1px solid #dae4e1}}
td:last-child,th:last-child{{text-align:right}}code{{font-size:20px;color:#0b654f;overflow-wrap:anywhere}}small{{display:block;font-size:17px;color:#445d56;margin:8px 0 22px}}a{{color:#0e6756}}@media(max-width:920px){{main{{display:block}}body{{padding:18px}}td{{font-size:14px}}}}
</style><h1>Future AGI evidence for the rocks glass</h1><p>SpecProof audit view · Saved API responses for product {grades["product"]} · Times in UTC</p>
<main><section><h2>Omega workflow trace</h2><code>{esc(trace['trace'])}</code><small>Retrieved from {esc(trace['service'])} on {trace['checked'][:10]}</small>
<table><thead><tr><th>Span</th><th>Start</th><th>Duration</th></tr></thead><tbody>{steps}</tbody></table>
<p>Omega restarted at staging. The ledger recorded {audit['run']['duplicates']} duplicate rows.</p></section>
<section><h2>Turing Flash grounding check</h2><code>{esc(grades['trace'])}</code><small>Separate recheck · {esc(grades['receipt'])} · {grades['utc'][:10]}</small>{results}
<small>The evaluator scores claims present in each output. A passing score cannot establish completeness.</small></section></main>
<p><a href="evidence/trace.json">Trace data</a> &nbsp; <a href="evidence/hosted.json">Hosted grades</a> &nbsp; <a href="../trust/docs/production-smoke.json">Run journal</a></p></html>"""
Path('submission/PROOF.html').write_text(page,encoding='utf8')
