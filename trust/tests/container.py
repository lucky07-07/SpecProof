"""Pipe this file into the container as the documented smoke test."""
import json,os,secrets,time,urllib.request,urllib.error,subprocess,sys
from pathlib import Path
if os.name!='posix':raise RuntimeError('Run this smoke test inside the Linux image.')
assert os.getuid()!=0
assert not Path('trust/state').exists() and not Path('runs').exists()
key=secrets.token_urlsafe(36)
os.environ['SPECPROOF_API_KEY']=key
def call(path,post=None,auth=True):
    headers={'Idempotency-Key':'container-sample','Content-Type':'application/json'}
    if auth:headers['Authorization']='Bearer '+key
    url='http://127.0.0.1:8812'+path
    return json.load(urllib.request.urlopen(urllib.request.Request(url,headers=headers,
        data=None if post is None else json.dumps(post).encode()),timeout=20))
proc=subprocess.Popen([sys.executable,'-m','trust.server','--host','0.0.0.0'])
try:
    for i in range(60):
        if proc.poll() is not None:raise RuntimeError("Process exited")
        try:
            if call('/readyz',auth=False)['ok']:break
        except urllib.error.URLError:time.sleep(.5)
    else:raise TimeoutError('readiness')
    try:call('/api/runs',auth=False)
    except urllib.error.HTTPError as e:assert e.code==401
    else:raise RuntimeError('Access control failed')
    assert len(call('/api/runs/natural/claims')['products'])==112
    guide=call('/api/guide')
    assert guide['mode']=='recorded' and len(guide['receipts'])==3
    assert call('/api/transfer')['verified']==60
    doc={'id':'test','input_title':'Elm - Ink Cartridge 2-Pack - Cyan','input_description':'Retail quantity: 8 units. Yields 2,100 pages.',
         'fields':['Color(s)','Pack Quantity','Page Yield'],'claims':{'Color(s)':'Black'}}
    body={'name':'Isolated container test','rows':[doc],'interrupt_after_stage':True}
    job=call('/api/runs',body)['id']
    assert call('/api/runs',body)['created'] is False
    url='/api/runs/'+job
    for i in range(180):
        r=call(url)
        if r['state'] in ('done','error'):break
        time.sleep(1)
    assert r['state']=='done',r
    assert r['count']==1 and r['duplicates']==0 and any(x['step']=='resume' for x in r['events'])
    values=call(url+'/outputs')['products'][0]['values']
    assert values['Color(s)']=='Cyan' and values['Pack Quantity'] is None
    assert call(url+'/catalog')['held']==['test']
    try:call(url+'/feed')
    except urllib.error.HTTPError as e:assert e.code==409
    else:raise RuntimeError('Conflicting row was exported')
    audit=call(url+'/audit')
    assert len(audit['products'][0]['journal'])==3
    print('Container smoke passed',job,values,flush=True)
finally:
    proc.terminate()
    proc.wait(timeout=30)
