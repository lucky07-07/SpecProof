"""Paired scoring at the product level. No labels are available to Omega."""
from .dataset import *
from specproof.extractor import norm
import numpy as np
from scipy.stats import binomtest
from collections import Counter

def classify(v,truth):
    if 'n/a' in truth:return 'unsupported' if v else 'blank'
    if not v:return 'missed'
    return 'match' if norm(v) in {norm(x) for x in truth} else 'different'

def count(vector):
    tp,bad,diff,miss,blank=vector
    def ratio(n,d):return np.divide(n,np.maximum(1,d))
    return {'precision':ratio(tp,tp+bad+diff),'recall':ratio(tp,tp+diff+miss),
        'f1':ratio(2*tp,2*tp+bad+2*diff+miss),'unsupported_rate':ratio(bad,bad+blank),
        'coverage':ratio(tp+bad+diff,tp+bad+diff+miss+blank)}

def paired(a,b):
    drops=int(np.sum(a & ~b))
    gains=int(np.sum(~a & b))
    return dict(loss=drops,gain=gains,p=float(binomtest(drops,drops+gains,.5).pvalue) if drops+gains else 1.)
def reliability(rows):
    if not rows:return {'n':0,'ece':None,'brier':None,'bins':[]}
    p,y=np.asarray(rows).T
    bins=[]
    ece=0.
    for i in range(10):
        mask=np.minimum((p*10).astype(int),9)==i
        if not mask.any():continue
        bins.append(dict(bin=i,n=int(mask.sum()),accuracy=float(y[mask].mean()),confidence=float(p[mask].mean())))
        ece+=mask.mean()*abs(y[mask].mean()-p[mask].mean())
    return dict(n=len(p),ece=float(ece),brier=float(np.mean((p-y)**2)),bins=bins)

def summarize(samples):
    methods=list(samples[0]['pred']) 
    perfect={}
    no_add={}
    outcomes={}
    exact={}
    details={}
    for method in methods:
        correct=set()
        obs=[]
        per=[]
        for i,s in enumerate(samples):
            vals=s['pred'][method]
            actual=s['truth']
            if not set(actual)<=set(vals):raise ValueError('Missing decision')
            flags={k:classify(vals[k],t) for k,t in actual.items()}
            correct.update((s['id'],k) for k,value in flags.items() if value=='match')
            a=Counter(flags.values())
            per.append([a[n] for n in ('match','unsupported','different','missed','blank')])
            obs.append(flags)
        outcomes[method]=v=np.array(per)
        exact[method]=correct
        perfect[method]=v[:,1:4].sum(1)==0
        no_add[method]=v[:,1]==0
        stats={k:round(float(x),7) for k,x in count(v.sum(0)).items()}
        tp,bad,diff,miss,blank=map(int,v.sum(0))
        stats.update(correct=tp,unsupported=bad,different=diff,missed=miss,blank=blank,abstention=round(1-stats['coverage'],7),
            perfect=int(perfect[method].sum()),any_additions=int(sum(~no_add[method])))
        details[method]=stats
    idx=np.random.default_rng(4901).integers(len(samples),size=(5000,len(samples)))
    def bootstrap(m):return count(outcomes[m][idx].sum(axis=1).T)
    current=bootstrap('consensus')
    for m in methods:
        if m=='consensus':continue
        comp=bootstrap(m)
        base=exact[m]
        ours=exact['consensus']
        errors=sum(1 for x in samples for k,t in x['truth'].items()
               if classify(x['pred'][m][k],t)=='blank' and classify(x['pred']['consensus'][k],t)=='unsupported')
        details[m]['paired']=dict(retained=len(base&ours),lost=len(base-ours),gained=len(ours-base),new_unsupported=errors,
            perfect=paired(perfect[m],perfect['consensus']),clean=paired(no_add[m],no_add['consensus']),
            ci95={k:[round(float(x),7) for x in np.percentile(current[k]-comp[k],[2.5,97.5])] for k in ('f1','recall','unsupported_rate')})
    for event in ('perfect','clean'):
        tests=sorted([s['paired'][event] for s in details.values() if 'paired' in s],key=lambda t:t['p'])
        upper=0
        for i,test in enumerate(tests):
            upper=max(upper,min(1,test['p']*(len(tests)-i)))
            test['p_holm']=upper
    cal={}
    for attr in ('raw','confidence'):
        accepted=[];pool=[]
        for x in samples:
            for r in x['records']:
                k=r['field']
                if k not in x['truth']:continue
                target=x['truth'][k]
                if r['value']:accepted.append((r[attr],int(classify(r['value'],target)=='match')))
                for c in r['candidates']:
                    if c['check']=='supported':
                        pool.append((c[attr],int(classify(c['value'],target)=='match')))
        cal[attr]=dict(accepted=reliability(accepted),candidates=reliability(pool))
    active=[(r['confidence'],int(classify(r['value'],x['truth'][r['field']])=='match')) for x in samples for r in x['records'] if r['field'] in x['truth'] and r['value']]
    total=sum(len(x['truth']) for x in samples)
    curve=[]
    for threshold in [0,.5,.6,.7,.8,.9,.95,.98,.99]:
        kept=[y for p,y in active if p>=threshold]
        curve.append(dict(threshold=threshold,n=len(kept),coverage=len(kept)/total,accuracy=sum(kept)/len(kept) if kept else None))
    return dict(n=len(samples),fields=total,methods=details,calibration=cal,coverage_curve=curve)
