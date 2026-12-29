"""Score only sealed decisions, and replay policy ablations without modifying the ledger."""
import json,csv,sys,time,hashlib
from collections import Counter
from .metrics import classify,summarize
from .runtime import hashes
from .dataset import *
from .consensus import Consensus,choose,route
from .evidence import typed
from .observe import Monitor
from specproof.inference import sha
from specproof.policy import verify as verify_old

def sealed(s):
    file=ART/(s+'.predictions.jsonl')
    meta=json.loads(file.with_suffix('.run.json').read_text())
    rows=read(file)
    if meta['digest']!=sha(rows) or meta['count']!=len(rows):raise ValueError('Unsealed results')
    return rows

def assemble(s,engine):
    rows=sealed(s)
    legacy=s=='retrospective'
    if legacy:
        offers=read(DATA/'offers.jsonl')
        truth={r['id']:dict(targets=r['target_scores'],leaf=r['category'],kind='previously_evaluated') for r in read(DATA/'test.jsonl')}
        old={r['id']:r for r in read(ROOT/'results'/'decisions.jsonl')}
        raw={r['id']:r for r in read(ROOT/'results'/'inference.jsonl')}
    else:
        truth={r['id']:r for r in read(NEW/(s+'.reference.jsonl'))}
        offers=read(NEW/(s+'.jsonl'))
    assert len(offers)==len(truth)==len(rows) and {x['id'] for x in rows}==set(truth)
    examples=[]
    runtime=Counter()
    for row,x in zip(offers,rows):
        rid=row['id']
        assert rid==x['id'] and sha(row)==x['plan']['revision']
        cache=raw[rid] if legacy else json.loads((WORK/'raw'/f'{rid}.json').read_text())
        assert sha(row)==cache['source']
        if not legacy:
            version=engine.model.resolve(row,cache)
            verify_old(row,version)
        else:version=old[rid]
        pred=version['predictions'].copy()
        plan=x['plan']
        review=x['review']
        main=x['decision']
        assert choose(row,plan,review['advice'])['values']==main['values']
        pred['consensus']=main['values']
        for variant in ('no_llm','no_lock','no_semantics','no_calibration'):
            pred[variant]=choose(row,plan,review['advice'],variant)['values']
        without=engine.extract(row,use_typed=False)
        pred['no_typed']=choose(row,without,review['advice'])['values']
        t=time.perf_counter()
        local=typed(row)
        pred['typed_rules']={k:next((v for v,role,p in local[k] if p>=.9),None) for k in row['fields']}
        runtime['typed_rules_ms']+=1000*(time.perf_counter()-t)
        for name in ('draft','review'):
            a=cache[name]
            for metric in ('ms','tokens','calls'):runtime[name+'_'+metric]+=a[metric]
            if a['status'] not in ('ok','empty'):runtime['raw_errors']+=1
        for metric in ('calls','tokens','ms'):runtime['selective_'+metric]+=review[metric]
        for k,v in version['times'].items():runtime[k]+=v
        runtime['v2_tool_ms']+=sum(j['step_ms'] for j in (plan,review,main))
        runtime['v2_verification_ms']+=x['evaluations']['step_ms']
        examples.append(dict(id=rid,truth=truth[rid]['targets'],kind=truth[rid]['kind'],leaf=truth[rid]['leaf'],
               pred=pred,records=main['records'],status=review['status'],tokens=review['tokens'],ms=review['ms']))
    return examples,runtime

def costs(rt):
    d=rt['draft_ms'];q=d+rt['review_ms']
    t=rt['tokens'] if 'tokens' in rt else rt['draft_tokens']
    r=rt['review_tokens']
    e=rt['extract_ms'];rules=rt['rules_ms'];rank=e+rt['rank_ms']
    baseline=rt['draft_calls']+rt['review_calls']
    values=dict(rules=(rules,0,0),sequence=(e-rules,0,0),reranked=(rank,0,0),typed_rules=(rt['typed_rules_ms'],0,0),
       qwen=(d,rt['draft_calls'],t),literal=(d+rt['literal_ms'],rt['draft_calls'],t),
       review=(q,baseline,t+r),specproof=(q+rank+rt['literal_ms']+rt['resolve_ms'],baseline,t+r),
       consensus=(rt['v2_tool_ms'],rt['selective_calls'],rt['selective_tokens']))
    return {k:dict(summed_ms=round(ms,3),calls=c,tokens=n,local_api_fee_usd=0,energy_usd=None) for k,(ms,c,n) in values.items()}

