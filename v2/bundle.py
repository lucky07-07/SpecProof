"""Assemble a new experiment directory or a private research snapshot. Never copy user runs."""
from pathlib import Path
import argparse, json, hashlib, sqlite3, zipfile, shutil
from contextlib import closing
from .dataset import ART,WORK,ROOT,BASE,NEW,read

def checked_files():
    manifest=json.loads((BASE/'v1-manifest.json').read_text())
    for name,digest in manifest.items():
        if name.startswith('runs/'):continue
        p=ROOT/name
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError('Legacy file changed: '+name)
        yield p
    for name in ('.gitignore','package.json','package-lock.json','requirements-lock.txt',
                 'validate_results.py','paired_analysis.py','README.md','PROTOCOL.md','RESULTS.md',
                 'ARCHITECTURE.md','RESEARCH.md','EXPERIMENTS.md','BENCHMARK_RESULTS.md','ERROR_ANALYSIS.md'):
        if (ROOT/name).is_file():yield ROOT/name
    for pattern in ('*.py','*.md','*.mjs','*.html','.gitignore','example.json','v1-manifest.json'):
        yield from BASE.glob(pattern)
    yield from NEW.glob('*.annotation.json')
    if (NEW/'products.json.gz').exists():yield NEW/'products.json.gz'
    for name in ('calibration.json','baseline-lock.json','policy-lock.json','reference-lock.json'):
        yield ART/name

def experiment(dest):
    dest.mkdir(parents=True,exist_ok=False)
    for f in checked_files():
        target=dest/f.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(f,target)
    print('Trial workspace',dest)

def snapshot(dest):
    # Only allow the three sealed public jobs. No arbitrary live records or environment files.
    jobs={json.loads(f.read_text())['id'] for f in ART.glob('*.predictions.run.json')}
    db=WORK/'consensus.sqlite'
    with closing(sqlite3.connect(db)) as c:
        if len(jobs)!=3 or {r[0] for r in c.execute('SELECT id FROM jobs')}!=jobs:
            raise ValueError("Use a separate workspace for live data.")
        for table in ('items','staged','events','journal'):
            if not {r[0] for r in c.execute('SELECT DISTINCT job FROM '+table)}<=jobs:
                raise ValueError("Non-benchmark data")
        if c.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()[0]:
            raise ValueError("Database busy")
    sources=set(checked_files())|{db,WORK/'spans.jsonl'}
    for k in ('natural','challenge'):
        sources.update(WORK/'raw'/(str(x['id'])+'.json') for x in read(NEW/(k+'.jsonl')))
    sources.update(NEW.glob('*.jsonl'))
    for ext in ('*.json','*.jsonl','*.csv','explorer.html'):
        sources.update(ART.glob(ext))
    known=[(ROOT.parent/n).read_bytes().strip() for n in ('apikey.env','secretkey.env') if (ROOT.parent/n).is_file()]
    files={}
    for f in sorted(sources):
        rel=f.relative_to(ROOT).as_posix()
        if f.resolve()!=f or f.suffix=='.env' or any(k and k in f.read_bytes() for k in known):
            raise ValueError('Unsafe archive member '+rel)
        files[rel]=hashlib.sha256(f.read_bytes()).hexdigest()
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name in files:z.write(ROOT/name,'SpecProof/'+name)
        z.writestr('SpecProof/SHA256.json',json.dumps(files,indent=2))
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        for name,digest in files.items():
            assert hashlib.sha256(z.read('SpecProof/'+name)).hexdigest()==digest
    print('Verified',len(files),'members',dest,dest.stat().st_size,'bytes')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--trial',type=Path)
    group.add_argument('--snapshot',type=Path)
    args=parser.parse_args()
    if args.trial:experiment(args.trial.resolve())
    else:snapshot(args.snapshot.resolve())
