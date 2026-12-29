"""Create an integrity-checked operator snapshot from the sealed research bundle."""
from pathlib import Path
import argparse, hashlib, json, zipfile
from .contract import ROOT,HERE

def assemble(base,destination):
    roots=['docs','screens','ui','dist','tests']
    allowed={p for folder in [HERE]+[HERE/r for r in roots] for p in folder.iterdir() if p.is_file()
             and (p.suffix in {'.py','.json','.mjs','.js','.yaml','.html','.css','.svg','.png','.md'} or p.name in ('.gitignore','.env.example','Dockerfile','Dockerfile.dockerignore'))}
    allowed.update([ROOT/'Start-SpecProof.ps1',ROOT/'PLATFORM.md'])
    for path in allowed:
        if path.is_symlink() or not path.is_relative_to(ROOT):raise ValueError('Only allowlisted project assets can be packaged')
    checks=[(ROOT.parent/k).read_bytes().strip() for k in ('apikey.env','secretkey.env') if (ROOT.parent/k).exists()]
    checks.extend(p.read_bytes().strip() for p in (HERE/'state').rglob('api.key'))
    prefix='SpecProof/'
    with zipfile.ZipFile(base) as source:
        inventory=json.loads(source.read(prefix+'SHA256.json'))
        for name,h in inventory.items():
            if '..' in name.split('/') or name.startswith(('/','runs/','trust/')) or Path(name).is_absolute():
                raise ValueError('Unexpected source member')
            if hashlib.sha256(source.read(prefix+name)).hexdigest()!=h:raise ValueError('Changed research bundle')
        files={p.relative_to(ROOT).as_posix():p for p in allowed}
        for name,p in files.items():inventory[name]=hashlib.sha256(p.read_bytes()).hexdigest()
        if set(json.loads((HERE/'dist/manifest.json').read_text()))!={p.name for p in (HERE/'ui').iterdir() if p.is_file()}:
            raise ValueError('Build assets missing')
        for name,h in json.loads((HERE/'dist/manifest.json').read_text()).items():
            assert h==inventory['trust/ui/'+name]==inventory['trust/dist/'+name]
        with zipfile.ZipFile(destination,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for name in sorted(inventory):
                data=files[name].read_bytes() if name in files else source.read(prefix+name)
                if any(s and s in data for s in checks):raise ValueError('Credential match in '+name)
                z.writestr(prefix+name,data)
            z.writestr(prefix+'SHA256.json',json.dumps(inventory,indent=2))
    with zipfile.ZipFile(destination) as z:
        assert z.testzip() is None
        for name,h in inventory.items():assert hashlib.sha256(z.read(prefix+name)).hexdigest()==h
    print(len(inventory),'verified files',destination.stat().st_size,'bytes',hashlib.sha256(destination.read_bytes()).hexdigest())

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--research',type=Path,default=ROOT.parent/'SpecProof-2.0.zip')
    parser.add_argument('--out',type=Path,default=ROOT.parent/'SpecProof-Trust.zip')
    args=parser.parse_args()
    assemble(args.research,args.out)
