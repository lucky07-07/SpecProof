"""One-way scoring boundary. Seal system, raw records, and final predictions before scoring."""
from pathlib import Path
import csv,json,time,hashlib,sys
from collections import Counter
import numpy as np
from .data import read,ROOT,DATA,RUN,save
from .inference import sha
from .extractor import norm
from .workflow import Catalog, Workflow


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
