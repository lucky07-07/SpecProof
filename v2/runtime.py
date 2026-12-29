"""Use the existing Omega protocol and durable checkpoints with v2 tool implementations."""
import argparse,json,time,sys,hashlib,threading
from pathlib import Path
from contextlib import nullcontext
from specproof.workflow import Workflow,enc
from specproof.inference import local,query,MODEL,sha
from specproof.data import ROOT,DATA,read,save
from .ledger import Ledger, finalize
from .consensus import Consensus,verify
from .dataset import ART,WORK,NEW,BASE
from .observe import Monitor
from .reason import arbitrate

def hashes():
    files=[*(BASE/n for n in ('PROTOCOL.md','dataset.py','reference.py','consensus.py','evidence.py','ledger.py','reason.py','runtime.py','observe.py')),
           ART/'calibration.json',ART/'baseline-lock.json',NEW/'calibration.reference.jsonl',
           *(NEW/(s+'.jsonl') for s in ('development','calibration','natural','challenge')),
           *sorted((ROOT/'models').glob('*')),*sorted((ROOT/'specproof').glob('*.py')),ROOT/'specproof/omega.mjs']
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files}

def freeze():
    from datetime import datetime,timezone
    lock=ART/'policy-lock.json'
    if lock.exists():
        if hashes()!=json.loads(lock.read_text())['hashes']:raise ValueError('Frozen implementation differs')
        return
    with lock.open('x') as f:json.dump(dict(utc=datetime.now(timezone.utc).isoformat(),hashes=hashes()),f,indent=2)

class Runner(Workflow):
    def __init__(self,db,monitor,host=None):
        self.store,self.monitor,self.host=db,monitor,host
        self.system=Consensus()
        self.worker=self.current=None
        self.lock=threading.Lock()

    def step(self,job,name,kind):
        store=self.store
        items=store.rows('SELECT * FROM items WHERE job=? ORDER BY rowid',job)
        for i,item in enumerate(items):
            row=json.loads(item['source'])
            key=item['id']
            field={'extract':'draft','review':'review','repair':'decision','verify':'assessment'}.get(name)
            if field and item[field] is not None:continue
            start=time.perf_counter()
            if name=='extract':
                result=self.system.extract(row)
            elif name=='review':
                result=arbitrate(row,json.loads(item['draft']),self.host)
            elif name=='repair':
                plan=json.loads(item['draft'])
                review=json.loads(item['review'])
                result=finalize(row,plan,review['advice'])
                with self.monitor.span('decision',source=sha(row),calls=review['calls'],tokens=review['tokens'],latency=review['ms'],status=review['status']) as span:
                    for rec in result['records']:
                        tx=rec['history'][0]
                        span.add_event('field',attributes={'field':rec['field'],'decision':tx['outcome'],'status':rec['status'],
                            'confidence':rec['confidence'] if rec['confidence'] is not None else -1.,'locked':tx['locked'],
                            'action_hash':sha(rec),'explanation':rec['reason'][:200]})
            elif name=='stage':
                store.commit(job,row,json.loads(item['decision']))
                continue
            elif name=='verify':
                decision=json.loads(item['decision'])
                values=decision['values']
                actual=store.replay(job,row)
                check=self.monitor.equal(actual,values)
                schema={'type':'object','required':row['fields'],'additionalProperties':False,
                    'properties':{k:{'type':['string','null']} for k in row['fields']}}
                shape=self.monitor.score('json_schema',engine='local',output=json.dumps(actual),schema=schema)
                proof=self.monitor.equal(verify(row,decision),True)
                if not all(t.get('score')==1 for t in (check,shape,proof)):
                    store.withdraw(job,key,'Failed read-back, schema or provenance gate')
                    raise ValueError('Verification failed. Revision withdrawn.')
                sample=(kind in ('natural','challenge','live') and i==0) or (kind=='retrospective' and key=='10576019')
                hosted=self.monitor.grounding(row,values) if sample else {'status':'outside_sample'}
                # Sampled external evaluations are reported separately from the source-only metric.
                result=dict(readback=check,schema=shape,evidence=proof,grounding=hosted,
                            escalation=hosted.get('score')==0)
                if result['escalation']:store.event(job,'escalation','Hosted reviewer flagged product '+key+' for manual inspection.')
            else:raise ValueError('Unknown tool')
            result['step_ms']=round(1000*(time.perf_counter()-start),4)
            store.write(f'UPDATE items SET {field}=? WHERE job=? AND id=?',enc(result),job,key)
        return dict(items=len(items),step=name)

