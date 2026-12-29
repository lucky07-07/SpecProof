"""Learn from out-of-fold extraction errors, never from benchmark results."""
import re,json,math
from .data import RUN,DATA,read,strip
from .extractor import MODEL_DIR,SOURCES,norm,shape

def terms(row,k,spans,rule,lex):
    top=spans[0]['p'] if spans else 0
    seen=set()
    for v in [c['value'] for c in spans]+[rule]:
        val=norm(v)
        if not val or val in seen:continue
        seen.add(val)
        hits=[c for c in spans if norm(c['value'])==val]
        p=max([c['p'] for c in hits] or [0])
        title,desc=[norm(row[s]) for s in SOURCES]
        loc=title.find(val)
        vec={'cat':row['category'],'field':k,'class':row['category']+'_'+k,
             'morph':shape(val),'words':len(val.split()),'len':len(val),
             'numeric':val.isdigit(),'hasdigit':any(c.isdigit() for c in val),
             't':loc>=0,'d':val in desc,'location':loc/max(len(title),1),
             'dup':min(4,title.count(val)+desc.count(val)),
             'p':p,'delta':top-p,'consensus':len(hits),
             'uses_title':any(c['pid']==0 for c in hits),
             'from_rules':norm(rule)==val,'agreement':norm(rule)==val and p>0,
             'alternatives':len(spans),'freq':math.log1p(lex.get(val,0))}
        yield (k,v),vec

def train():
    import joblib
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.ensemble import ExtraTreesRegressor
    from sklearn.pipeline import make_pipeline
    rows=read(DATA/'train_large.jsonl')
    lookup={r['id']:r for r in rows}
    samples=[]
    for i in range(3):
        for rid,rules,spans,freq in json.loads((RUN/'cv'/f'{i}.json').read_text()):
            r=lookup[rid]
            for k in rules:
                labels={norm(v) for v in r['target_scores'][k]}
                for (_,v),vec in terms(strip(r),k,spans[k],rules[k],freq[k]):
                    samples.append((vec,(float(norm(v) in labels),float('n/a' in labels))))
    X,y=zip(*samples)
    model=make_pipeline(DictVectorizer(sparse=False), ExtraTreesRegressor(n_estimators=72,
        max_features=.55,max_depth=14,min_samples_leaf=6,random_state=42,n_jobs=1))
    model.fit(X,y)
    joblib.dump(model,MODEL_DIR/'rank.joblib',compress=3)
    print('Out-of-fold candidates',len(samples))

def ranked(model,row,spans,rules,lex):
    data=[item for k in rules for item in terms(row,k,spans[k],rules[k],lex[k])]
    pool={k:[] for k in rules}
    if data:
        ids,X=zip(*data)
        for (k,v),(match,absent) in zip(ids,model.predict(X)):
            pool[k].append(dict(value=v,support=round(float(match),4),absent=round(float(absent),4)))
    for vs in pool.values():vs.sort(key=lambda c:-c['support'])
    return pool
if __name__=='__main__':train()
