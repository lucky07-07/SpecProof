"""Out-of-fold training predictions. No test inputs or labels used."""
import json, random, time
from .data import DATA, RUN, read, strip
from .extractor import Engine, fit, norm
def main():
    rows=read(DATA/'train_large.jsonl')
    random.Random(42).shuffle(rows)
    path=RUN/'cv'
    path.mkdir(exist_ok=True,parents=True)
    for fold in range(3):
        out=path/f'{fold}.json'
        if out.exists():continue
        start=time.time()
        fit([r for i,r in enumerate(rows) if i%3!=fold],path)
        engine=Engine(path)
        pred=[]
        for r in rows[fold::3]:
            x=strip(r)
            rules,spans,lex=engine.scan(x)
            freq={k:{norm(v):lex[k].get(norm(v),0) for v in [rules[k]]+[c['value'] for c in spans[k]] if v} for k in rules}
            pred.append([r['id'],rules,spans,freq])
        del engine
        out.write_text(json.dumps(pred))
        print('Fold',fold,len(pred),int(time.time()-start),flush=True)
if __name__=='__main__':main()
