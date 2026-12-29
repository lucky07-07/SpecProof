"""SpecProof Trust, authenticated JSON service and same-origin operator console."""
import asyncio, argparse, os, json, re, shutil, secrets, time, hashlib, hmac
from collections import defaultdict, deque
from pathlib import Path
from aiohttp import web
from pydantic import ValidationError
from .contract import HERE,ROOT,REPORTS,SCHEMAS,SPLITS,Login,Request,Withdrawal,openapi
from .store import Conflict
from .service import Service,log,check_dependencies
from . import records

class Problem(Exception):
    def __init__(self,status,message):
        self.status,self.message=status,message

def dumps(data):return json.dumps(data,ensure_ascii=True,separators=(',',':'),allow_nan=False)
def reply(data,status=200):return web.json_response(data,status=status,dumps=dumps)
def unique(keys):
    if len(dict(keys))!=len(keys):raise ValueError('Duplicate keys')
    return dict(keys)
async def body(req,cls):
    if req.content_type!='application/json' or req.headers.get('Content-Encoding','identity')!='identity':
        raise Problem(415,'Only uncompressed JSON is accepted.')
    try:
        data=json.loads((await req.read()).decode('utf8'),object_pairs_hook=unique)
        dumps(data).encode('ascii')
        return cls.model_validate(data)
    except ValidationError as exc:
        error=exc.errors(include_input=False,include_url=False)[0]
        raise Problem(422,'.'.join(str(k)[:40] for k in error['loc'])+' '+error['msg'][:160]) from None
    except (ValueError,UnicodeError,RecursionError):
        raise Problem(400,'Invalid UTF-8 JSON or duplicate keys.') from None

