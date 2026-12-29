"""Rescore exported values independently. No application or scorer imports."""
from pathlib import Path
import json,csv,math,itertools,collections,hashlib
import numpy as np

R=Path('v2/reports')
D=Path('v2/data')
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):
    return [json.loads(x) for x in p.read_text(encoding='utf-8-sig').splitlines() if x]
def index(p):
    records=rows(p)
    result={str(x['id']):x for x in records}
    assert len(result)==len(records)
    return result
def clean(s):
    return ' '.join((s or '').casefold().split())
def unexcel(s):return s[1:] if s.startswith(("'=","'+","'-","'@")) else s
def verify(value,target):
    if 'n/a' in target:return 'unsupported' if value else 'blank'
    if not value:return 'missed'
    return 'match' if clean(value) in map(clean,target) else 'different'
def exact(a,b):
    n=int(a+b)
    return min(1,2*sum(math.comb(n,k) for k in range(int(min(a,b))+1))/2**n)
def intervals(v,draw):
    hits,added,wrong,miss,blank=v[draw].sum(axis=1).T
    return dict(f1=2*hits/np.maximum(1,2*hits+added+2*wrong+miss),recall=hits/np.maximum(1,hits+miss+wrong),
                unsupported_rate=added/np.maximum(1,added+blank))
def audit(name):
    hist=name=='retrospective'
    lab=index(Path('data/test.jsonl') if hist else D/(name+'.reference.jsonl'))
    src=index(Path('data/offers.jsonl') if hist else D/(name+'.jsonl'))
    labels={sku:r['target_scores' if hist else 'targets'] for sku,r in lab.items()}
    decisions=index(R/(name+'.predictions.jsonl'))
    guard=index(R/(name+'.guarded.jsonl'))
    assert src.keys()==labels.keys()==decisions.keys()==guard.keys()
    stored=load(R/(name+'.scores.json'))
    methods={**stored['methods'],'guarded':load(R/'guarded.json')[name]}
    checks=collections.Counter()
    records={}
    for sku,item in decisions.items():
        source=src[sku]
        assert not {'target_scores','targets','reference'} & set(source)
        for c in item['decision']['records']:
            if not c['value']:continue
            q=c['evidence']
            assert source[q['source']][q['start']:q['end']]==c['value']
            checks['quotes']+=1
            if c['field'] in labels[sku]:
                checks['quoted_'+verify(c['value'],labels[sku][c['field']])]+=1
    with (R/(name+'.fields.csv')).open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            sku,k=row['id'],row['field']
            target=labels[sku][k]
            assert (sku,k) not in records and unexcel(row['reference'])==' | '.join(target)
            assert unexcel(row['consensus'])==(decisions[sku]['decision']['values'][k] or '')
            results={}
            for m in methods:
                value=guard[sku]['values'][k] if m=='guarded' else unexcel(row[m])
                event=verify(value,target)
                if m!='guarded':assert event==row[m+'_result'],(sku,k,m,value)
                results[m]=event
            records[sku,k]=results
    assert len(records)==stored['fields']==sum(map(len,labels.values()))
    n=len(src)
    assert n==stored['n']
    draws=np.random.default_rng(4901).integers(n,size=(5000,n))
    matrices={};out={};sets={}
    for m,stored_m in methods.items():
        values=np.array([[collections.Counter(records[sku,k][m] for k in labels[sku])[event] for event in
              ('match','unsupported','different','missed','blank')] for sku in src])
        tp,fp,w,miss,z=map(int,values.sum(axis=0))
        perf=values[:,1:4].sum(axis=1)==0
        no_add=values[:,1]==0
        matrices[m]=values,perf,no_add
        sets[m]={key for key,a in records.items() if a[m]=='match'}
        stats=dict(correct=tp,unsupported=fp,different=w,missed=miss,blank=z,perfect=int(perf.sum()),any_additions=int((~no_add).sum()),
               precision=tp/max(tp+fp+w,1),recall=tp/max(tp+w+miss,1),f1=2*tp/max(2*tp+fp+2*w+miss,1),
               unsupported_rate=fp/max(1,z+fp),coverage=(tp+fp+w)/len(records),abstention=(miss+z)/len(records))
        for key,val in stats.items():assert abs(stored_m[key]-val)<1.01e-7,(name,m,key,val,stored_m[key])
        out[m]=stats
    ours=intervals(matrices['consensus'][0],draws)
    good=sets['consensus']
    for m in methods:
        if m=='consensus':continue
        comp=intervals(matrices[m][0],draws)
        pair=methods[m]['paired']
        differences=dict(retained=len(sets[m]&good),lost=len(sets[m]-good),gained=len(good-sets[m]),
            new_unsupported=sum(x[m]=='blank' and x['consensus']=='unsupported' for x in records.values()))
        for k,v in differences.items():assert pair[k]==v
        for k,a in ours.items():
            limits=np.quantile(a-comp[k],[.025,.975])
            assert np.max(np.abs(limits-pair['ci95'][k]))<1e-7,(name,m,k,limits)
        for i,k in enumerate(('perfect','clean'),1):
            a,b=matrices[m][i],matrices['consensus'][i]
            loss,gain=int((a&~b).sum()),int((~a&b).sum())
            assert (loss,gain)==(pair[k]['loss'],pair[k]['gain'])
            assert math.isclose(exact(loss,gain),pair[k]['p'],rel_tol=1e-8)
        out[m]['paired']=pair
    for endpoint in ('perfect','clean'):
        group=sorted([m['paired'][endpoint] for k,m in out.items() if k not in ('guarded','consensus')],key=lambda x:x['p'])
        high=0
        for i,row in enumerate(group):
            high=max(high,min(1,(len(group)-i)*row['p']))
            assert math.isclose(high,row['p_holm'],rel_tol=1e-8)
    calls=sum(d['review']['calls'] for d in decisions.values())
    assert calls==stored['resources']['consensus']['calls']
    return dict(products=n,fields=len(records),methods=out,quote_checks=dict(checks),calls=calls)
def main():
    if not __debug__:raise SystemExit('Assertions are required')
    parts={k:index(D/(k+'.jsonl')) for k in ['development','calibration','natural','challenge']}
    for left,right in itertools.combinations(parts.values(),2):
        assert left.keys().isdisjoint(right)
        def titles(split):return {clean(r['input_title']) for r in split.values()}
        assert titles(left).isdisjoint(titles(right))
    for train in ('train','train_large'):
        for k in ('id','cluster_id'):
            assert {x[k] for x in rows(Path('data/'+train+'.jsonl'))}.isdisjoint(x[k] for x in rows(Path('data/test.jsonl')))
    payload={'disjoint_bestbuy_ids_and_titles':{k:len(p) for k,p in parts.items()},'wdc_train_test_id_cluster_intersections':0}
    for name in ['natural','challenge','retrospective']:
        payload[name]=audit(name)
        print(name,payload[name]['quote_checks'],flush=True)
    print('All 45 method/cohort rows and 42 paired comparisons agree.')
    path=Path('submission/evidence/rescore.json')
    if path.exists():assert load(path)==payload
    else:path.write_text(json.dumps(payload,indent=2),encoding='utf8')
if __name__=='__main__':main()
