"""Independent artifact and effect verifier. No network or LLM calls."""
from .runtime import *
from .score import sealed
from specproof.extractor import norm
from collections import Counter
def check(portable=False):
    if not __debug__:
        raise RuntimeError("Verification requires assertions enabled")
    preserved=0
    skipped=0
    for name,digest in json.loads((BASE/'v1-manifest.json').read_text()).items():
        if portable and name.startswith('runs/') and not (ROOT/name).is_file():
            skipped+=1
            continue
        preserved+=1
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise ValueError('Legacy file changed: '+name)
    assert hashes()==json.loads((ART/'policy-lock.json').read_text())['hashes']
    for name,digest in json.loads((ART/'reference-lock.json').read_text()).items():
        assert hashlib.sha256((NEW/name).read_bytes()).hexdigest()==digest
    report=dict(legacy_files_checked=preserved,legacy_runtime_files_omitted=skipped)
    spans=read(WORK/'spans.jsonl')
    db=Ledger(WORK/'consensus.sqlite')
    for name in ['natural','challenge','retrospective']:
        info=json.loads((ART/(name+'.predictions.run.json')).read_text())
        job=info['id']
        decisions=sealed(name)
        source=read(DATA/'offers.jsonl') if name=='retrospective' else read(NEW/(name+'.jsonl'))
        gold={r['id']:r['target_scores'] for r in read(DATA/'test.jsonl')} if name=='retrospective' else {r['id']:r['targets'] for r in read(NEW/(name+'.reference.jsonl'))}
        assert len(decisions)==len(source)==len(gold)==len(db.rows('SELECT id FROM staged WHERE job=?',job))
        counts=Counter()
        assert len({r['id'] for r in source})==len(source)
        assert len(db.rows('SELECT * FROM journal WHERE job=?',job))==len(source)*3
        observed=[r for r in spans if r['trace']==info['trace'] and r['name']=='specproof.decision']
        assert Counter(r['meta']['specproof.source'] for r in observed)==Counter(sha(r) for r in source)
        assert sum(r['meta']['specproof.calls'] for r in observed)==sum(x['review']['calls'] for x in decisions)
        for row,entry in zip(source,decisions):
            assert row['id']==entry['id']
            plan=entry['plan']
            assert all(entry['evaluations'][k].get('score')==1 for k in ('evidence','readback','schema'))
            counts['decisions']+=len(entry['decision']['records'])
            assert entry['journal']==[dict(e) for e in db.rows('SELECT kind,at,prev,link FROM journal WHERE job=? AND id=? ORDER BY seq',job,str(row['id']))]
            assert entry['decision']==json.loads(db.rows('SELECT body FROM journal WHERE job=? AND id=? AND kind=?',job,str(row['id']),'decide')[0]['body'])
            if name!='retrospective':
                call=json.loads((WORK/'raw'/(str(row['id'])+'.json')).read_text())
                assert call['source']==sha(row)
                assert call['digest']==json.loads((ART/'model.json').read_text())['digest']
            replay=finalize(row,plan,entry['review']['advice'])
            assert replay['records']==entry['decision']['records']
            values=db.replay(job,row)
            assert values==replay['values']
            for c in replay['records']:
                if c['value']:
                    e=c['evidence']
                    assert row[e['source']][e['start']:e['end']]==c['value']
                    counts['quotes']+=1
            for k,v in gold[row['id']].items():
                if 'n/a' in v:counts['unsupported' if values[k] else 'blank']+=1
                elif not values[k]:counts['missed']+=1
                elif any(norm(values[k])==norm(t) for t in v):counts['correct']+=1
                else:counts['different']+=1
        raw=json.loads((ART/(name+'.scores.json')).read_text())['methods']['consensus']
        for k in ('unsupported','correct','missed','blank','different'):assert counts[k]==raw[k]
        local=read(ART/(name+'.fi.jsonl'))
        assert len(local)==len(source)
        assert sum(x['correctness'].get('score')==1 for x in local)==raw['perfect']
        assert [v['id'] for v in local]==[r['id'] for r in source]
        fi=json.loads((ART/(name+'.fi.json')).read_text())
        for key in ('correctness','sufficiency','non_regression','correction'):
            assert fi[key]['passed']==sum(z[key].get('score')==1 for z in local)
            assert fi[key]['measured']==sum(z[key]['status']=='measured' for z in local)
        if name=='natural':
            steps=[e['step'] for e in info['events']]
            assert 'interrupted' in steps and 'resume' in steps and steps.count('stage')>=4
        report[name]=dict(products=len(source),replayed=len(decisions),staged=len(source),duplicate_staged=0,local_decision_spans=len(observed),trace=info['trace'],receipt=info['receipt'],**counts)
    print(report)
    file=ART/('portable-verification.json' if portable else 'verification.json')
    if not file.exists():file.write_text(json.dumps(report,indent=2))
    elif json.loads(file.read_text())!=report:raise ValueError('Verification report changed')
if __name__=='__main__':check('--portable' in sys.argv)
