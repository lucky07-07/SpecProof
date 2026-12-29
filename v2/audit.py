"""Exhaustive retrospective audit with observable outcome first, heuristic failure signals second."""
import collections, csv, re, json
from .dataset import ROOT, ART, read, DATA
from specproof.extractor import norm
def main():
    original=ROOT/'results'
    docs={str(r['id']):r for r in read(DATA/'test.jsonl')}
    claims={(str(r['id']),c['field']):c for r in read(original/'decisions.jsonl') for c in r['records']}
    rows=list(csv.DictReader((original/'fields.csv').open(encoding='utf-8-sig')))
    signals=collections.Counter()
    bins=collections.defaultdict(list)
    tally=collections.Counter()
    violations=[]
    audit=[]
    for r in rows:
        rid,k=r['product'],r['field']
        doc=docs[rid]
        c=claims[rid,k]
        text=doc['input_title']+' '+doc['input_description']
        val=c['value'] or ''
        flags=[]
        y=r['specproof_result']
        gold=[norm(t) for t in doc['target_scores'][k] if t!='n/a']
        bad=y in ('different','missed','unsupported')
        tally[y]+=1
        if bad:
            flags.append(y)
            if c['evidence']:flags.append('quote_with_wrong_or_unlabeled_value')
            if y=='missed':
                flags.append('lost_during_selection' if any(norm(x['value']) in gold for x in c['alternatives']) else 'candidate_gap')
            if any(norm(val) in {norm(t) for t in vs} for f,vs in doc['target_scores'].items() if f!=k and val):flags.append('matches_another_property')
            if val and any(norm(val) in g or g in norm(val) for g in gold):flags.append('span_boundary')
            if val and any(re.findall(r'\d+',val)==re.findall(r'\d+',g) for g in gold) and re.search(r'\d',val):flags.append('same_digits_check_units')
            if k in ('Width','Height','Length','Depth','Capacity','Paper Weight','Size/Weight','Pack Quantity','Voltage','Page Yield','Cache'):
                flags.append('measurement_or_count')
            if re.search(r'compatible|fits\b|sold separately|retailer|optional',text,re.I):flags.append('other_entity_context')
            if re.search(r'\d[\d.]*\s*(?:x|×|inches|["\']|\blbs?\b|\boz\b)',text,re.I):flags.append('dimension_context')
            if len({norm(a['value']) for a in c['sequence_spans']})>1:flags.append('competing_spans')
        if r['reranked_result']=='match' and y!='match':flags.append('ranker_regression')
        if r['reranked_result']=='blank' and y=='unsupported':flags.append('new_unsupported_vs_ranker')
        if r['qwen_result']=='match' and r['review_result']!='match':flags.append('review_dropped_correct')
        if r['rules_result'] in ('match','blank') and r['review_result'] not in ('match','blank'):flags.append('review_worse_than_rules')
        if r['sequence_result'] in ('match','blank') and r['review_result'] not in ('match','blank'):flags.append('review_worse_than_sequence')
        if y=='unsupported' and c['action'] in ('corrected','recovered'):flags.append('fill_introduced_by_repair')
        if y=='unsupported' and r['qwen_result']=='blank':flags.append('new_unsupported_vs_draft')
        pool={norm(a['value']):a for a in c['alternatives']}
        q=pool.get(norm(val),{}).get('support')
        if q!=None:
            bins[min(9,int(q*10))].append((q,int(y=='match')))
            if q>=.8 and bad:flags.append('high_score_error')
        if 'ranker_regression' in flags or 'new_unsupported_vs_ranker' in flags:
            violations.append(dict(id=rid,field=k,before=r['reranked'],after=val,label=r['labels'],reason=c['reason'],verdict=c['review'],candidates=c['alternatives'],flags=flags))
        audit.append(dict(**r,action=c['action'],reason=c['reason'],verdict=c['review'],quote=json.dumps(c['evidence']),support=q,signals='|'.join(flags)))
        signals.update(flags)
    with (ART/'legacy-audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(audit[0]))
        w.writeheader()
        w.writerows(audit)
    assert len(rows)==5465 and len(violations)==14
    summary=dict(counts=tally,signals=signals,confidence={i:[len(z),sum(x for x,y in z)/len(z),sum(y for x,y in z)/len(z)] for i,z in bins.items()})
    (ART/'legacy-audit.json').write_text(json.dumps(dict(**summary,exceptions=violations),indent=2))
    print(summary)
    for r in violations:print(r['id'],r['field'],r['before'],r['after'],r['verdict'],[(v['support'],v['absent']) for v in r['candidates'][:2]])
if __name__=='__main__':main()
