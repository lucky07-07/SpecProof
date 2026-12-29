"""Local-only operator UI. Hosted assessments require explicit server and operator opt-in."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import argparse,json,threading,re,sys,time,secrets
from urllib.parse import urlsplit
from .data import DATA,RUN,ROOT,read
from .workflow import Workflow,Catalog
from .observe import Monitor
from .inference import local

def validate(body,schemas):
    rows=body.get('rows')
    if not isinstance(rows,list) or not 1<=len(rows)<=25:raise ValueError('Provide 1 to 25 products.')
    seen=set()
    offers=[]
    for r in rows:
        if not isinstance(r,dict):raise ValueError('Invalid product.')
        k=r.get('category')
        if not isinstance(k,str) or k not in schemas:raise ValueError('Select a supported category.')
        rid=r.get('id')
        if not isinstance(rid,str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{1,60}',rid) or rid in seen:raise ValueError('Supply a unique product ID per row.')
        seen.add(rid)
        title,desc=r.get('input_title'),r.get('input_description','')
        if not isinstance(title,str) or not title.strip() or len(title)>400 or not isinstance(desc,str) or len(desc)>1600:
            raise ValueError('Use a title up to 400 characters and a description up to 1,600.')
        offers.append(dict(id=rid,category=k,input_title=title.strip(),input_description=desc.strip(),fields=schemas[k]))
    return offers

def serve(host,port,monitor,worker):
    schemas=json.loads((DATA/'fields.json').read_text())
    db=worker.store
    token=secrets.token_hex(24)
    authority='127.0.0.1:'+str(port)
    def execute(job):
        try:worker.run(job)
        except Exception as e:print('Workflow stopped:',type(e).__name__,flush=True)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_):pass
        def reply(self,status,obj,mime='application/json'):
            data=obj if isinstance(obj,bytes) else json.dumps(obj).encode()
            self.send_response(status)
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.send_header('Content-Type',mime+'; charset=utf-8')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            if self.headers.get('Host')!=authority:return self.reply(403,{})
            path=urlsplit(self.path).path
            assets={'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}
            if path in assets:
                name,mime=assets[path]
                return self.reply(200,(ROOT/'web'/name).read_bytes(),mime)
            if path=='/api/state':
                examples=read(DATA/'train.jsonl')
                return self.reply(200,dict(token=token,hosted=monitor.hosted,categories=list(schemas),
                   example={k:examples[0][k] for k in ('category','input_title','input_description')},
                   jobs=db.rows('SELECT id,created,state FROM jobs ORDER BY created DESC LIMIT 25')))
            if path=='/api/benchmark':
                p=ROOT/'results'/'summary.json'
                return self.reply(200,json.loads(p.read_text()) if p.exists() else {'collected':len(list((RUN/'blinded').glob('*.json')))})
            match=re.fullmatch(r'/api/jobs/([a-f0-9]{24})',path)
            if match:
                job=match[1]
                try:info=db.info(job)
                except KeyError:return self.reply(404,dict(error='Job not found.'))
                info['items']=[{k:json.loads(v or 'null') for k,v in r.items()}
                       for r in db.rows('SELECT source,draft,review,decision,assessment FROM items WHERE job=? ORDER BY rowid',job)]
                return self.reply(200,info)
            self.reply(404,dict(error='Unknown route.'))
        def do_POST(self):
            if self.headers.get('Host')!=authority or self.headers.get('X-SpecProof')!=token or self.headers.get('Origin') not in (None,'http://'+authority):
                return self.reply(403,dict(error='Reload SpecProof to reconnect.'))
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=180000:raise ValueError('Request too large or empty.')
                body=json.loads(self.rfile.read(size))
                if not isinstance(body,dict):raise ValueError('Use a JSON object.')
                if self.path=='/api/jobs':
                    if monitor.hosted and body.get('share')!=True:raise ValueError('Confirm permission to send the listing to Future AGI.')
                    job=db.create(validate(body,schemas),'live')
                else:
                    match=re.fullmatch(r'/api/jobs/([a-f0-9]{24})/(stop|resume)',self.path)
                    if not match:return self.reply(404,dict(error='Unknown operation.'))
                    job=match[1]
                    state=db.info(job)['state']
                    if match[2]=='stop':
                        if not worker.stop(job):raise ValueError('No active Omega process for this job.')
                        return self.reply(200,dict(id=job))
                    if state=='done' or job==worker.current:raise ValueError('Job is complete or already running.')
                threading.Thread(target=execute,args=(job,),daemon=True).start()
                self.reply(202,dict(id=job))
            except (TypeError,ValueError,KeyError) as e:self.reply(400,dict(error=str(e)[:160]))
    server=ThreadingHTTPServer((host,port),Handler)
    print('http://'+authority,flush=True)
    server.serve_forever()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--port',type=int,default=8796)
    p.add_argument('--hosted',action='store_true')
    p.add_argument('--keys')
    args=p.parse_args()
    store=Catalog(RUN/'live.sqlite')
    mon=Monitor(args.hosted,args.keys)
    try:
        with local(1) as host:
            flow=Workflow(store,mon,host)
            for r in store.rows("SELECT id FROM jobs WHERE state IN ('running','queued')"):
                threading.Thread(target=flow.run,args=(r['id'],),daemon=True).start()
            serve('127.0.0.1',args.port,mon,flow)
    finally:mon.close()
