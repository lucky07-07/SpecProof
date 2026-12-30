"""Operator-only rehearsal with constructed data. No credentials are exported."""
import argparse,hashlib,json,time
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--port',type=int,default=8817)
    cli.add_argument('--home',type=Path,default=Path('trust/state/operations'))
    cli.add_argument('--fresh',action='store_true',help='Run a new synthetic hosted control and save privately under the state directory')
    args=cli.parse_args()
    salt=str(time.time_ns()).encode() if args.fresh else b''
    key=(args.home/'api.key').read_text().strip()
    def call(path,body=None):
        data=json.dumps(body).encode() if body is not None else None
        request=Request(f'http://127.0.0.1:{args.port}/api/'+path,data,headers={
            'Authorization':'Bearer '+key,'Content-Type':'application/json','Idempotency-Key':'proof-'+hashlib.sha256(salt+(data or b'')).hexdigest()[:28]})
        return json.load(urlopen(request,timeout=90))
    document={'id':'supplier-review','category':'Office Products','input_title':'Brindle - Ink Cartridge 2-Pack - Cyan',
        'input_description':'Yields up to 1,240 pages. Compatible with printer NS-920.',
        'fields':['Color(s)','Pack Quantity','Page Yield'],'claims':{'Color(s)':'Black','Pack Quantity':'2-Pack','Page Yield':'920'}}
    payload=dict(name='Catalog QA · constructed control',hosted=True,interrupt_after_stage=True,rows=[document])
    job=call('runs',payload)['id']
    route='runs/'+job
    print(job,flush=True)
    last=''
    for _ in range(600):
        status=call(route)
        state=status['state']
        item=status['events'][-1]['detail']
        if item!=last:print(state,item,flush=True);last=item
        if state=='done':break
        if state=='error':raise RuntimeError(status.get('failure'))
        time.sleep(2)
    else:raise TimeoutError(job)
    audit=call(route+'/audit')
    cat=call(route+'/catalog')
    p=audit['products'][0]
    control={k:p['review'][k] for k in ['preflight','postflight','regression','before_grounding','checks']}
    data=dict(source='Constructed ink cartridge',job=job,trace=status['trace'],receipt=status['receipt'],
        events=status['events'],review=control,after=p['assessments'],commits=sum(j['kind']=='commit' for j in p['journal']),
        duplicates=status['duplicates'],catalog=cat)
    print(status['receipt'],control['preflight'],control['postflight'],control['before_grounding'],p['assessments']['grounding'],flush=True)
    assert not cat['published'] and data['duplicates']==0 and data['commits']==1
    assert {'interrupted','resume','complete'}<={i['step'] for i in data['events']}
    assert [control[k]['score'] for k in ('preflight','regression','postflight')]==[0,1,1]
    destination=(args.home/(job+'.json')) if args.fresh else Path('submission/evidence/correction.json')
    destination.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
    assert status['receipt']=='confirmed'
    assert control['before_grounding'].get('score')==0 and p['assessments']['grounding'].get('score')==1
    assert len(cat['ready'])==1
if __name__=='__main__':main()
