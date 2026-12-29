"""Portable, offline review of the scored fields. Never opens the live database."""
import json,csv
from .dataset import ART,BASE,DATA,NEW,read

def build():
    data={}
    for k in ('natural','challenge','retrospective'):
        docs=read(DATA/'offers.jsonl' if k=='retrospective' else NEW/(k+'.jsonl'))
        predictions=read(ART/(k+'.predictions.jsonl'))
        controls=read(ART/(k+'.guarded.jsonl'))
        trace=json.loads((ART/(k+'.predictions.run.json')).read_text())['trace']
        with (ART/(k+'.fields.csv')).open(encoding='utf-8-sig') as f:
            scored={(x['id'],x['field']):x for x in csv.DictReader(f)}
        items=[]
        for x,doc,control in zip(predictions,docs,controls,strict=True):
            assert x['id']==doc['id']==control['id']
            fields=[]
            for c in x['decision']['records']:
                row=scored.get((str(doc['id']),c['field']))
                if row is None: continue
                fields.append(dict(name=c['field'],v=c['value'],quote=c['evidence'],why=c['reason'],
                    tx=c['history'][0],provenance=c['provenance'],confidence=c['confidence'],alt=c['conflicts'],
                    outcome=row['consensus_result'],base=row['reranked_result'],gold=row['reference'],old=row['specproof'],
                    raw=row['qwen'],guard=control['values'][c['field']]))
            items.append(dict(id=doc['id'],title=doc['input_title'],desc=doc['input_description'],fields=fields,
                        calls=x['review']['calls'],grounding=x['evaluations']['grounding'],trace=trace))
        assert sum(len(r['fields']) for r in items)==len(scored)
        data[k]=items
    text=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
    template=(BASE/'explorer.html').read_text(encoding='utf8')
    (ART/'explorer.html').write_text(template.replace('/*DATA*/{}',text),encoding='utf8')
if __name__=='__main__':build()
