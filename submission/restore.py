"""Restore the WDC research inputs from pinned public files without redistributing a corpus."""
import argparse, hashlib, json, sqlite3, shutil, tempfile, urllib.request
from pathlib import Path
from specproof.data import URL,strip,read
ROOT=Path(__file__).resolve().parents[1]
def main():
    if Path.cwd()!=ROOT:raise SystemExit('Run from the project root')
    parser=argparse.ArgumentParser()
    parser.add_argument('--from-dir',type=Path,help='Local folder containing the three original JSONL files')
    a=parser.parse_args()
    manifest=json.loads(Path('engine/data-hashes.json').read_text())
    def checked(dest,data):
        if hashlib.sha256(data).hexdigest()!=manifest[dest.as_posix()]:
            raise ValueError('Unexpected upstream bytes in '+str(dest))
        if not dest.exists():
            with dest.open('xb') as f:f.write(data)
        elif dest.read_bytes()!=data:raise ValueError('Conflicting local data in '+str(dest))
    for name in ('test.jsonl','train.jsonl','train_large.jsonl'):
        dest=Path('data')/name
        if dest.exists():raw=dest.read_bytes()
        elif a.from_dir:raw=(a.from_dir/name).read_bytes()
        else:
            with urllib.request.urlopen(URL+name,timeout=80) as f:raw=f.read(8000000)
        checked(dest,raw)
    inputs=[strip(row) for row in read(Path('data/test.jsonl'))]
    checked(Path('data/offers.jsonl'),''.join(json.dumps(x,ensure_ascii=False)+'\r\n' for x in inputs).encode())
    print('Verified and restored research inputs.')
if __name__=='__main__':main()
