"""Read back saved trace IDs. Send only the public glassware example for re-evaluation."""
import json, argparse, datetime
from pathlib import Path
from v2 import observe
from specproof.data import read
p=argparse.ArgumentParser()
p.add_argument('--keys',type=Path)
p.add_argument('--out',type=Path,required=True)
args=p.parse_args()
if args.out.exists():raise SystemExit('Choose a new output filename.')
observe.ROOT=Path('trust/state/validation')
observe.ROOT.mkdir(parents=True,exist_ok=True)
r=Path('v2/reports')
monitor=observe.Monitor(True,args.keys)
def get(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def item(path):return next(x for x in read(path) if str(x['id'])=='10576019')
try:
    saved={k:get(r/(k+'.json'))['trace'] for k in ['original-recheck']+[s+'.'+t for s in ('natural','challenge','retrospective') for t in ('fi','predictions.run')]}
    saved['production-smoke']=get('trust/docs/production-smoke.json')['run']['trace']
    source=item(Path('data/offers.jsonl'))
    tests={'v1':item(Path('results/decisions.jsonl'))['predictions']['specproof'],
           'v2':item(r/'retrospective.predictions.jsonl')['decision']['values']}
    with monitor.span('submission_recheck') as span:
        trace=f'{span.get_span_context().trace_id:032x}'
        scores={key:monitor.grounding(source,v) for key,v in tests.items()}
    receipt=monitor.confirm(trace)
    results={key:dict(trace=val,receipt=observe.receipt(val)) for key,val in saved.items()}
    data=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),product=source['id'],trace=trace,receipt=receipt,groundedness=scores,previous=results)
    args.out.write_text(json.dumps(data,indent=2),encoding='utf8')
    print(data)
finally:monitor.close()
