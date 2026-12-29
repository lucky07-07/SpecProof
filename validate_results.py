"""Independent counts and provenance checks, without importing inference or scoring code."""
import json,sqlite3,hashlib,statistics
from pathlib import Path
from collections import Counter
base=Path(__file__).parent
result=base/'results'
def load(path):return json.loads(path.read_text())
def records(path):return [json.loads(s) for s in path.read_text(encoding='utf8').splitlines()]
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def normalize(text):return ' '.join(text.casefold().split())
summary=load(result/'summary.json')
state=load(result/'frozen.json')
test={r['id']:r for r in records(base/'data'/'test.jsonl')}
run=records(result/'decisions.jsonl')
inference=records(result/'inference.jsonl')
local=records(result/'fi-local.jsonl')
assert len(run)==len(test)==len(inference)==len(local)==354
for rs in (run,inference,local):assert set(r['id'] for r in rs)==set(test)
assert digest(run)==state['predictions'] and digest(inference)==state['drafts_and_reviews']
for name,key in state.items():
    if name in ('predictions','drafts_and_reviews'):continue
    path=base/name.replace(chr(92),'/')
    if path.name=='workflow.py' and (result/'workflow.as-run.txt').exists():path=result/'workflow.as-run.txt'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==key,name
correct={}
for method,stats in summary['methods'].items():
    hits=set()
    extra=set()
    skipped=set()
    total=0
    for row in run:
        t=test[row['id']]['target_scores']
        pred=row['predictions'][method]
        assert set(t)==set(pred)
        for field,value in pred.items():
            pair=row['id'],field
            total+=1
            if 'n/a' in t[field]:
                if value:extra.add(pair)
            elif not value:skipped.add(pair)
            elif any(normalize(value)==normalize(opt) for opt in t[field]):hits.add(pair)
    assert total==5465
    assert (len(hits),len(extra),len(skipped))==(stats['match'],stats['unsupported'],stats['missed'])
    correct[method]=hits
for m,c in correct.items():
    if m!='specproof':
        assert len(c-correct['specproof'])==summary['methods'][m]['paired']['lost']
        assert len(correct['specproof']-c)==summary['methods'][m]['paired']['gained']
quotes=0
for row in run:
    assert row['assessment']['readback']['score']==1
    for field in row['records']:
        if field['value']:
            ev=field['evidence']
            assert test[row['id']][ev['source']][ev['start']:ev['end']]==field['value']
            quotes+=1
assert sum(r.get('score')==1 for r in local)==354-summary['methods']['specproof']['products_with_additions']
dbpath=base/'runs'/'benchmark.sqlite'
if dbpath.exists():
    with sqlite3.connect(dbpath) as db:
        entries=db.execute('SELECT id,fields FROM staged WHERE job=?',(summary['job']['id'],)).fetchall()
        assert len(entries)==354
        payload={int(k):json.loads(v) for k,v in entries}
        assert all(payload[r['id']]==r['predictions']['specproof'] for r in run)
print('Checked 354 products, 5465 fields per method,',quotes,'source quotes, paired losses, and FI records.')
