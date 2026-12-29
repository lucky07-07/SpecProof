"""Durable Omega supervisor. Tool effects are committed before acknowledging the worker."""
import json, time, sqlite3, secrets, subprocess, os, shutil, threading, re
from contextlib import closing
from .data import RUN,ROOT
from .inference import predict,sha
from .policy import Resolver,verify
ORDER=['input','extract','review','repair','stage','verify','final']
def enc(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
class Catalog:
    def __init__(self,path):
        path.parent.mkdir(parents=True,exist_ok=True)
        self.path=path
        with closing(self.db()) as db:
            db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, created REAL, kind TEXT, state TEXT, checkpoint TEXT, trace TEXT, receipt TEXT);
            CREATE TABLE IF NOT EXISTS items(job TEXT,id TEXT,source TEXT,draft TEXT,review TEXT,decision TEXT,assessment TEXT,PRIMARY KEY(job,id));
            CREATE TABLE IF NOT EXISTS staged(job TEXT,id TEXT,revision TEXT,fields TEXT,PRIMARY KEY(job,id));
            CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY,job TEXT,at REAL,step TEXT,detail TEXT);
            """)
    def db(self):
        db=sqlite3.connect(self.path,timeout=45)
        db.row_factory=sqlite3.Row
        return db
    def write(self,sql,*args):
        with closing(self.db()) as db,db:db.execute(sql,args)
    def rows(self,sql,*args):
        with closing(self.db()) as db:return [dict(r) for r in db.execute(sql,args)]
    def event(self,job,step,detail):
        self.write('INSERT INTO events(job,at,step,detail) VALUES(?,?,?,?)',job,time.time(),step,detail)
    def create(self,rows,kind):
        job=secrets.token_hex(12)
        if not rows:raise ValueError('Empty catalog')
        with closing(self.db()) as db,db:
            db.execute('INSERT INTO jobs VALUES(?,?,?,?,null,null,null)',(job,time.time(),kind,'queued'))
            db.executemany('INSERT INTO items(job,id,source) VALUES(?,?,?)',[(job,str(r['id']),enc(r)) for r in rows])
        return job
    def info(self,job):
        rows=self.rows('SELECT * FROM jobs WHERE id=?',job)
        if not rows:raise KeyError('Unknown job')
        info=rows[0]
        cp=json.loads(info.pop('checkpoint') or '{}')
        info['completed']=cp.get('completedNodeIds',[])
        info['events']=self.rows('SELECT at,step,detail FROM events WHERE job=? ORDER BY seq',job)
        info['count']=self.rows('SELECT COUNT(*) n FROM staged WHERE job=?',job)[0]['n']
        return info
    def stage(self,job,row,fields):
        key=str(row['id'])
        self.write('INSERT OR IGNORE INTO staged VALUES(?,?,?,?)',job,key,sha(row),enc(fields))
        self.readback(job,row,fields)
    def readback(self,job,row,fields):
        out=self.rows('SELECT * FROM staged WHERE job=? AND id=?',job,str(row['id']))
        if len(out)!=1 or out[0]['revision']!=sha(row) or json.loads(out[0]['fields'])!=fields:
            raise ValueError('Staging mismatch')
        return json.loads(out[0]['fields'])

class Workflow:
    def __init__(self,store,monitor,host=None):
        self.store,self.monitor,self.host=store,monitor,host
        self.resolver=Resolver()
        self.lock=threading.Lock()
        self.worker=None
        self.current=None
    def stop(self,job):
        proc=self.worker
        if self.current!=job or proc is None or proc.poll() is not None:return False
        proc.kill()
        self.store.event(job,'interrupted','Stopped Omega worker '+str(proc.pid))
        return True
    def step(self,job,name,kind):
        db=self.store
        items=db.rows('SELECT * FROM items WHERE job=? ORDER BY rowid',job)
        categories=set()
        for item in items:
            row=json.loads(item['source'])
            rid=item['id']
            field={'extract':'draft','review':'review','repair':'decision','verify':'assessment'}.get(name)
            first=row['category'] not in categories
            categories.add(row['category'])
            if field and item[field] is not None:continue
            if name in ('extract','review'):
                if kind=='benchmark':
                    cache=json.loads((RUN/'blinded'/(rid+'.json')).read_text())
                    if cache['source']!=sha(row):raise ValueError('Blinded source mismatch')
                    answer=cache[field]
                else:
                    proposal=None if name=='extract' else json.loads(item['draft'])['values']
                    answer=predict(self.host,row,proposal)
                    if answer['status'] not in ('ok','empty'):raise RuntimeError('Qwen inference failed')
            elif name=='repair':
                model={k:json.loads(item[k]) for k in ('draft','review')}
                with self.monitor.span('resolve',product=str(row['id']),mode=kind,
                        draft_ms=model['draft']['ms'],review_ms=model['review']['ms']) as span:
                    answer=self.resolver.resolve(row,model)
                    span.set_attribute('specproof.quotes',verify(row,answer))
                    for action in ('withheld','corrected','recovered','retained'):
                        span.set_attribute('specproof.'+action,sum(c['action']==action for c in answer['records']))
            elif name in ('stage','verify'):
                decision=json.loads(item['decision'])
                verify(row,decision)
                fields=decision['predictions']['specproof']
                if name=='stage':
                    db.stage(job,row,fields)
                    continue
                actual=db.readback(job,row,fields)
                check=self.monitor.equal(actual,fields)
                if check.get('score')!=1:raise RuntimeError('Readback evaluation failed')
                answer={'readback':check,'grounding':self.monitor.grounding(row,actual) if first else {'status':'outside_sample'}}
            else:raise ValueError('Unexpected step')
            db.write(f'UPDATE items SET {field}=? WHERE job=? AND id=?',enc(answer),job,rid)
        return {'items':len(items),'step':name}

    def attempt(self,job,kind,kill_after):
        checkpoint=json.loads(self.store.rows('SELECT checkpoint FROM jobs WHERE id=?',job)[0]['checkpoint'] or 'null')
        idx=checkpoint['superstep']+1 if checkpoint else 0
        env={k:v for k,v in os.environ.items() if k.upper() in ('PATH','PATHEXT','SYSTEMROOT','SYSTEMDRIVE','TEMP','TMP','WINDIR','HOME','USERPROFILE')}
        with subprocess.Popen([shutil.which('node') or 'node',str(ROOT/'specproof'/'omega.mjs')],env=env,
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf8',
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as p:
            self.worker=p
            def send(x):
                if p.poll() is not None:raise BrokenPipeError('Worker exited')
                try:
                    p.stdin.write(enc(x)+'\n')
                    p.stdin.flush()
                except OSError as error:
                    # Windows reports EINVAL when the worker exits between write and flush.
                    if p.poll() is None:raise
                    raise BrokenPipeError('Worker exited') from error
            try:
                self.store.event(job,'resume' if checkpoint else 'start','Omega PID '+str(p.pid)+' · next '+ORDER[idx])
                send(dict(job=job,checkpoint=checkpoint))
                for line in p.stdout:
                    msg=json.loads(line)
                    if msg['kind']=='checkpoint':
                        cp=msg['checkpoint']
                        if cp['state']['input']['job']!=job or cp['superstep']!=idx or cp['completedNodeIds']!=ORDER[:idx+1]:
                            raise ValueError('Invalid Omega checkpoint')
                        self.store.write('UPDATE jobs SET checkpoint=? WHERE id=?',enc(cp),job)
                        idx+=1
                        send(dict(ok=True,value=True))
                    elif msg['kind']=='tool':
                        name=msg['name']
                        if name!=ORDER[idx]:raise ValueError('Unexpected tool order')
                        self.store.event(job,name,'Started '+name)
                        with self.monitor.span(name,job=job):
                            result=self.step(job,name,kind)
                        self.store.event(job,name,'Finished '+name+' for '+str(result['items'])+' product(s)')
                        if name==kill_after:
                            self.stop(job)
                            return False
                        send(dict(ok=True,value=result))
                    elif msg['kind']=='done':
                        if msg['status']!='succeeded' or idx!=len(ORDER)-1:raise ValueError('Omega workflow incomplete')
                        self.store.event(job,'complete','Omega run '+str(msg['run']))
                        return True
                return False
            except (BrokenPipeError,ConnectionResetError):
                return False
            finally:
                self.worker=None
                try:p.stdin.close()
                except OSError:pass
                if p.poll() is None:
                    try:p.wait(timeout=.25)
                    except subprocess.TimeoutExpired:p.kill()
    def run(self,job,kill_after=None):
        with self.lock:
            db=self.store
            info=db.info(job)
            if info['state']=='done':return
            self.current=job
            try:
                db.write("UPDATE jobs SET state='running' WHERE id=?",job)
                with self.monitor.span('omega',job=job,kind=info['kind']) as root:
                    trace=f'{root.context.trace_id:032x}'
                    db.write('UPDATE jobs SET trace=? WHERE id=?',trace,job)
                    for attempt in range(3):
                        if self.attempt(job,info['kind'],kill_after if not attempt else None):break
                        db.event(job,'retry','Worker exited. Reloading last durable checkpoint.')
                    else:raise RuntimeError('Omega retry limit')
                status=self.monitor.confirm(trace)
                db.write("UPDATE jobs SET state='done',receipt=? WHERE id=?",status,job)
            except Exception as e:
                db.event(job,'error',type(e).__name__+' during workflow. Saved work is available for retry.')
                db.write("UPDATE jobs SET state='error' WHERE id=?",job)
                raise
            finally:self.current=None
