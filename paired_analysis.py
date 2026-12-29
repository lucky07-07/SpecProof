"""Exploratory paired F1 analysis. The primary endpoints are in PROTOCOL.md."""
import csv, collections, json
from pathlib import Path
import numpy as np

root = Path(__file__).parent / 'results'
with (root/'fields.csv').open(encoding='utf-8-sig') as f:
    rows = list(csv.DictReader(f))
by = collections.defaultdict(list)
for item in rows:
    by[item['product']].append(item)
idx = np.random.default_rng(4901).integers(len(by),size=(5000,len(by)))
def f1(method):
    groups = ['match','different','missed','unsupported']
    counts = np.array([[sum(x[method+'_result']==v for x in offers) for v in groups] for offers in by.values()])
    a,b,c,d = counts[idx].sum(axis=1).T
    return 2*a/(2*a+2*b+c+d)
scores=f1('specproof')
for method in ['reranked','sequence','qwen']:
    print(method,np.percentile(scores-f1(method),[2.5,97.5]))
losses = [x for x in rows if x['reranked_result']=='match' and x['specproof_result']!='match']
with (root/'lost-fields.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(losses)
