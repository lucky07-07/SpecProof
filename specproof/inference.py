"""Run identical, independent, label-blind Qwen drafts and reviews for all downstream methods."""
from .data import DATA, RUN, read
import json, time, urllib.request, subprocess, os, socket, shutil, hashlib, threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
MODEL="qwen3:4b-instruct-2507-q4_K_M"
class Settings:
    model=MODEL
args=Settings()
def generation(row):
    fields = sorted(row["fields"])
    # Model receives only category, inputs and field names. Never pass answers.
    product = {k:row[k] for k in ("category", "input_title", "input_description")}
    prompt = ("Extract product attributes from the supplier's title and description. "
              "Use only information explicitly stated for the product being sold. "
              "Never guess missing values. For every unsupported field, return null. "
              "For supported fields, copy the exact value as a continuous substring "
              "from the title or description. Do not normalize or rephrase. "
              "Return a single JSON object with these exact keys.\nFields: "
              + json.dumps(fields) + "\nProduct: " + json.dumps(product))
    schema = {"type":"object","properties":{k:{"type":["string","null"]} for k in fields},
              "required":fields, "additionalProperties":False}
    return {"model":args.model, "stream":False,"format":schema,"prompt":prompt,
            "options":{"temperature":0,"seed":42,"num_ctx":4096,"num_predict":640}}

def review_request(row, draft):
    candidates = {key:v for key,v in draft.items() if v}
    product = {k:row[k] for k in ("category","input_title","input_description")}
    prompt = ("Audit these proposed catalog fields against the supplied title and description. "
              "The draft can be wrong even if a proposed value occurs verbatim. For each field, "
              "decide what the source actually attributes to the item being sold. "
              "Use DIRECT only when text clearly links that value to that exact property of that item. "
              "Use OTHER_ENTITY for a detail belonging to another entity, OTHER_PROPERTY for the wrong "
              "attribute, and UNCLEAR if the value requires a guess or is unsupported. "
              "Do not use outside knowledge. Respond with one verdict per proposed field.\nSource: "
              +json.dumps(product)+"\nProposals: "+json.dumps(candidates))
    verdict = {"type":"string","enum":["DIRECT","OTHER_ENTITY","OTHER_PROPERTY","UNCLEAR"]}
    schema = {"type":"object","properties":{k:verdict for k in candidates},
              "required":list(candidates), "additionalProperties":False}
    return {"model":args.model,"stream":False,"format":schema,"prompt":prompt,
            "options":{"temperature":0,"seed":42,"num_ctx":4096,"num_predict":640}}


def sha(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def query(host,route,payload=None):
    req=urllib.request.Request("http://"+host+"/api/"+route,
        data=None if payload is None else json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=360) as response:
        return json.load(response)
@contextmanager
def local(parallel):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        host="127.0.0.1:"+str(sock.getsockname()[1])
    proc=subprocess.Popen([shutil.which("ollama") or "ollama","serve"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
      env={k:v for k,v in os.environ.items() if not k.startswith("FI_")}|dict(OLLAMA_HOST=host,OLLAMA_NO_CLOUD="1",OLLAMA_NUM_PARALLEL=str(parallel)),
      creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    try:
        for _ in range(500):
            if proc.poll() is not None:raise RuntimeError("Ollama failed to start")
            try:
                models=query(host,"tags")["models"]
                break
            except OSError:time.sleep(.2)
        else:raise RuntimeError("Ollama start timeout")
        if MODEL not in [m['name'] for m in models]:raise ValueError("Install "+MODEL)
        yield host
    finally:
        if proc.poll() is None:proc.terminate()
        proc.wait(timeout=20)

def predict(host,row,proposal=None):
    req=generation(row) if proposal is None else review_request(row,proposal)
    fields=set(row['fields']) if proposal is None else {k for k,v in proposal.items() if v}
    if not fields:return {'values':{},'status':'empty','ms':0,'tokens':0,'calls':0}
    start=time.time()
    tokens=0
    for attempt in (1,2):
        try:
            r=query(host,'generate',req)
            tokens+=r.get('eval_count',0)+r.get('prompt_eval_count',0)
            values=json.loads(r['response'])
            if r.get("done_reason")!="stop" or not isinstance(values,dict) or set(values)!=fields:raise ValueError("Incomplete response")
            if any((v is not None and not isinstance(v,str)) if proposal is None else v not in ('DIRECT','OTHER_ENTITY','OTHER_PROPERTY','UNCLEAR') for v in values.values()):raise ValueError("Invalid value")
            return dict(values=values,status='ok',started=start,ms=round(1000*(time.time()-start),2),
                        calls=attempt,tokens=tokens,request=sha(req))
        except Exception as exc:
            error=type(exc).__name__
    return dict(values={k:None for k in fields},status=error,started=start,ms=round(1000*(time.time()-start),2),calls=2,tokens=tokens,request=sha(req))

def collect(host,rows,folder):
    folder.mkdir(parents=True,exist_ok=True)
    info=next(m for m in query(host,'tags')['models'] if m['name']==MODEL)
    digest=info['digest']
    lock=threading.Lock()
    count=0
    start=time.time()
    def process(r):
        nonlocal count
        path=folder/(str(r['id'])+'.json')
        key=sha([r,digest,hashlib.sha256(Path(__file__).read_bytes()).hexdigest()])
        if path.exists():
            if json.loads(path.read_text())['key']!=key:raise ValueError("Cache key mismatch")
        else:
            draft=predict(host,r)
            review=predict(host,r,draft['values'])
            tmp=path.with_suffix('.tmp')
            tmp.write_text(json.dumps(dict(id=r['id'],key=key,source=sha(r),model=MODEL,digest=digest,draft=draft,review=review)))
            tmp.replace(path)
        with lock:
            count+=1
            if count%10==0 or count==len(rows) or count==1:print(count,len(rows),round(time.time()-start,1),flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(process,rows))

if __name__=='__main__':
    print("Collecting blinded model outputs",flush=True)
    with local(3) as host:
        collect(host,read(DATA/'offers.jsonl'),RUN/'blinded')
