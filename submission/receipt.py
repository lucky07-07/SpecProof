"""Capture a narrowly allowlisted view of one hosted trace for offline review."""
import datetime as dt, json, argparse
from pathlib import Path
from http.client import HTTPSConnection
from v2.observe import credentials,HOST
import os
parser=argparse.ArgumentParser()
parser.add_argument('--keys',type=Path)
parser.add_argument('--out',type=Path,required=True)
a=parser.parse_args()
credentials(a.keys)
trace=json.loads(Path('trust/docs/production-smoke.json').read_text())['run']['trace']
client=HTTPSConnection(HOST,timeout=30)
client.request('GET','/tracer/trace/'+trace+'/',headers={'X-Api-Key':os.environ['FI_API_KEY'],'X-Secret-Key':os.environ['FI_SECRET_KEY'],'Accept':'application/json'})
res=client.getresponse()
assert res.status==200
body=json.load(res)['result']
assert trace in [str(body['trace'].get(k,'')).replace('-','') for k in ('trace_id','id','traceId')]
spans=[]
def visit(items,depth=0):
    for item in items:
        s=item['observation_span']
        name=s.get('name') or s.get('span_name')
        if not name:raise ValueError(list(s))
        spans.append(dict(level=depth,name=name,**{k:s[k] for k in ('start_time','end_time','span_id','duration','status_code') if k in s and type(s[k]) in (float,int,str)}))
        visit(item.get('children') or [],depth+1)
visit(body['observation_spans'])
print(len(spans),spans[:2])
with a.out.open('x',encoding='utf8') as f:json.dump(dict(trace=trace,service=HOST,checked=dt.datetime.now(dt.timezone.utc).isoformat(),spans=spans),f,indent=2)
