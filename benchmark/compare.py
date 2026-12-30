"""Matched retrospective replay. All historical cohorts have been inspected.
The only new inference is local. Recorded Qwen completions are never regenerated.
"""
from pathlib import Path
from collections import Counter
import json, csv
from engine.consensus import Consensus
from engine.ledger import finalize
from engine.metrics import classify
from specproof.data import read
from specproof.inference import sha
from trust.pipeline import SelectedFields, evaluate_input, allowed, draft_fields, review_proposals, segment
from benchmark.study import norm, write

DEST=Path("benchmark")
DATA=Path("engine/data")
REPORT=Path("engine/reports")
CONF=Path("trust/state/confirmation")
def score(outcomes):
    counts=Counter(outcomes)
    hit,wrong,bad,miss=(counts[t] for t in ('match','different','unsupported','missed'))
    n=hit+wrong+bad
    present=hit+wrong+miss
    def pct(a,b):return round(a*100/b,2) if b else None
    return dict(correct=hit,wrong=wrong,absent_fills=bad,missed=miss,unlabeled_fills=counts['unlabeled'],
                precision=pct(hit,n),recall=pct(hit,present),f1=pct(2*hit,n+present),
                coverage=pct(n+counts['unlabeled'],len(outcomes)))
def bench(model,split):
    esci=split=='titles'
    if esci:
        inputs=json.loads((CONF/'input.json').read_bytes())
        refs={(r['id'],r['field']):r for r in json.loads((CONF/'scored.json').read_bytes())}
    else:
        wdc=split=='retrospective'
        inputs=read(Path('data/offers.jsonl') if wdc else DATA/(split+'.jsonl'))
        labels=read(Path('data/test.jsonl') if wdc else DATA/(split+'.reference.jsonl'))
        refs={r['id']:r['target_scores' if wdc else 'targets'] for r in labels}
        recorded=read(REPORT/(split+'.predictions.jsonl'))
        guarded={r['id']:r['values'] for r in read(REPORT/(split+'.guarded.jsonl'))}
        with (REPORT/(split+'.fields.csv')).open(encoding='utf-8-sig') as f:
            codes={(r['id'],r['field']):r for r in csv.DictReader(f)}
        assert len(inputs)==len(recorded)==len(refs)==len(guarded)
    details=[]
    for i,row in enumerate(inputs):
        if not esci:assert sha(row)==recorded[i]['plan']['revision']
        plan=model.extract(row)
        draft=draft_fields(plan)
        audit=evaluate_input(row,plan,draft)
        checked=finalize(row,plan,{})
        assert allowed(row,checked,audit)
        values=checked['values']
        proposals=review_proposals(plan,values)
        index=row['id']
        for k in row['fields'] if esci else refs[index]:
            item=plan['fields'][k]
            ranked=next((c['value'] for c in item['candidates'] if c['value']==item['learned'] and c['check']=='supported'),None)
            short=not row['input_description'].strip()
            token=segment(row,k)
            proposed=(None if audit[k]['verdict']=='conflict' else item['rule'] or
                      (token if short and token else values[k]) or ranked)
            old_hint=item['rule'] or segment(row,k,True) or values[k]
            candidates=dict(prior_hints=old_hint,rejected_mix=proposed,checked=values[k],guarded_only=None if audit[k]['verdict']=='conflict' else item['rule'],
                suggestions=proposals[k],title_segment=segment(row,k))
            if esci:
                rec=refs[index,k]
                def outcome(v):
                    if not rec['truth']:return 'unlabeled' if v else 'unknown'
                    return 'missed' if not v else 'match' if norm(v)==norm(rec['truth']) else 'different'
                before={m:outcome(v) for m,v in rec['pred'].items()}
            else:
                field=codes[str(index),k]
                before={m[:-7]:v for m,v in field.items() if m.endswith('_result')}
                truth=refs[index][k]
                def outcome(v):return classify(v,truth)
                before['guarded']=outcome(guarded[index][k])
                assert before['consensus']==outcome(recorded[i]['decision']['values'][k])
            outcomes=before|{m:outcome(v) for m,v in candidates.items()}
            details.append(dict(row=i,field=k,outcomes=outcomes))
    metrics={k:score([r['outcomes'][k] for r in details]) for k in details[0]['outcomes']}
    if not esci:
        old=json.loads((REPORT/(split+'.scores.json')).read_bytes())
        assert old['fields']==len(details)
        for k,val in old['methods'].items():
            assert metrics[k]['correct']==val['correct'] and metrics[k]['absent_fills']==val['unsupported']
    else:
        old=json.loads((DEST/'results.json').read_bytes())
        assert len(details)==len(refs)==old['fields']
        for k,val in old['methods'].items():
            assert metrics[k]['correct']==val['correct'] and metrics[k]['f1']==val['f1']
    for m in metrics:
        left=[(r['outcomes'][m]=='match',r['outcomes']['checked']=='match') for r in details]
        metrics[m]['checked_gains']=left.count((False,True))
        metrics[m]['checked_losses']=left.count((True,False))
    print(split,[(k,v['f1'],v['absent_fills'],v['correct']) for k,v in metrics.items()],flush=True)
    return dict(products=len(inputs),fields=len(details),inputs=sha(inputs),methods=metrics),details
def main():
    model=SelectedFields(Consensus())
    summary={};out=[]
    frozen=json.loads((DEST/'results.json').read_bytes())
    from benchmark.study import sha as file_hash, lock
    assert file_hash(CONF/'input.json')==frozen['freeze']['sample']['blinded']
    assert file_hash(CONF/'blind.json')==frozen['seal']['seal']
    sealed=json.loads((CONF/'blind.json').read_bytes())
    annotated=json.loads((CONF/'scored.json').read_bytes())
    assert all(all(a[k]==b[k] for k in a) for a,b in zip(sealed,annotated,strict=True))
    for split in ('natural','challenge','retrospective','titles'):
        summary[split],rows=bench(model,split)
        out.extend(dict(split=split,**r) for r in rows)
    write(DEST/'matched.json',summary)
    write(DEST/'matched-lock.json',dict(files=lock(),historical_sha256=file_hash(DEST/'results.json'),
         script=file_hash(Path(__file__)),summary=file_hash(DEST/'matched.json'),
         reference_files={f.name:file_hash(f) for f in DATA.glob('*.reference.jsonl')}))
    (DEST/'matched-fields.jsonl').write_bytes(b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in out))
if __name__=='__main__':main()
