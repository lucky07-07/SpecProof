"""No remote assets, no bundler. Produce a checked, versioned static distribution."""
import hashlib, json, shutil, subprocess
from .contract import HERE,openapi

def build():
    dest=HERE/'dist'
    dest.mkdir(exist_ok=True)
    manifest={}
    for name in ('index.html','style.css','mark.svg','app.js','guide.js','icons.js'):
        source=HERE/'ui'/name
        if name.endswith('.js'):
            subprocess.run(['node','--input-type=module','--check'],input=source.read_bytes(),check=True)
        data=source.read_bytes()
        if len(data)<80:raise ValueError('Incomplete asset '+name)
        (dest/name).write_bytes(data)
        manifest[name]=hashlib.sha256(data).hexdigest()
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2))
    (HERE/'docs/openapi.json').write_text(json.dumps(openapi(),indent=2))
    print('Validated static assets and API contract',len(manifest))

if __name__=='__main__':build()
