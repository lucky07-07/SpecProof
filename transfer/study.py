"""Forward-only external benchmark. Run as python -m transfer.study freeze then run, or reproduce."""
from pathlib import Path
import csv, re, hashlib, json, datetime, time, sys, urllib.request
from collections import Counter,defaultdict
from specproof.data import read,DATA
from specproof.inference import MODEL,query,local
from v2 import observe
from v2.challenger import guarded_rules
from v2.runtime import ART,Runner,Ledger,hashes
from v2.evidence import typed
from v2.consensus import choose
from trust.worker import SelectedFields
from trust.contract import Product

BASE=Path('transfer')
HOME=Path('trust/state/final')
SRC='https://raw.githubusercontent.com/wbsg-uni-mannheim/SelfRefinement4ExtractGPT/6fbfdf3a64021db217127a234f107836c92a07e9/data/processed_datasets/oa-mine/'
def sha(b):return hashlib.sha256(b).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def write(p,obj):
    with p.open('x',encoding='utf8') as f:json.dump(obj,f,indent=2,ensure_ascii=False)
def norm(s):return ' '.join((s or '').casefold().split())
def schema(c,attrs):
    grocery=c in ['Breakfast Cereal','Coffee','Tea','Vitamin']
    cat='Grocery And Gourmet Food' if grocery else 'Office Products'
    pairs={'Brand':'Brand','Pack size':'Pack Quantity'}
    if grocery:pairs.update({'Flavor':'Flavor','Net content':'Size/Weight','Container':'Packing Type','Container type':'Packing Type'})
    else:pairs.update({'Color':'Color(s)','Material':'Material','Closure':'Closure','Closure type':'Closure','Volume':'Capacity'})
    return cat,{k:v for k,v in pairs.items() if k in attrs}
def source(part):
    f=HOME/(part+'.jsonl')
    if not f.exists():f.write_bytes(urllib.request.urlopen(SRC+f.name,timeout=60).read())
    return f
def digest():
    assert hashes()==json.loads((ART/'policy-lock.json').read_text())['hashes']
    files=['transfer/PROTOCOL.md','transfer/study.py','trust/worker.py','v2/challenger.py','data/fields.json','v2/reports/policy-lock.json','v2/reports/model.json']
    return {**{p:sha(Path(p).read_bytes()) for p in files},'product_validator':sha(Path('trust/contract.py').read_text(encoding='utf-8-sig').split('class Request')[0].encode())}
def lexicon(train):
    terms=defaultdict(lambda:defaultdict(set))
    for r in train:
        for k,variants in r['target_scores'].items():
            for v in variants:
                if norm(v) not in ('n/a',''):terms[r['category']][k].add(v)
    return terms
def longest(text,words):
    matches=[]
    for word in words:
        found=re.search(r'(?<!\w)'+r'\s+'.join(map(re.escape,word.split()))+r'(?!\w)',text,re.I)
        if found:matches.append((-len(found[0]),found.start(),found[0]))
    return min(matches)[-1] if matches else None
