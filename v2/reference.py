"""Reference-only path. No inference module imports these labels."""
from .dataset import NEW,KEYS,read,save
import json,re
def visible(offer,phrase):
    text=offer['input_title']+'\n'+offer['input_description']
    m=re.search(r'(?<!\w)'+re.escape(phrase)+r'(?!\w)',text,re.I)
    return m[0] if m else None
def build(split):
    meta=read(NEW/(split+'.metadata.jsonl'))
    ledger=json.loads((NEW/(split+'.annotation.json')).read_text(encoding='utf8'))
    assert len(meta)==len(ledger)
    gold=[]
    for n,(r,labels) in enumerate(zip(meta,ledger)):
        x=r['offer']
        color,pack,pages=labels
        # Title review supplied suffix indicator. No predicted value is used in reference construction.
        if color=='*':color=x['input_title'].split(' - ')[-1].strip()
        if r['transform']=='contradictory':pack=None
        fields=[visible(x,r['manufacturer']),color,visible(x,r['model']),pack,pages]
        truth={}
        for k,v in zip(KEYS,fields):
            if v:
                assert all(t.casefold() in (x['input_title']+' '+x['input_description']).casefold() for t in v.split('|')),(n,k,v)
            truth[k]=dict.fromkeys(v.split('|'),1) if v else {'n/a':1}
        gold.append(dict(id=x['id'],targets=truth,kind=r['transform'],leaf=r['leaf']))
    save(NEW/(split+'.reference.jsonl'),gold)
if __name__=='__main__':
    import sys
    for split in sys.argv[1:]:build(split)