def export(db,job,out):
    rows=[]
    for i in db.rows('SELECT * FROM items WHERE job=? ORDER BY rowid',job):
        row=json.loads(i['source'])
        decision=json.loads(i['decision'])
        actual=db.replay(job,row)
        if actual!=decision['values']:raise ValueError('Withdrawn or changed')
        events=db.rows('SELECT kind,at,prev,link FROM journal WHERE job=? AND id=? ORDER BY seq',job,i['id'])
        rows.append(dict(id=row['id'],plan=json.loads(i['draft']),review=json.loads(i['review']),decision=decision,
                    evaluations=json.loads(i['assessment']),journal=events))
    save(out,rows)
    info=db.info(job)
    info['digest']=sha(rows)
    out.with_suffix('.run.json').write_text(json.dumps(info,indent=2))
    return rows

def execute(args):
    WORK.mkdir(exist_ok=True)
    if not args.input:freeze()
    db=Ledger(WORK/'consensus.sqlite')
    mon=Monitor(args.hosted,args.keys)
    try:
        with local(1) if not args.offline else nullcontext(None) as host:
            if host:
                info=next(m for m in query(host,'tags')['models'] if m['name']==MODEL)
                if not args.input:
                    if info['digest']!=json.loads(next((WORK/'raw').glob('*.json')).read_text())['digest']:raise ValueError('Model changed')
                warm=query(host,'generate',dict(model=MODEL,prompt='',stream=False,keep_alive='30m'))
                meta=dict(model=MODEL,digest=info['digest'],warmup_ns=warm.get('total_duration'),version=query(host,'version')['version'])
                if not args.input:(ART/'model.json').write_text(json.dumps(meta,indent=2))
            flow=Runner(db,mon,host)
            if args.input:
                from specproof.server import validate
                docs=validate(dict(rows=json.loads(Path(args.input).read_text(encoding='utf8'))),json.loads((DATA/'fields.json').read_text()))
                jobs=[('live',docs)]
            else:
                jobs=[(s,read(NEW/(s+'.jsonl'))) for s in ['natural','challenge']]
                jobs.append(('retrospective',read(DATA/'offers.jsonl')))
            for kind,rows in jobs:
                out=ART/(kind+'.predictions.jsonl') if kind!='live' else WORK/(str(time.time_ns())+'.jsonl')
                if out.with_suffix('.run.json').exists():
                    assert sha(read(out))==json.loads(out.with_suffix('.run.json').read_text())['digest']
                    continue
                if kind=='retrospective' and args.hosted and not (ART/'original-recheck.json').exists():
                    original=next(x for x in read(ROOT/'results'/'decisions.jsonl') if x['id']==10576019)
                    sample=next(x for x in rows if x['id']==original['id'])
                    with mon.span('historical_recheck') as span:
                        trace=f'{span.context.trace_id:032x}'
                        check=mon.grounding(sample,original['predictions']['specproof'])
                    (ART/'original-recheck.json').write_text(json.dumps(dict(trace=trace,receipt=mon.confirm(trace),evaluation=check),indent=2))
                prior=db.rows("SELECT id FROM jobs WHERE kind=? ORDER BY created DESC LIMIT 1",kind)
                if prior and kind!='live':
                    job=prior[0]['id']
                    if [json.loads(x['source']) for x in db.rows('SELECT source FROM items WHERE job=? ORDER BY rowid',job)]!=rows:
                        raise ValueError('Cannot resume changed source')
                else:job=db.create(rows,kind)
                print('Omega',kind,job,len(rows),flush=True)
                flow.run(job,'stage' if args.kill and kind in ('natural','live') else None)
                result=export(db,job,out)
                print('Verified',len(result),'calls',sum(x['review']['calls'] for x in result),'trace',db.info(job)['receipt'],out,flush=True)
    finally:mon.close()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--hosted',action='store_true')
    p.add_argument('--keys')
    p.add_argument('--input',help='JSON array of new catalog rows')
    p.add_argument('--kill',action='store_true')
    p.add_argument('--offline',action='store_true',help='Disable local model calls for live input')
    args=p.parse_args()
    if args.offline and not args.input:p.error('Evaluation requires the configured local model')
    execute(args)
