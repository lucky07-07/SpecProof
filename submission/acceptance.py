"""Offline checks for the handoff, independent of the application server."""
from pathlib import Path
import json,re
def text(p):return Path(p).read_text(encoding='utf-8-sig')
def get(p):return json.loads(text(p))
def main():
    if not __debug__:raise RuntimeError('Keep assertions enabled')
    ev=Path('submission/evidence')
    for file in ['README.md','QUICKSTART.md','ARCHITECTURE.md','BENCHMARK_RESULTS.md','HACKATHON_SUBMISSION.md','DEMO_SCRIPT.md','JUDGE_QA.md','EVIDENCE_INDEX.md','KNOWN_LIMITATIONS.md','LICENSE','ATTRIBUTION.md','SUBMISSION_CHECKLIST.md','AUDIT.md','submission/SpecProof.pdf','submission/SpecProof.mp4','submission/SpecProof.srt','submission/SPEAKER_NOTES.md']:
        assert Path(file).is_file(),file
    assert [len(x.split()) for x in re.findall(r'## \d+ words\s*(.*?)\n\n',text('HACKATHON_SUBMISSION.md'),re.S)]==[50,150]
    assert len(re.findall(r'^\*\*\d+\.',text('JUDGE_QA.md'),re.M))>=25
    assert len(re.findall(r'^## \d+\.',text('submission/SPEAKER_NOTES.md'),re.M))==8
    public=get(ev/'urls.json')['urls']
    assert all(row['http']==200 for row in public.values())
    checked=0
    for root in (Path('.'),Path('trust/docs'),Path('submission'),Path('v2')):
        for f in root.glob('*.md'):
            for dest in re.findall(r'\]\(([^)]+)\)',text(f)):
                if dest.startswith('https://'):
                    assert dest in public,(f,dest)
                elif not dest.startswith(('#','http://127.0.0.1')):
                    assert (f.parent/dest.split('#')[0]).exists(),(f,dest)
                checked+=1
    for a in re.findall(r'href="([^"]+)"',text('submission/PROOF.html')):
        assert (Path('submission')/a).is_file()
    print(checked,'document links checked,',len(public),'public destinations in receipt')
    for key,count in [('legacy',7),('reliability',14),('trust',12)]:
        t=text(ev/(key+'.txt'))
        assert 'Ran '+str(count)+' tests' in t and t.strip().endswith('OK')
    for key,count in [('legacy',7),('reliability',14),('trust',21)]:
        t=text(ev/('release-'+key+'.txt'))
        assert 'Ran '+str(count)+' tests' in t and t.strip().endswith('OK')
    for proof in get(ev/'guided.json'):
        r,cat=proof['run'],proof['catalog']
        assert r['state']=='done' and r['duplicates']==0 and r['verified_items']==3
        assert len(cat['held'])==2 and len(cat['ready'])==1 and not cat['published']
        assert any(x['step']=='interrupted' for x in r['events'])
        assert any(x['step']=='resume' for x in r['events'])
    assert get(ev/'release-trace.json')['spans']==get(ev/'trace.json')['spans']
    for key in ('demo-run','early','manual'):
        d=get(ev/(key+'.json'))
        run=d['run']
        assert run['state']=='done' and run['duplicates']==0 and run['verified_items']==len(d['products'])==run['total']
        assert all([e['kind'] for e in x['journal']]==['plan','decide','commit'] for x in d['products'])
        events=run['events']
        assert len(set(re.findall(r'Omega PID (\d+)',' '.join(x['detail'] for x in events))))>=2
        assert any(x['step']=='interrupted' for x in events)
        if key=='demo-run':assert sum(x['detail']=='Started stage' for x in events)==2
    host=get(ev/'hosted.json')
    assert host['receipt']=='confirmed' and all(x['receipt']=='confirmed' for x in host['previous'].values())
    assert [host['groundedness'][k]['score'] for k in ('v1','v2')]==[0,1]
    tree=get(ev/'trace.json')
    assert tree['trace']==host['previous']['production-smoke']['trace']
    assert [x['name'] for x in tree['spans']].count('specproof.stage')==2
    assert get(ev/'clean-install.json')['ready']['ok']
    print('Pass: required documents, word counts, Python results, interrupted jobs and catalog gates, hosted evidence and clean install.')
if __name__=='__main__':main()
