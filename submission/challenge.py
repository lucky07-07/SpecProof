"""Interrupt a newly generated local batch using the operator API. Run on disposable state."""
import argparse, json, urllib.request, uuid, time, random
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--home',type=Path,required=True)
p.add_argument('--port',type=int,default=8815)
p.add_argument('--phase',choices=['start','extract'],default='extract')
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
if a.out.exists():raise SystemExit('Choose a new log path.')
base='http://127.0.0.1:'+str(a.port)
key=(a.home/'api.key').read_text().strip()
nonce=uuid.uuid4().hex
def api(path,body=None):
    h={'Authorization':'Bearer '+key,'Content-Type':'application/json','Idempotency-Key':nonce}
    q=urllib.request.Request(base+'/api/runs'+path,data=json.dumps(body).encode() if body is not None else None,headers=h)
    return json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q,timeout=30))
rng=random.SystemRandom()
items=[]
for i in range(12):
    count=rng.choice([2,3,4,6])
    shade=rng.choice(['Magenta','Yellow','Cyan','Black'])
    pages=rng.randint(340,990)
    items.append(dict(id=nonce[:8]+'-'+str(i),input_title=f'Marlin - Toner {count}-Pack - {shade}',
        input_description=f'Yields up to {pages} pages. Compatible with RX-{rng.randrange(2000,9999)}.',
        fields=['Page Yield','Color(s)','Pack Quantity'],claims={'Page Yield':'15400','Color(s)':'Green'}))
body=dict(name='Manual interruption challenge',rows=items)
job='/'+api('',body)['id']
assert '/'+api('',body)['id']==job
interrupted=False
for _ in range(420):
    run=api(job)
    if run['state'] in ('done','error'):break
    if not interrupted and any(s['step']==a.phase for s in run['events']):
        api(job+'/interrupt',{})
        interrupted=True
    time.sleep(.32 if interrupted else .085)
assert interrupted and run['state']=='done' and run['duplicates']==0,run['state']
audit=api(job+'/audit')
assert len(audit['products'])==len(items)
for row in audit['products']:
    assert [e['kind'] for e in row['journal']]==['plan','decide','commit']
    assert row['assessments']['readback']['score']==1
steps=[x['step'] for x in run['events']]
assert 'interrupted' in steps and 'retry' in steps,steps
if a.phase=='extract':assert 'resume' in steps,steps
else:assert 'resume' in steps or steps.count('start')==2,steps
report=dict(run=run,products=[dict(id=r['id'],title=r['title'],description=r['source']['input_description'],
    output={c['field']:c['value'] for c in r['fields']},journal=r['journal'],readback=r['assessments']['readback']['score']) for r in audit['products']])
a.out.write_text(json.dumps(report,indent=2),encoding='utf8')
print(job,len(items),run['duplicates'],steps)
