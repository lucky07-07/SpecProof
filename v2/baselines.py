"""Collect original drafts and reviews. Raw outputs stay sealed from the development path."""
from .dataset import *
from specproof.inference import MODEL
import time
if __name__=='__main__':
    import specproof.inference as inf
    manifest=dict(input={s:hashlib.sha256((NEW/(s+'.jsonl')).read_bytes()).hexdigest() for s in ['natural','challenge']},model=MODEL,inference=hashlib.sha256(Path(inf.__file__).read_bytes()).hexdigest(),protocol=hashlib.sha256((BASE/'PROTOCOL.md').read_bytes()).hexdigest())
    file=ART/'baseline-lock.json'
    if file.exists():assert json.loads(file.read_text())==manifest
    else:file.write_text(json.dumps(manifest,indent=2))
    with local(3) as host:
        for s in ('natural','challenge'):
            print('Raw collection',s,flush=True)
            collect(host,read(NEW/(s+'.jsonl')),WORK/'raw')