def evaluate(train,test,path):
    lex=lexicon(train)
    used={norm(r['input']) for r in train}
    for f in [DATA/'train_large.jsonl',DATA/'test.jsonl',*(Path('v2/data')/(k+'.jsonl') for k in ('natural','challenge','development','calibration'))]:
        used.update(norm(x['input_title']) for x in read(f))
    samples=[];docs=[];native=0;maps={}
    for category in sorted(lex):
        cat,projection=schema(category,lex[category])
        maps[category]=[cat,projection]
        assert len(projection)==len(set(projection.values()))
        subset=sorted((x for x in test if x['category']==category),key=lambda r:sha(('SpecProof-01|'+norm(r['input'])).encode()))
        taken=0
        for x in subset:
            key=norm(x['input'])
            if key in used or not key or len(x['input'])>400:continue
            used.add(key)
            data=dict(id=sha(key.encode())[:20],input_title=x['input'],input_description='',fields=list(projection.values()))
            try:Product(category=category,**data);native+=1
            except ValueError:pass
            docs.append(Product(category=cat,**data).source());samples.append(x)
            taken+=1
            if taken==6:break
    write(path/'inputs.json',docs)
    observe.ROOT=path
    monitor=observe.Monitor(False)
    db=Ledger(path/'runs.sqlite')
    job=db.create(docs,'transfer')
    try:
        with local(1) as host:
            model=next(m for m in query(host,'tags')['models'] if m['name']==MODEL)
            assert model['digest']==json.loads((ART/'model.json').read_text())['digest']
            runner=Runner(db,monitor,host)
            runner.system=SelectedFields(runner.system)
            started=time.monotonic()
            runner.run(job,'stage')
            elapsed=time.monotonic()-started
    finally:monitor.close()
    run=db.info(job)
    write(path/'workflow.json',run)
    assert run['state']=='done',run['state']
    predictions=[]
    for x,src,item in zip(samples,docs,db.rows('SELECT * FROM items WHERE job=? ORDER BY rowid',job),strict=True):
        assert src['id']==item['id']
        plan,review,final,assessment=[json.loads(item[k]) for k in ('draft','review','decision','assessment')]
        assert db.replay(job,src)==final['values']
        assert all(assessment[k]['score']==1 for k in ('schema','evidence','readback'))
        full={**src,'fields':Product(id=src['id'],category=src['category'],input_title=src['input_title']).fields}
        typed_pool=typed(full)
        legacy=runner.system.engine.model.engine.scan(full)[0]
        guarded=guarded_rules(full)
        direct={k:next((v for v,role,strength in typed_pool[k] if strength>=.9),None) for k in src['fields']}
        mapped=maps[x['category']][1]
        dictionary={v:longest(x['input'],lex[x['category']][k]) for k,v in mapped.items()}
        methods={'typed':direct,'guarded':guarded,'original_rules':legacy,'training_dictionary':dictionary,
            'dictionary_guarded':{k:dictionary[k] or guarded[k] for k in src['fields']},
            'ranker':{k:f['before'] for k,f in plan['fields'].items()},
            'no_advice':choose(src,plan,review['advice'],'no_llm')['values'],'specproof':final['values']}
        predictions.append(dict(methods=methods,review=review))
    write(path/'sealed.json',predictions)
    results=defaultdict(Counter);out=[];positives=0;changed=0;calls=tokens=0;status=Counter()
    for row,doc,pred in zip(samples,docs,predictions,strict=True):
        gold=row['target_scores'];positives+=sum(bool(t) and 'n/a' not in t for t in gold.values())
        status[pred['review']['status']]+=1;calls+=pred['review']['calls'];tokens+=pred['review']['tokens']
        for k,v in maps[row['category']][1].items():
            labels={norm(x) for x in gold.get(k,{}) if x!='n/a'}
            item=dict(id=doc['id'],category=row['category'],field=k,annotated=bool(labels))
            selections={}
            for m,values in pred['methods'].items():
                value=norm(values.get(v))
                state=('match' if value in labels else 'wrong' if value else 'miss') if labels else ('extra' if value else 'blank')
                results[m][state]+=1
                results[m]['unquoted']+=int(bool(value) and value not in norm(row['input']))
                item[m]=state;selections[m]=value
            changed+=selections['specproof']!=selections['no_advice']
            item['advice_changed']=selections['specproof']!=selections['no_advice']
            item['ranker_changed']=selections['specproof']!=selections['ranker']
            out.append(item)
    for m,c in results.items():
        hit=c['match'];n=hit+c['wrong']+c['miss']
        c.update(dict(projected=len(out),annotated=n))
        c['accuracy']=(hit+c['blank'])/len(out)
        c['present_accuracy']=hit/n
        c['f1']=2*hit/(n+hit+c['wrong']+c['extra'])
        c['original_positive_coverage']=hit/positives
        c['gained_by_specproof']=sum(t['specproof']=='match' and t[m]!='match' for t in out)
        c['lost_by_specproof']=sum(t['specproof']!='match' and t[m]=='match' for t in out)
    stages=db.rows('SELECT id FROM staged WHERE job=?',job)
    stats=dict(utc=now(),source=SRC,test_sha256=sha(source('test').read_bytes()),training_count=len(train),
        category_maps=maps,native_accepted=native,products=len(docs),projected_fields=len(out),original_positive_fields=positives,
        selective_calls=calls,tokens=tokens,status=status,advice_changed=changed,methods=dict(results),ranker_changes=sum(t['ranker_changed'] for t in out),
        staged=len(stages),duplicate_rows=len(stages)-len({t['id'] for t in stages}),elapsed_seconds=elapsed,
        verified=len(predictions),trace=run['trace'],receipt=run['receipt'],events=run['events'],sealed=sha((path/'sealed.json').read_bytes()))
    write(path/'scores.json',stats)
    write(path/'fields.json',out)
    print('completed',len(docs),len(out),'calls',calls,'verified',len(stages),flush=True)
def main(mode):
    if not __debug__:raise ValueError('Assertions required')
    HOME.mkdir(exist_ok=True,parents=True)
    f=BASE/'lock.json'
    train=source('train')
    assert sha(train.read_bytes())=='6496adff0f33668e53471a2195fbde1c48c98b248d13dd588b8dcdcac814539b'
    if mode not in ('freeze','run'):raise ValueError('Choose freeze or run')
    if mode=='freeze':
        if source_exists():raise ValueError('Already accessed test file')
        write(f,dict(utc=now(),hashes=digest(),url=SRC));return
    assert json.loads(f.read_text())['hashes']==digest()
    folder=HOME/('trial-'+str(time.time_ns()))
    folder.mkdir()
    test=source('test')
    if (BASE/'scores.json').exists():assert sha(test.read_bytes())==json.loads((BASE/'scores.json').read_text())['test_sha256']
    print('study',folder,sha(test.read_bytes()),flush=True)
    evaluate(read(train),read(test),folder)
def source_exists():return (HOME/'test.jsonl').exists()
if __name__=='__main__':main(sys.argv[1])
