"""One-way scoring boundary. Seal system, raw records, and final predictions before scoring."""
from pathlib import Path
import csv,json,time,hashlib,sys
from collections import Counter
import numpy as np
from .data import read,ROOT,DATA,RUN,save
from .inference import sha
from .extractor import norm
from .workflow import Catalog, Workflow
from .observe import Monitor

METHODS=['rules','sequence','reranked','qwen','literal','review','specproof']
def classify(v,target):
    if 'n/a' in target:return 'unsupported' if v else 'blank'
    if not v:return 'missed'
    return 'match' if norm(v) in {norm(x) for x in target} else 'different'
def summarize(c):
    tp,wrong,missed,bad,blank=c
    def ratio(x,y):return round(float(x/max(y,1)),6)
    return dict(match=int(tp),different=int(wrong),missed=int(missed),unsupported=int(bad),blank=int(blank),
      absence_rate=ratio(bad,bad+blank),recall=ratio(tp,tp+wrong+missed),
      precision=ratio(tp,tp+wrong+bad),f1=ratio(2*tp,2*tp+2*wrong+missed+bad))
def interval(diff,denom,idx):
    vals=diff[idx].sum(1)/np.maximum(denom[idx].sum(1),1)
    return np.round(np.percentile(vals,[2.5,97.5]),6).tolist()
def compare(examples,gold):
    if len(examples)!=len(gold) or {r['id'] for r in examples}!=set(gold):raise ValueError('Product coverage error')
    counts={k:[] for k in METHODS}
    categories=[]
    matches={k:set() for k in METHODS}
    timing=Counter()
    audit=[]
    for r in examples:
        rid=r['id']
        categories.append(gold[rid]['category'])
        target=gold[rid]['target_scores']
        for method in METHODS:
            pred=r['predictions'][method]
            if set(pred)!=set(target):raise ValueError('Field coverage error')
            outcome={k:classify(v,target[k]) for k,v in pred.items()}
            matches[method].update((rid,k) for k,v in outcome.items() if v=='match')
            c=Counter(outcome.values())
            counts[method].append([c[k] for k in ['match','different','missed','unsupported','blank']])
        timing.update(r['times'])
        for k,labels in target.items():
            audit.append({'product':rid,'field':k,'category':categories[-1],'labels':' | '.join(labels),
                          **{m:r['predictions'][m][k] for m in METHODS},
                          **{m+'_result':classify(r['predictions'][m][k],labels) for m in METHODS}})
    counts={k:np.array(v) for k,v in counts.items()}
    indices=np.random.default_rng(4901).integers(len(examples),size=(5000,len(examples)))
    ours=counts['specproof']
    out={}
    for k,a in counts.items():
        out[k]=summarize(a.sum(0))
        out[k]['products_with_additions']=int((a[:,3]>0).sum())
        out[k]['fully_exact']=int((a[:,1:4].sum(1)==0).sum())
        out[k]['categories']={cat:summarize(a[np.array(categories)==cat].sum(0)) for cat in sorted(set(categories))}
        if k!='specproof':
            out[k]['paired']=dict(lost=len(matches[k]-matches['specproof']),gained=len(matches['specproof']-matches[k]),
                recall_delta_ci=interval(ours[:,0]-a[:,0],a[:,:3].sum(1),indices),
                absence_delta_ci=interval(ours[:,3]-a[:,3],a[:,3:].sum(1),indices))
    d,v=timing['draft_ms'],timing['review_ms']
    tr,te,tk=timing['rules_ms'],timing['extract_ms'],timing['rank_ms']
    for k,ms in zip(METHODS,[tr,te-tr,te+tk,d,d+timing['literal_ms'],d+v,d+v+te+tk+timing['literal_ms']+timing['resolve_ms']]):
        out[k]['summed_ms']=round(ms,2)
    return out,audit

def seal():
    files=[ROOT/'PROTOCOL.md',ROOT/'package-lock.json',ROOT/'requirements-lock.txt',DATA/'offers.jsonl',DATA/'train_large.jsonl',
          DATA/'test.jsonl',*sorted((ROOT/'specproof').glob('*.py')),*sorted((ROOT/'specproof').glob('*.mjs')),*sorted((ROOT/'models').glob('*'))]
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}

