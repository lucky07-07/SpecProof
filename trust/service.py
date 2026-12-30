"""A single local queue supervisor. Every restart uses the durable Omega checkpoint."""
import asyncio, json, logging, os, secrets, shutil, sys, time, threading
from pathlib import Path
from .contract import SCHEMAS,ROOT
from .store import Store,Conflict

def log(event,**details):
    print(json.dumps(dict(at=time.time(),event=event,**details)),flush=True)

def check_dependencies():
    return dict(node=bool(shutil.which('node')),omega=(ROOT/'node_modules/@future-agi/omega-core').is_dir(),
      models=all((ROOT/'models'/(c+'.crf')).is_file() for c in SCHEMAS) and (ROOT/'models/rank.joblib').is_file(),
      evaluation=__import__('importlib.util').util.find_spec('fi') is not None)

class Service:
    def __init__(self,home,credentials,timeout):
        self.home=home
        self.credentials=credentials
        self.timeout=timeout
        self.store=Store(home)
        self.preview_engine=None
        self.lock=threading.Lock()
        self.pools={}
        self.pool_locks={False:asyncio.Lock(),True:asyncio.Lock()}
        self.warming=None
        self.task=None
        self.wake=asyncio.Event()

    def preview(self,req):
        from engine.consensus import Consensus
        with self.lock:
            if not self.preview_engine:self.preview_engine=Consensus()
            out=[]
            for item in req.rows:
                p=self.preview_engine.extract({**item.source(),'fields':SCHEMAS[item.category]})
                out.append(dict(id=item.id,values={k:p['fields'][k]['before'] for k in item.fields},timing=p['timing']))
            return dict(engine='Span ranker',products=out)

    def start(self):
        for r in self.store.rows("SELECT id FROM jobs WHERE state='running'"):
            if self.store.config(r['id'])['attempts']>=3:self.store.fail(r['id'],'Automatic recovery limit. Review the checkpoint.')
            else:
                try:self.store.retry(r['id'],True)
                except Conflict:self.store.fail(r['id'],'Withdrawn revision. Submit a new run.')
        self.task=asyncio.create_task(self.queue())
        self.warming=asyncio.create_task(self.warmup())

    async def warmup(self):
        try:await asyncio.wait_for(self.worker(False),300)
        except Exception as e:log('warmup_unavailable',error=type(e).__name__)

    async def worker(self,hosted):
        async with self.pool_locks[hosted]:
            old=self.pools.get(hosted)
            if old and old.returncode is None:return old
            env={k:v for k,v in os.environ.items() if k.upper() in ('PATH','SYSTEMROOT','SYSTEMDRIVE','PATHEXT','TEMP','TMP','TMPDIR','WINDIR','HOME','USERPROFILE','LOCALAPPDATA','APPDATA','OLLAMA_MODELS','LANG','SSL_CERT_FILE','REQUESTS_CA_BUNDLE')}
            env.update(TRUST_HOME=str(self.home),PYTHONUTF8='1',PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1')
            if hosted:env.update(self.credentials)
            proc=await asyncio.create_subprocess_exec(sys.executable,'-m','trust.worker','hosted' if hosted else 'local',
                    cwd=ROOT,env=env,stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
            try:
                while line:=await proc.stdout.readline():
                    if line.strip()==b'SP_READY':
                        self.pools[hosted]=proc
                        log('engine_ready',hosted=hosted)
                        return proc
                raise RuntimeError('Initialization failed')
            except BaseException:
                if proc.returncode is None:
                    try:proc.kill()
                    except ProcessLookupError:pass
                await proc.wait()
                raise

    async def dispatch(self,job,hosted):
        proc=await self.worker(hosted)
        proc.stdin.write((job+'\n').encode())
        await proc.stdin.drain()
        while line:=await proc.stdout.readline():
            if line.startswith(('SP_FINISHED '+job+' ').encode()):return
        raise RuntimeError('Lost worker')

    async def stop_pool(self,hosted):
        proc=self.pools.pop(hosted,None)
        if proc and proc.returncode is None:
            try:proc.kill()
            except ProcessLookupError:pass
            await proc.wait()

    async def queue(self):
        while True:
            self.wake.clear()
            jobs=self.store.rows("SELECT id FROM jobs WHERE state='queued' ORDER BY created LIMIT 1")
            if not jobs:
                await self.wake.wait()
                continue
            job=jobs[0]['id']
            if not self.store.reserve(job):continue
            hosted=bool(self.store.config(job)['hosted'])
            log('worker_started',job=job)
            try:
                if hosted and not self.credentials:
                    self.store.fail(job,'Hosted credentials unavailable. Restore configuration and retry.')
                    continue
                await asyncio.wait_for(self.dispatch(job,hosted),self.timeout)
                log('worker_finished',job=job,state=self.store.info(job)['state'])
            except asyncio.TimeoutError:
                await self.stop_pool(hosted)
                self.store.fail(job,'Worker timed out. Check dependencies and retry the checkpoint.')
                log('timeout',job=job)
            except Exception as e:
                await self.stop_pool(hosted)
                log('worker_error',job=job,error=type(e).__name__)
                self.store.fail(job,'Worker could not complete. Check dependencies and retry the checkpoint.')

    async def shutdown(self):
        for task in [self.warming,self.task]:
            if task:task.cancel()
        await asyncio.gather(*(t for t in (self.warming,self.task) if t),return_exceptions=True)
        for hosted in list(self.pools):await self.stop_pool(hosted)
