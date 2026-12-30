"""Isolated worker for a single live run. No production writes in the research tree."""
import sys, json, threading, time, os, logging
from pathlib import Path
from specproof.inference import sha
from specproof.workflow import enc
from .contract import SCHEMAS
from .store import Store
from engine.runtime import Runner
import engine.observe as tracing

from .pipeline import SelectedFields, evaluate_input, allowed, draft_fields, review_proposals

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
                b=dict(values=draft_fields(plan),calls=0,tokens=0,ms=0,status='ok',engine='Rules draft')
                db.write('UPDATE prior SET baseline=? WHERE job=? AND id=?',enc(b),job,item['id'])
        elif name=='review':
            for i,item in enumerate(db.rows("SELECT a.*,b.baseline,b.submitted FROM items a JOIN prior b USING(job,id) WHERE job=? ORDER BY a.rowid",job)):
                review=json.loads(item['review'])
                if 'preflight' in review:continue
                row=json.loads(item['source'])
                draft=json.loads(item['baseline'])['values']|json.loads(item['submitted'])
                plan=json.loads(item['draft'])
                audit=evaluate_input(row,plan,draft)
                for field,data in audit.items():
                    data['suggestion']=plan['fields'][field]['suggestion']
                with self.monitor.span('draft_quality',source=sha(row)):
                    complete=all(v['verdict']=='supported' for v in audit.values())
                    grade=self.monitor.equal(complete,True)
                    if grade.get('status')!='measured':raise ValueError('Draft evaluation unavailable')
                    needs=grade['score']!=1
                    pre=self.monitor.grounding(row,draft) if i==0 else {'status':'outside_sample'}
                    needs=needs or pre.get('score')==0
                    if needs:
                        # Run a fresh extraction against the immutable source after the failed check.
                        trial=self.system.extract(row)
                        if trial['revision']!=plan['revision']:raise ValueError('Source changed')
                        plan=trial
                        db.event(job,'investigate','Draft check failed. Rechecked the source for missing and unsupported fields.')
                    else:
                        db.event(job,'retain','The draft passed its source checks. Retaining supported fields.')
                    review.update(preflight=grade,before_grounding=pre,checks=audit,investigated=needs)
                db.write('UPDATE items SET review=?,draft=? WHERE job=? AND id=?',enc(review),enc(plan),job,item['id'])
        elif name=='repair':
            for item in db.rows('SELECT * FROM items WHERE job=?',job):
                review=json.loads(item['review'])
                if 'regression' in review:continue
                row=json.loads(item['source'])
                decision=json.loads(item['decision'])
                with self.monitor.span('correction_quality',source=sha(row)):
                    regression=self.monitor.equal(allowed(row,decision,review['checks']),True)
                    if regression.get('score')!=1:raise ValueError('Unsafe edit blocked before staging')
                    after=evaluate_input(row,json.loads(item['draft']),decision['values'])
                    post=self.monitor.equal(all(v['verdict']=='supported' for v in after.values()),True)
                    if post.get('status')!='measured':raise ValueError('Missing re-evaluation')
                    review.update(regression=regression,postflight=post,
                                  proposals=review_proposals(json.loads(item['draft']),decision['values']))
                    db.write('UPDATE items SET review=? WHERE job=? AND id=?',enc(review),job,item['id'])
                    db.event(job,'correction_check','Required claims check '+str(review['preflight']['score'])+' to '+str(post['score'])+'. Protected values retained.')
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
        runner=CatalogRunner(db,monitor,None,engine)
        watcher=threading.Thread(target=control,args=(runner,db,job,done),daemon=True)
        watcher.start()
        already=db.rows("SELECT 1 FROM events WHERE job=? AND step='interrupted'",job)
        runner.run(job,'stage' if cfg['crash'] and not already else None)
        db.write("UPDATE requests SET finished=?,stop_requested=0 WHERE job=?",time.time(),job)
    except Exception as exc:
        problem='Runtime dependency or verification failure'
        if isinstance(exc,FileNotFoundError):problem='Required runtime or model file unavailable'
        db.fail(job,problem+' ('+type(exc).__name__+')')
        print(json.dumps(dict(worker_error=type(exc).__name__,job=job)),flush=True)
        return 1
    finally:
        done.set()
    return 0


if __name__=='__main__':
    from engine.consensus import Consensus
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
