"""Publish product-paired outcomes without copying US catalog titles or field values."""
import json
from .study import key, norm, ROOT, OUT, load
def main():
    coded=[]
    for r in load(ROOT/'scored.json'):
        def label(v):
            if not r['truth']:return 'unlabeled_fill' if v else 'unknown'
            return 'correct' if v and norm(v)==r['truth'] else 'wrong' if v else 'abstain'
        coded.append(dict(product=key(r['id']),field=r['field'],category=r['category'],
            familiar=r['known_value'] if r['truth'] else None,confidence=r['confidence'],
            outcome={k:label(v) for k,v in r['pred'].items()}))
    (OUT/'outcomes.jsonl').write_bytes(''.join(json.dumps(x,sort_keys=True)+'\n' for x in coded).encode())
if __name__=='__main__':main()
