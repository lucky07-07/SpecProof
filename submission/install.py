"""Install the pinned runtime. Only the unused LiteLLM adapter is optionalized locally.

No FI scoring, judge transport, or instrumentation code is patched. The local wheel
is created from the hash-checked upstream package and is never redistributed.
"""
from pathlib import Path
import base64,csv,hashlib,io,subprocess,sys,tempfile,urllib.request,zipfile

WHEEL='ai_evaluation-1.1.0-py3-none-any.whl'
URL='https://files.pythonhosted.org/packages/71/e0/fd065a4c8154fc62a783bdc7fc3639a332f921813dbae9b1de211576497b/'+WHEEL
PIN='715286749af0760fc338bef2b3935ee47b7851b05f1c6d622bdbc96af7102629'
def restricted(folder):
    with urllib.request.urlopen(URL,timeout=90) as response:
        source=response.read(32*1024*1024)
    if hashlib.sha256(source).hexdigest()!=PIN:
        raise ValueError('Unexpected Future AGI distribution')
    local=WHEEL.replace('1.1.0','1.1.0+restricted')
    target=folder/local
    dist='ai_evaluation-1.1.0+restricted.dist-info/'
    changed=set()
    lines=io.StringIO()
    writer=csv.writer(lines)
    with zipfile.ZipFile(io.BytesIO(source)) as src, zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as dst:
        for old in src.namelist():
            name=old.replace('ai_evaluation-1.1.0.dist-info/',dist)
            data=src.read(old)
            if name==dist+'RECORD':continue
            if name==dist+'METADATA':
                data=data.replace(b'Version: 1.1.0\n',b'Version: 1.1.0+restricted\n',1)
                data=data.replace(b'Requires-Dist: litellm<2,>=1.77.4\n',
                    b'Provides-Extra: provider\nRequires-Dist: litellm<2,>=1.77.4; extra == "provider"\n')
                if b'Provides-Extra: provider' not in data:raise ValueError('Unrecognized metadata')
                changed.add(name)
            if name=='fi/evals/llm/providers/litellm.py':
                if data.count(b'\nimport litellm\n')!=1:raise ValueError('Unrecognized adapter')
                data=data.replace(b'\nimport litellm\n',b'\n')
                for token in [b'                self.schema_support_cache[model] = litellm.',b'            litellm.drop_params =']:
                    if data.count(token)!=1:raise ValueError('Unrecognized provider call')
                    data=data.replace(token,b' '*(len(token)-len(token.lstrip()))+b'import litellm\n'+token)
                compile(data,name,'exec')
                changed.add(name)
            dst.writestr(name,data)
            digest=base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip('=')
            writer.writerow([name,'sha256='+digest,len(data)])
        if len(changed)!=2:raise ValueError('Missing provider boundary')
        writer.writerow([dist+'RECORD','',''])
        dst.writestr(dist+'RECORD',lines.getvalue())
    return target
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        whl=restricted(Path(temp))
        pip=[sys.executable,'-m','pip','--disable-pip-version-check']
        subprocess.run([*pip,'install','--no-compile','--no-deps','-r','requirements-lock.txt',str(whl)],check=True)
        subprocess.run([*pip,'check'],check=True)