def scored(s,examples,rt):
    methods=list(examples[0]['pred'])
    rows=[]
    for x in examples:
        recs={r['field']:r for r in x['records']}
        for k,t in x['truth'].items():
            r=recs[k]
            vals={m:x['pred'][m][k] for m in methods}
            rows.append(dict(id=x['id'],kind=x['kind'],leaf=x['leaf'],field=k,reference=' | '.join(t),**vals,
                         **{m+'_result':classify(v,t) for m,v in vals.items()},confidence=r['confidence'],action=r['history'][0]['outcome'],reason=r['reason']))
    with (ART/(s+'.fields.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows({k:"'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v for k,v in r.items()} for r in rows)
    summary=summarize(examples)
    groups={}
    for group in sorted(set(x['kind'] for x in examples)|set(x['leaf'] for x in examples)):
        sub=[x for x in examples if group in (x['kind'],x['leaf'])]
        groups[group]={k:{m:v for m,v in stats.items() if m!='paired'} for k,stats in summarize(sub)['methods'].items()}
    summary.update(groups=groups,resources=costs(rt),timing=rt,review_status=dict(Counter(x['status'] for x in examples)),
        correction_status=dict(Counter(x['action'] for x in rows)),call_saving=1-rt['selective_calls']/(rt['draft_calls']+rt['review_calls']),
        edited_by_llm=sum(r['consensus']!=r['no_llm'] for r in rows))
    (ART/(s+'.scores.json')).write_text(json.dumps(summary,indent=2))
    print(s,{k:(v['correct'],v['unsupported'],v['different'],v['missed'],v['f1']) for k,v in summary['methods'].items()},flush=True)
    return summary
def fi_checks(mon,s,examples,metrics):
    evaluated=[]
    with mon.span('evaluation',cohort=s,products=len(examples)) as sp:
        trace=f'{sp.context.trace_id:032x}'
        for x in examples:
            t=x['truth']
            ours=x['pred']['consensus']
            base=x['pred']['reranked']
            flags={k:classify(ours[k],v) for k,v in t.items()}
            wrong=[k for k,v in flags.items() if v in ('different','unsupported')]
            losses=[k for k,v in t.items() if classify(base[k],v)=='match' and flags[k]!='match']
            fixes=[k for k in t if ours[k]!=base[k]]
            bad_changes=[k for k in fixes if flags[k] not in ('match','blank')]
            # These are explicit custom comparisons via the FI SDK. Empty changes have no quality score.
            evaluated.append(dict(id=x['id'],correctness=mon.equal([k for k,v in flags.items() if v not in ('match','blank')],[]),
                sufficiency=mon.equal(wrong,[]),non_regression=mon.equal(losses,[]),
                correction=mon.equal(bad_changes,[]) if fixes else dict(status='no_change')))
        for k,v in metrics['methods']['consensus'].items():sp.set_attribute('specproof.'+k,v)
    save(ART/(s+'.fi.jsonl'),evaluated)
    report=dict(trace=trace,receipt=mon.confirm(trace))
    for k in ('correctness','sufficiency','non_regression','correction'):
        report[k]=dict(measured=sum(r[k]['status']=='measured' for r in evaluated),passed=sum(r[k].get('score')==1 for r in evaluated))
    (ART/(s+'.fi.json')).write_text(json.dumps(report,indent=2))
    print(report,flush=True)
def main():
    assert hashes()==json.loads((ART/'policy-lock.json').read_text())['hashes']
    for name,digest in json.loads((ART/'reference-lock.json').read_text()).items():assert hashlib.sha256((NEW/name).read_bytes()).hexdigest()==digest
    if any(ART.glob('*.scores.json')) or any(ART.glob('*.fi.json')):
        raise FileExistsError('Preserving existing measurements. Use python -m v2.bundle --trial NEW_PATH first.')
    aggregator=Consensus()
    mon=None if '--offline-audit' in sys.argv else Monitor('--hosted' in sys.argv,'..' if '--keys-parent' in sys.argv else None)
    try:
        for s in ['natural','challenge','retrospective']:
            examples,rt=assemble(s,aggregator)
            result=scored(s,examples,rt)
            if mon:fi_checks(mon,s,examples,result)
    finally:
        if mon:mon.close()
if __name__=='__main__':main()