def load_settings(args):
    home=args.home.resolve()
    home.mkdir(exist_ok=True,parents=True,mode=0o700)
    if args.desktop and args.host!='127.0.0.1':raise SystemExit('Desktop sessions require 127.0.0.1.')
    if not 30<=args.timeout<=7200 or not 1<=args.port<=65535:raise SystemExit('Invalid timeout or port')
    key=os.getenv('SPECPROOF_API_KEY','')
    if not key and args.desktop:
        fp=home/'api.key'
        if not fp.exists():
            with os.fdopen(os.open(fp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as f:f.write(secrets.token_urlsafe(36))
        key=fp.read_text().strip()
    if not re.fullmatch(r'[A-Za-z0-9._~-]{32,192}',key):raise SystemExit('Configure a unique SPECPROOF_API_KEY of 32 to 192 URL-safe characters.')
    credentials={}
    for env,filename in [('FI_API_KEY','apikey.env'),('FI_SECRET_KEY','secretkey.env')]:
        value=(args.keys/filename).read_text(encoding='utf-8-sig').strip() if args.keys else os.environ.get(env)
        if value:
            if re.search(r'\s',value):raise SystemExit('Invalid FI credential format')
            credentials[env]=value
    if len(credentials)==1:raise SystemExit('Configure both FI credentials or neither.')
    origin=args.origin or f'http://127.0.0.1:{args.port}'
    if not re.fullmatch(r'https?://[a-zA-Z0-9.-]+(?::\d+)?',origin):raise SystemExit('Specify an exact origin without a trailing slash.')
    if args.desktop and origin!=f'http://127.0.0.1:{args.port}':raise SystemExit('Desktop mode uses a fixed local origin.')
    return home,key,credentials,origin

def create(args):
    home,key,creds,origin=load_settings(args)
    svc=Service(home,creds,args.timeout)
    db=svc.store
    assets=HERE/('ui' if args.dev else 'dist')
    if not (assets/'index.html').exists():raise SystemExit('Run python -m trust.build first')
    sessions={}
    limits=defaultdict(deque)
    def rate(req,bucket,n):
        slot=limits[(req.remote,bucket)]
        now=time.monotonic()
        while slot and now-slot[0]>60:slot.popleft()
        if len(slot)>=n:raise Problem(429,'Too many requests. Please wait a minute.')
        slot.append(now)

    def session(res):
        now=time.monotonic()
        for token in [t for t,exp in sessions.items() if exp<now]:sessions.pop(token,None)
        if len(sessions)>256:raise Problem(429,'Too many active sessions.')
        token=secrets.token_urlsafe(32)
        sessions[token]=now+8*3600
        res.set_cookie('sp_session',token,httponly=True,secure=origin.startswith('https://'),samesite='Strict',max_age=28800)
        return res

    def authorized(req):
        auth=req.headers.get('Authorization')
        if auth:return secrets.compare_digest(auth.encode(),('Bearer '+key).encode())
        return sessions.get(req.cookies.get('sp_session',''),0)>time.monotonic()

    @web.middleware
    async def gate(req,handler):
        try:
            if req.path not in ('/healthz','/readyz'):
                if req.host!=origin.split('://',1)[1]:raise Problem(403,'Use the configured server address.')
                if req.headers.get('Origin',origin)!=origin or req.headers.get('Sec-Fetch-Site')=='cross-site':
                    raise Problem(403,'Cross-origin access denied.')
                if req.method not in ('GET','HEAD') and not req.headers.get('Authorization') and req.headers.get('X-SpecProof')!='1':
                    raise Problem(403,'Missing same-origin request header.')
            if req.path.startswith('/api/'):
                rate(req,'read',900)
                if req.path!='/api/login' and not authorized(req):raise Problem(401,'Sign in to open the workspace.')
                if req.method=='POST':rate(req,'write',40)
                if req.path=='/api/login':rate(req,'login',8)
            res=await handler(req)
        except Problem as e:res=reply(dict(error=e.message,status=e.status),e.status)
        except Conflict as e:res=reply(dict(error=str(e),status=409),409)
        except KeyError:res=reply(dict(error='Run, product or resource not found.',status=404),404)
        except web.HTTPException as e:res=reply(dict(error=e.reason,status=e.status),e.status)
        except Exception as e:
            log('request_error',error=type(e).__name__)
            res=reply(dict(error='Unable to process this request. Inspect service health and retry.',status=500),500)
        res.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
            'X-Frame-Options':'DENY','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"})
        return res

    async def static(req):
        path=req.match_info.get('file','index.html')
        if path not in ('index.html','app.js','style.css','guide.js','icons.js','mark.svg'):raise KeyError(path)
        res=web.FileResponse(assets/path)
        # Explicit single-user workstation mode. No automatic web sessions in server mode.
        if (args.desktop and path=='index.html' and req.remote=='127.0.0.1' and not authorized(req)
            and req.headers.get('Sec-Fetch-Site') in ('none','same-origin') and req.headers.get('Sec-Fetch-Mode')=='navigate'):
            return session(res)
        return res
    async def health(req):
        if req.path=='/healthz':return reply(dict(ok=True))
        checks=check_dependencies()
        checks['queue']=svc.task is not None and not svc.task.done()
        checks['database']=bool(db.rows('SELECT 1'))
        ok=all(checks.values())
        return reply(dict(ok=ok,checks=checks),200 if ok else 503)
    async def login(req):
        obj=await body(req,Login)
        if not secrets.compare_digest(key.encode(),obj.key.encode()):raise Problem(401,'Invalid workspace key.')
        return session(reply(dict(ok=True)))
    async def logout(req):
        sessions.pop(req.cookies.get('sp_session',''),None)
        res=reply({'ok':True})
        res.del_cookie('sp_session')
        return res
    async def config(req):
        return reply(dict(schemas=SCHEMAS,hosted=bool(creds),ollama=bool(shutil.which('ollama')),desktop=args.desktop,
                     dependencies=check_dependencies(),api_origin=origin))
    async def api(req):return reply(openapi())
    async def baseline(req):
        rate(req,'baseline',12)
        obj=await body(req,Request)
        if obj.model!='local' or obj.hosted or obj.interrupt_after_stage:
            raise Problem(422,'Baseline preview accepts local extraction only.')
        try:return reply(await asyncio.wait_for(asyncio.to_thread(svc.preview,obj),60))
        except asyncio.TimeoutError:raise Problem(504,'Preview timed out.')
    async def runs(req):
        if req.method=='GET':return reply(records.index(db))
        tok=req.headers.get('Idempotency-Key','')
        if not re.fullmatch(r'[a-zA-Z0-9_.-]{8,100}',tok):raise Problem(400,'Supply an Idempotency-Key of 8 to 100 URL-safe characters.')
        obj=await body(req,Request)
        if obj.hosted and not creds:raise Problem(503,'Hosted evaluations require both Future AGI keys.')
        if obj.model=='hybrid' and not shutil.which('ollama'):raise Problem(503,'Ollama is unavailable. Choose Local.')
        if not all(check_dependencies().values()):raise Problem(503,'A required runtime is unavailable. Check /readyz.')
        job,new=db.submit(obj,tok)
        if new:svc.wake.set()
        return reply(dict(id=job,created=new,state=db.info(job)['state']),202)
    async def info(req):
        return reply(records.status(db,req.match_info['job']))
    async def catalog_output(req):
        from .catalog import catalog
        result=await asyncio.to_thread(catalog,db,req.match_info['job'])
        if req.path.endswith('/feed'):
            if not result['ready']:raise Conflict('No complete, active catalog records.')
            return reply(dict(job=result['job'],products=result['ready'],published=False))
        return reply(result)
    async def guided(req):
        from .catalog import guide
        return reply(await asyncio.to_thread(guide))
    async def output(req):
        result=await asyncio.to_thread(records.view,db,req.match_info['job'],req.match_info['view'])
        return reply(result)
    async def product(req):
        job,sku=req.match_info['job'],req.match_info['sku']
        row=(await asyncio.to_thread(records.products,db,job,sku,True))[0]
        return reply(row)
    async def modify(req):
        job=req.match_info['job']
        if job in SPLITS:raise Conflict('Recorded experiments are read-only.')
        r=db.info(job)
        if req.path.endswith('/retry'):
            db.retry(job)
            svc.wake.set()
        elif req.path.endswith('/interrupt'):
            db.interrupt(job)
        else:
            sku=req.match_info['sku']
            reason=(await body(req,Withdrawal)).reason
            item=records.products(db,job,sku,True)[0]
            if item['withdrawn']:raise Conflict('This revision was already withdrawn.')
            db.withdraw(job,sku,reason)
            db.event(job,'withdraw','Operator withdrew revision '+sku)
        return reply(records.status(db,job))
    async def trace(req):
        rate(req,'receipt',12)
        info=records.status(db,req.match_info['job'])
        trace_id=info['trace']
        if not creds:raise Problem(503,'Hosted credentials unavailable.')
        if info['receipt']!='confirmed' or not re.fullmatch('[a-f0-9]{32}',trace_id or ''):raise Conflict('No confirmed hosted receipt.')
        def receipt():
            from http.client import HTTPSConnection
            client=HTTPSConnection('api.futureagi.com',timeout=10)
            try:
                client.request('GET','/tracer/trace/'+trace_id+'/',headers={'X-Api-Key':creds['FI_API_KEY'],
                    'X-Secret-Key':creds['FI_SECRET_KEY'],'Accept':'application/json'})
                res=client.getresponse()
                if res.status!=200:return 'http_'+str(res.status)
                data=json.loads(res.read(8*1024*1024))
                for v in (data,data.get('trace'),data.get('data'),data.get('result',{}).get('trace')):
                    if isinstance(v,dict) and any(str(v.get(k,'')).lower().replace('-','')==trace_id for k in ('trace_id','id','traceId')):
                        return 'confirmed'
                return 'unconfirmed'
            except Exception:return 'unavailable'
            finally:client.close()
        return reply(dict(trace=trace_id,receipt=await asyncio.to_thread(receipt)))
    async def transfer(req):
        return reply(json.loads((ROOT/'transfer/scores.json').read_text(encoding='utf-8-sig')))
    async def research(req):
        return reply(records.research(req.match_info['split']))
    async def download(req):
        file=req.match_info['file']
        allow={f'{s}.{suffix}' for s in SPLITS for suffix in ('fields.csv','fi.json','fi.jsonl','scores.json','predictions.jsonl','predictions.run.json')}
        allow.update(('original-recheck.json','guarded.json','verification.json','sensitivity.json','legacy-audit.json'))
        docs={'ARCHITECTURE.md','EXPERIMENTS.md','BENCHMARK_RESULTS.md','ERROR_ANALYSIS.md','RESEARCH.md'}
        if file not in allow|docs:raise KeyError(file)
        return web.FileResponse((ROOT if file in docs else REPORTS)/file,headers={'Content-Disposition':'attachment; filename="'+file+'"'})
    app=web.Application(middlewares=[gate],client_max_size=256*1024,handler_args={"auto_decompress":False})
    app.add_routes([web.get('/',static),web.get('/healthz',health),web.get('/readyz',health),
        web.post('/api/login',login),web.post('/api/logout',logout),web.get('/api/config',config),
        web.get('/api/openapi.json',api),web.post('/api/baseline',baseline),web.get('/api/runs',runs),
        web.post('/api/runs',runs),web.get('/api/runs/{job}',info),web.get('/api/guide',guided),web.get('/api/transfer',transfer),
        web.get('/api/runs/{job}/catalog',catalog_output),web.get('/api/runs/{job}/feed',catalog_output),
        web.get('/api/runs/{job}/{view:claims|outputs|audit}',output),
        web.get('/api/runs/{job}/products/{sku}',product),web.post('/api/runs/{job}/products/{sku}/withdraw',modify),
        web.post('/api/runs/{job}/{action:interrupt|retry}',modify),
        web.post('/api/runs/{job}/trace',trace),web.get('/api/research/{split}',research),web.get('/api/files/{file}',download),web.get('/{file}',static)])
    async def start(app):svc.start()
    async def finish(app):await svc.shutdown()
    app.on_startup.append(start)
    app.on_cleanup.append(finish)
    return app

def parser():
    p=argparse.ArgumentParser()
    p.add_argument('--host',default='127.0.0.1')
    p.add_argument('--port',type=int,default=8812)
    p.add_argument('--home',type=Path,default=Path(os.environ.get('TRUST_HOME',HERE/'state')))
    p.add_argument('--origin',default=os.getenv('SPECPROOF_ORIGIN'))
    p.add_argument('--timeout',type=int,default=900)
    p.add_argument('--keys',type=Path)
    p.add_argument('--desktop',action='store_true')
    p.add_argument('--dev',action='store_true')
    return p

def main():
    args=parser().parse_args()
    args.home.mkdir(exist_ok=True,parents=True,mode=0o700)
    with open(args.home/'server.lock','a+b') as lock:
        try:
            if os.name=='nt':
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:raise SystemExit('Another supervisor owns this workspace.')
        web.run_app(create(args),host=args.host,port=args.port,access_log=None,
                    print=lambda msg:log('serving',port=args.port,desktop=args.desktop))
if __name__=='__main__':main()
