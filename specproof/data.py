"""Pin the two public files. Only this module and the offline scorer open test labels."""
import json, hashlib, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
RUN = ROOT / 'runs'
URL = 'https://raw.githubusercontent.com/wbsg-uni-mannheim/wdc-pave/main/data/processed_datasets/wdc_with_all_attributes/'
def read(path):
    return [json.loads(x) for x in path.read_text(encoding='utf8').splitlines() if x]
def save(path, records):
    path.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in records),encoding='utf8')
def fetch(name):
    path=DATA/(name+'.jsonl')
    raw=path.read_bytes() if path.exists() else urllib.request.urlopen(URL+path.name, timeout=60).read()
    digest=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    pin={'test':'8d182910d5f6755978fa4ba083613370cd974b2d','train':'310b21933ba7d54ff557fcd3a74edd02f61eb65a'}
    pin['train_large']='5906d8f30f28bc04163f89d94d2f25b7a0992dbf'
    if name in pin and pin[name]!=digest: raise ValueError(f'Upstream changed: {name} {digest}')
    path.write_bytes(raw)
    print(name,digest,len(read(path)))
    return read(path)
def strip(r):
    return {**{k:r[k] for k in ['id','category','input_title','input_description']},'fields':sorted(r['target_scores'])}
if __name__=='__main__':
    DATA.mkdir(exist_ok=True)
    RUN.mkdir(exist_ok=True)
    train=fetch('train')
    test=fetch('test')
    schemas={r['category']:sorted(r['target_scores']) for r in train}
    for r in train+test:
        if sorted(r['target_scores'])!=schemas[r['category']]: raise ValueError('Unexpected field set')
    (DATA/'fields.json').write_text(json.dumps(schemas,indent=2),encoding='utf8')
    for key in ['id','cluster_id']:
        if {r[key] for r in test}&{r[key] for r in train}: raise ValueError('Overlap')
    assert len(test)==354 and len(set(r['id'] for r in test))==354
    save(DATA/'offers.jsonl',map(strip,test))
    if __import__('sys').argv[1:]==['--large']:
        large=fetch('train_large')
        for key in ['id','cluster_id']:
            if {r[key] for r in test}&{r[key] for r in large}:raise ValueError('Train/test overlap')
