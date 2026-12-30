"""Use the existing Omega protocol and durable checkpoints with catalog tool implementations."""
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
                result=dict(advice={},calls=0,tokens=0,ms=0,status='offline')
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
