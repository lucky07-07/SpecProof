"""Frozen matched comparison. Prediction process never imports the catalog label columns."""
import argparse,collections,datetime,hashlib,json,re,sys,time
from pathlib import Path
import numpy as np
OUT=Path('benchmark')
PIN='25124442d064d64b26f74082d6fa09438d679efc0c183cf28d19064a2b65a265'
ROOT=Path('trust/state/confirmation')
CATS={'Office Products':r'\b(ink cartridges?|toner|staplers?|ballpoint pens?|highlighters?|copy paper)\b',
 'Grocery And Gourmet Food':r'\b(pasta|cookies?|granola|chocolate|almonds?|peanut butter|potato chips)\b',
 'Jewelry':r'\b(earrings?|pendants?|necklaces?|bracelets?)\b'}
BASE=['prefix','segment','dictionary','typed','ensemble']
N=150
load=lambda p:json.loads(p.read_bytes())
def write(p,data):p.write_bytes((json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n').encode())
def key(s):return hashlib.sha256(s.encode()).hexdigest()[:20]
def norm(s):return ' '.join((s or '').casefold().split())
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def clock():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def lock():
    files=[Path('trust/pipeline.py'),Path('trust/worker.py'),OUT/'study.py',OUT/'exclusions.json',Path('data/fields.json'),Path('engine/reports/calibration.json'),Path('specproof/omega.mjs')]
    for directory in ['models','specproof','engine']:
        files+=list(Path(directory).glob('*' if directory=='models' else '*.py'))
    return {f.as_posix():sha(f) for f in files if f.is_file() and not f.name.startswith('test_')}
def connect(source):
    import duckdb
    assert sha(source)==PIN
    db=duckdb.connect(config={'threads':2,'memory_limit':'512MB'})
    db.execute('SET enable_progress_bar=false')
    db.read_parquet(str(source)).create_view('catalog')
    return db

def select(db):
    x=load(OUT/'exclusions.json')
    families=[];index=collections.defaultdict(list);ids=set(x['ids']);heads=set(x['prefix'])
    def remember(f):
        for token in f:index[token].append(len(families))
        families.append(set(f))
    for tokens in x['families']:remember(tokens)
    out=[];skipped=collections.Counter()
    for cat,pat in CATS.items():
        rows=db.execute("""select product_id,product_title from catalog where product_locale='us'
         and length(product_title) between 12 and 240 and regexp_matches(lower(product_title),?)
         order by sha256('specproof-confirmation-frozen'||product_id),product_title limit 10000""",[pat]).fetchall()
        n=0
        for uid,title in rows:
            if key('SpecProof-external-1'+uid) in ids:skipped['id']+=1;continue
            words=re.findall(r'[^\W\d_]+',title.casefold())
            bag=set(map(key,words));head=key(' '.join(words[:4]))
            if len(words)<4 or head in heads:skipped['short_or_family']+=1;continue
            similar=set(j for token in sorted(bag,key=lambda t:len(index[t]))[:int(len(bag)*.22)+1] for j in index[token])
            if any(len(bag&families[j])>=.78*len(bag|families[j]) for j in similar):
                skipped['near']+=1;continue
            fields=['Brand']+(['Color(s)'] if cat=='Office Products' else [])
            out.append(dict(id=uid,category=cat,input_title=title.strip(),input_description='',fields=fields))
            remember(bag);heads.add(head);ids.add(key('SpecProof-external-1'+uid));n+=1
            if n==N:break
        if not n:raise ValueError(cat)
    write(ROOT/'input.json',out)
    return dict(rows=len(out),source=PIN,blinded=sha(ROOT/'input.json'),exclusions=dict(skipped))
def predict(rows):
    from engine.consensus import Consensus,choose
    from engine.ledger import finalize
    from engine.evidence import typed
    from trust.pipeline import prepare,allowed,evaluate_input,segment,draft_fields,review_proposals
    from trust.contract import SCHEMAS
    from copy import deepcopy
    model=Consensus()
    result=[];times=[]
    for row in rows:
        start=time.perf_counter()
        full={**row,'fields':SCHEMAS[row['category']]}
        raw=model.extract(full)
        plan=prepare(row,deepcopy(raw))
        decision=finalize(row,plan,{})
        audit=evaluate_input(row,plan,draft_fields(plan))
        proposals=review_proposals(plan,decision['values'])
        assert allowed(row,decision,audit)
        times.append((time.perf_counter()-start)*1000)
        prior=choose(full,raw,{})['values']
        alt=choose(row,plan,{},'no_calibration')['values']
        no_lock=choose(row,plan,{},'no_lock')['values']
        direct=typed(row)
        for r in decision['records']:
            k=r['field'];f=plan['fields'][k];rawfield=raw['fields'][k]
            candidates=rawfield['candidates']
            seq=max(candidates,key=lambda c:c['sequence'],default=None)
            dictionary=next((c['value'] for c in candidates if c['rule']),None)
            one=segment(row,k,True);title=segment(row,k)
            value=next((v for v,_,s in direct.get(k,[]) if s>=.9),None)
            pred=dict(draft=draft_fields(plan)[k],proposal=proposals[k],prefix=one,segment=title,typed=value,dictionary=dictionary,
                ensemble=value or title or dictionary,sequence=seq['value'] if seq and seq['sequence'] else None,
                ranker=f['learned'],previous=prior[k],no_calibration=alt[k],no_lock=no_lock[k],
                protected=f['rule'],specproof=r['value'])
            result.append(dict(id=row['id'],category=row['category'],field=k,pred=pred,confidence=r['confidence']))
    write(ROOT/'blind.json',result)
    return dict(seal=sha(ROOT/'blind.json'),finished=clock(),median_ms=float(np.median(times)),p95_ms=float(np.percentile(times,95)),elapsed_s=sum(times)/1000)
def stats(rows):
    ids=sorted({x['id'] for x in rows}); idx={x:i for i,x in enumerate(ids)}
    methods=list(rows[0]['pred']);count=len(methods)
    buckets=np.zeros((len(ids),count,3),dtype=int)
    correct={m:set() for m in methods};unknown=collections.Counter()
    for i,r in enumerate(rows):
        for j,m in enumerate(methods):
            v=r['pred'][m]
            if not r['truth']:
                if v:unknown[m]+=1
                continue
            hit=bool(v and norm(v)==norm(r['truth']))
            if hit:correct[m].add(i)
            buckets[idx[r['id']],j]+=[int(hit),int(bool(v)),1]
    def metric(a):return 200*a[...,0]/np.maximum(1,a[...,1]+a[...,2])
    out={};overall=buckets.sum(axis=0)
    for j,m in enumerate(methods):
        hits,emitted,known=map(int,overall[j])
        out[m]=dict(correct=hits,wrong=emitted-hits,known=known,unknown_fills=unknown[m],
            precision=round(hits*100/emitted,2) if emitted else None,recall=round(hits*100/max(1,known),2),
            f1=round(float(metric(overall)[j]),2),coverage=round((emitted+unknown[m])*100/len(rows),2))
    best=max(BASE,key=lambda m:metric(overall)[methods.index(m)])
    rng=np.random.default_rng(7412)
    weights=rng.multinomial(len(ids),[1/len(ids)]*len(ids),size=5000)
    trials=metric((weights@buckets.reshape(len(ids),-1)).reshape(5000,count,3))
    gap=trials[:,methods.index('specproof')]-trials[:,[methods.index(m) for m in BASE]].max(axis=1)
    return dict(products=len(ids),fields=len(rows),best=best,methods=out,
        interval=np.percentile(gap,[2.5,97.5]).round(2).tolist(),
        proposal_interval=np.percentile(trials[:,methods.index('proposal')]-trials[:,[methods.index(m) for m in BASE]].max(axis=1),[2.5,97.5]).round(2).tolist(),
        proposed_delta=dict(gained=len(correct['proposal']-correct[best]),lost=len(correct[best]-correct['proposal'])),
        comparisons={m:dict(gained=len(correct['specproof']-correct[m]),lost=len(correct[m]-correct['specproof'])) for m in methods})
def score(db):
    freeze=load(ROOT/'freeze.json')
    assert freeze['files']==lock() and freeze['sample']['blinded']==sha(ROOT/'input.json')
    seal=load(ROOT/'seal.json')
    assert seal['seal']==sha(ROOT/'blind.json')
    rows=load(ROOT/'blind.json');labels={}
    db.execute('create table selected(uid varchar)')
    db.executemany('insert into selected values (?)',[(r['id'],) for r in load(ROOT/'input.json')])
    for uid,brand,color in db.execute("select product_id,product_brand,product_color from catalog join selected on product_id=uid where product_locale='us'").fetchall():
        assert uid not in labels
        labels[uid]={'Brand':brand,'Color(s)':color}
    vocab=set()
    for line in Path('data/train_large.jsonl').read_bytes().splitlines():
        x=json.loads(line)
        for k,vals in x.get('target_scores',{}).items():
            vocab.update((k,norm(v)) for v in vals if v!='n/a')
    assert vocab
    for r in rows:
        v=norm(labels[r['id']][r['field']])
        r['truth']=v if v not in {'n/a','unknown','none','null'} else ''
        r['known_value']=(r['field'],v) in vocab
    report=stats(rows)
    report['categories']={c:stats([x for x in rows if x['category']==c]) for c in CATS}
    report['values']={name:stats(sub) for name,sub in [('familiar',[x for x in rows if x['truth'] and x['known_value']]),('unfamiliar',[x for x in rows if x['truth'] and not x['known_value']])] if sub}
    conf=[(x['confidence'],int(norm(x['pred']['specproof'])==x['truth'])) for x in rows if x['truth'] and x['confidence'] is not None]
    report['curve']=[dict(cut=t,emitted=len(sub),matches=sum(b for _,b in sub)) for t in [0,.5,.7,.9,.95] if (sub:=[x for x in conf if x[0]>=t])]
    report['brier']=float(np.mean([(a-b)**2 for a,b in conf])) if conf else None
    report.update(seal=seal,freeze=freeze,calls=0,confirmed_unsupported=None)
    write(ROOT/'scored.json',rows);write(ROOT/'results.json',report)
    print(report['products'],report['best'],report['methods'][report['best']],report['methods']['specproof'],report['interval'])
if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('source',type=Path)
    arg.add_argument('--score',action='store_true')
    opts=arg.parse_args()
    ROOT.mkdir(parents=True,exist_ok=True)
    con=connect(opts.source)
    if not opts.score:
        if (ROOT/'freeze.json').exists():raise SystemExit('Use a clean checkout for a new experiment.')
        write(ROOT/'freeze.json',dict(files=lock(),sample=select(con),time=clock()))
        print('Frozen before metadata access')
        write(ROOT/'seal.json',predict(load(ROOT/'input.json')))
    score(con)