def run(hosted,keys,kill):
    rows=read(DATA/'offers.jsonl')
    if len(rows)!=354:raise ValueError('Require all 354 offers')
    from .inference import __file__ as script
    code=hashlib.sha256(Path(script).read_bytes()).hexdigest()
    all_cache=[]
    for r in rows:
        cache=json.loads((RUN/'blinded'/f"{r['id']}.json").read_text())
        if cache['key']!=sha([r,cache['digest'],code]) or cache['id']!=r['id']:raise ValueError('Invalid input binding')
        all_cache.append(cache)
    if len({r['digest'] for r in all_cache})!=1:raise ValueError('Mixed models')
    report=ROOT/'results'
    report.mkdir(exist_ok=True)
    if (report/'summary.json').exists():raise ValueError('Preserve the first evaluation. Use a new workspace for reruns.')
    state=seal()
    state['drafts_and_reviews']=sha(all_cache)
    (report/'frozen.json').write_text(json.dumps(state,indent=2))
    save(report/'inference.jsonl',all_cache)
    monitor=Monitor(hosted,keys)
    store=Catalog(RUN/'benchmark.sqlite')
    try:
        flow=Workflow(store,monitor)
        job=store.create(rows,'benchmark')
        print('Omega',job,flush=True)
        flow.run(job,'stage' if kill else None)
        info=store.info(job)
        records=[]
        for item in store.rows('SELECT * FROM items WHERE job=? ORDER BY rowid',job):
            model=[json.loads(item[x]) for x in ('draft','review')]
            data=json.loads(item['decision'])
            data['times'].update(draft_ms=model[0]['ms'],review_ms=model[1]['ms'])
            records.append(dict(id=json.loads(item['source'])['id'],assessment=json.loads(item['assessment']),**data))
        save(report/'decisions.jsonl',records)
        if state!={**seal(),'drafts_and_reviews':sha(all_cache)}:raise ValueError('Code changed during run')
        state['predictions']=sha(records)
        (report/'frozen.json').write_text(json.dumps(state,indent=2))
        print('Sealed',len(records),'products before scoring',flush=True)
        gold={r['id']:r for r in read(DATA/'test.jsonl')}
        scores,audit=compare(records,gold)
        if len(audit)!=5465:raise ValueError('Coverage incomplete')
        with (report/'fields.csv').open('w',encoding='utf-8-sig',newline='') as file:
            writer=csv.DictWriter(file,fieldnames=list(audit[0]))
            writer.writeheader()
            for row in audit:writer.writerow({k:("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for k,v in row.items()})
        hosted_checks=[dict(id=r['id'],**r['assessment']['grounding']) for r in records if r['assessment']['grounding']['status']!='outside_sample']
        with monitor.span('score',job=job) as span:
            trace=f'{span.context.trace_id:032x}'
            evaluations=[]
            for r in records:
                p=r['predictions']['specproof']
                absent=[k for k,v in gold[r['id']]['target_scores'].items() if 'n/a' in v]
                result=monitor.equal([k for k in absent if p[k]],[])
                evaluations.append(dict(id=r['id'],**result))
            for method,score in scores.items():
                for k in ['match','unsupported','recall','f1','precision']:
                    span.set_attribute('specproof.'+method+'.'+k,score[k])
        save(report/'fi-local.jsonl',evaluations)
        timings=[m[t] for m in all_cache for t in ('draft','review')]
        starts=[m['started'] for m in timings if 'started' in m]
        wall=max(m['started']+m['ms']/1000 for m in timings if 'started' in m)-min(starts)
        summary=dict(products=len(records),fields=len(audit),methods=scores,job=info,grounding=hosted_checks,
            scoring_trace=trace,scoring_receipt=monitor.confirm(trace),fi_measured=sum(r['status']=='measured' for r in evaluations),
            fi_no_additions=sum(r.get('score')==1 for r in evaluations),model=all_cache[0]['model'],calls=sum(r['calls'] for r in timings),
            inference_status=dict(Counter(x['status'] for x in timings)),inference_wall_seconds=round(wall,2))
        (report/'summary.json').write_text(json.dumps(summary,indent=2))
        print(json.dumps({m:[s['match'],s['unsupported'],s['f1'],s.get('paired')] for m,s in scores.items()}))
    finally:monitor.close()
if __name__=='__main__':run('--hosted' in sys.argv,'..' if '--keys-parent' in sys.argv else None,'--kill' in sys.argv)
