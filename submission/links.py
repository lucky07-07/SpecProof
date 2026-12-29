"""Check public documentation destinations. No authorization headers or user data."""
import re, json, urllib.request, concurrent.futures, datetime
from pathlib import Path
docs=[*Path().glob('*.md'),*Path('submission').glob('*.md'),*Path('trust/docs').glob('*.md')]
urls=set()
for f in docs:
    for dest in re.findall(r'\]\(([^)]+)\)',f.read_text(encoding='utf-8-sig')):
        if dest.startswith('https://'):urls.add(dest)
def test(url):
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 SpecProof-LinkCheck/1.0'})
        with urllib.request.urlopen(req,timeout=25) as r:
            raw=r.read(150000)
            title=re.search(r'<title[^>]*>(.*?)</title>',raw.decode('utf8','replace'),re.I|re.S)
            return dict(http=r.status,final=r.geturl(),title=title.group(1).strip()[:105] if title else None)
    except Exception as ex:return dict(error=type(ex).__name__,status=getattr(ex,'code',None))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    result=dict(zip(sorted(urls),pool.map(test,sorted(urls))))
for k,v in result.items():print(v.get('http'),k,v.get('title',''),v.get('status',''))
Path('submission/evidence/urls.json').write_text(json.dumps({'checked':datetime.datetime.now(datetime.timezone.utc).isoformat(),'urls':result},indent=2))
