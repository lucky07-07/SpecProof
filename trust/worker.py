"""Isolated worker for a single live run. No production writes in the research tree."""
import sys, json, threading, time, os, logging
from pathlib import Path
from contextlib import nullcontext
from specproof.inference import local, predict, sha
from specproof.workflow import enc
from .contract import SCHEMAS
from .store import Store
from v2.runtime import Runner
from v2.evidence import clean_text
import v2.observe as tracing

class SelectedFields:
    def __init__(self,engine):self.engine=engine
    def extract(self,row):
        # CRF tags can name any field in the category. Project AFTER extraction.
        plan=self.engine.extract({**row,'fields':SCHEMAS[row['category']]})
        plan['fields']={k:plan['fields'][k] for k in row['fields']}
        plan['revision']=sha(row)
        return plan

class CatalogRunner(Runner):
    def __init__(self,db,monitor,host,engine):
        self.store,self.monitor,self.host=db,monitor,host
        self.worker=self.current=None
        self.lock=threading.Lock()
        self.system=engine

    def step(self,job,name,kind):
        result=super().step(job,name,kind)
        db=self.store
        if name=='extract':
            rows=db.rows('SELECT items.*,prior.baseline FROM items JOIN prior USING(job,id) WHERE job=?',job)
            n=0
            for item in rows:
                plan=json.loads(item['draft'])
                n+=sum(len(f['candidates']) for f in plan['fields'].values())
            db.event(job,'evidence',f'Retrieved {n} candidate spans from {len(rows)} product(s)')
            for item in rows:
                if item['baseline'] is not None:continue
                row=json.loads(item['source'])
                plan=json.loads(item['draft'])
                if self.host:
                    masked={**row,**{k:clean_text(row[k]) for k in ('input_title','input_description')}}
                    with self.monitor.span('baseline',source=sha(row)) as span:
                        b=predict(self.host,masked)
                        b['engine']='Qwen draft'
                        for k in ('calls','tokens','ms','status'):span.set_attribute('specproof.'+k,b[k])
                    if b['status']!='ok':
                        db.event(job,'degraded','Qwen draft failed. Continuing with independent extraction.')
                else:
                    b=dict(values={k:f['before'] for k,f in plan['fields'].items()},calls=0,tokens=0,ms=0,status='ok',engine='Span ranker')
                db.write('UPDATE prior SET baseline=? WHERE job=? AND id=?',enc(b),job,item['id'])
        elif name=='review':
            reviews=[json.loads(x['review']) for x in db.rows('SELECT review FROM items WHERE job=?',job)]
            votes=sum(len(x['advice']) for x in reviews)
            db.event(job,'arbitration',f'{votes} disputed fields received model advice. {sum(x["calls"] for x in reviews)} selective calls.')
            if any(x['status'] not in ('ok','not_routed','offline') for x in reviews):
                db.event(job,'degraded','Some review requests failed or reached a budget. Deterministic fallback used.')
        elif name=='repair':
            records=[c for x in db.rows('SELECT decision FROM items WHERE job=?',job) for c in json.loads(x['decision'])['records']]
            db.event(job,'conflict',f'{sum(c["status"]=="escalated" for c in records)} unresolved conflicts, {sum(bool(c["conflicts"]) for c in records)} fields with alternative or blocked candidates')
            db.event(job,'decision',f'{sum(bool(c["value"]) for c in records)} accepted, {sum(c["history"][0]["outcome"]=="reject" for c in records)} replacements rejected, {sum(c["history"][0]["outcome"]=="rollback" for c in records)} rolled back')
        elif name=='verify':
            db.event(job,'readback','Readback, source and schema checks passed for every item')
        return result

def control(flow,db,job,finished):
    while not finished.wait(.12):
        if flow.worker and db.config(job)['stop_requested']:
            try:stopped=flow.stop(job)
            except OSError:stopped=False
            if stopped:db.write('UPDATE requests SET stop_requested=0 WHERE job=?',job)

def execute(home,job,monitor,engine):
    db=Store(home)
    cfg=db.config(job)
    tracing.ROOT=home
    done=threading.Event()
    try:
        if monitor.hosted!=bool(cfg['hosted']):raise ValueError('Evaluation boundary')
        db.event(job,'ready','Model and evaluation engine ready')
        with local(1) if cfg['model']=='hybrid' else nullcontext(None) as host:
            runner=CatalogRunner(db,monitor,host,engine)
            watcher=threading.Thread(target=control,args=(runner,db,job,done),daemon=True)
            watcher.start()
            already=db.rows("SELECT 1 FROM events WHERE job=? AND step='interrupted'",job)
            runner.run(job,'stage' if cfg['crash'] and not already else None)
            db.write("UPDATE requests SET finished=?,stop_requested=0 WHERE job=?",time.time(),job)
    except Exception as exc:
        problem='Runtime dependency or verification failure'
        if isinstance(exc,FileNotFoundError):problem='Required runtime or model file unavailable'
        if cfg['model']=='hybrid' and ('qwen' in str(exc).lower() or 'ollama' in str(exc).lower()):
            problem='Ollama or Qwen unavailable. Install the pinned model or choose Local.'
        db.fail(job,problem+' ('+type(exc).__name__+')')
        print(json.dumps(dict(worker_error=type(exc).__name__,job=job)),flush=True)
        return 1
    finally:
        done.set()
    return 0


if __name__=='__main__':
    from v2.consensus import Consensus
    home=Path(os.environ['TRUST_HOME'])
    tracing.ROOT=home
    monitor=tracing.Monitor(sys.argv[1]=='hosted')
    engine=SelectedFields(Consensus())
    try:
        print('SP_READY',flush=True)
        for task in sys.stdin:
            job=task.strip()
            if not job:break
            result=execute(home,job,monitor,engine)
            print('SP_FINISHED '+job+' '+str(result),flush=True)
    finally:
        monitor.close()
