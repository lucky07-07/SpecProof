"""Check baseline lineage by rebuilding the selector and score tables from cached model responses."""
import json, csv, math
from v2.score import ART, NEW, DATA, Consensus, assemble, costs, read, summarize
from v2.challenger import guarded_rules
from submission.audit import unexcel
def equivalent(a,b):
    if isinstance(a,dict):return all(k in b and equivalent(v,b[k]) for k,v in a.items())
    if isinstance(a,list):return len(a)==len(b) and all(equivalent(x,y) for x,y in zip(a,b))
    if isinstance(a,float):return math.isclose(a,b,abs_tol=1e-7)
    return a==b
def main():
    if not __debug__:raise ValueError('Assertions disabled')
    engine=Consensus()
    for name in ('natural','challenge','retrospective'):
        examples,rt=assemble(name,engine)
        expected=json.loads((ART/(name+'.scores.json')).read_text())
        with (ART/(name+'.fields.csv')).open(encoding='utf-8-sig',newline='') as f:
            csvs={(r['id'],r['field']):r for r in csv.DictReader(f)}
        for sample in examples:
            for field in sample['truth']:
                for method,values in sample['pred'].items():
                    assert (values[field] or '')==unexcel(csvs[str(sample['id']),field][method]),(method,sample['id'],field)
        docs=read(DATA/'offers.jsonl' if name=='retrospective' else NEW/(name+'.jsonl'))
        guarded=read(ART/(name+'.guarded.jsonl'))
        assert all(x['id']==y['id'] and guarded_rules(x)==y['values'] for x,y in zip(docs,guarded,strict=True))
        stats=summarize(examples)
        for k in ('calibration','coverage_curve','methods'):
            assert equivalent(stats[k],expected[k]),(name,k)
        for k,v in costs(rt).items():
            for field in ('tokens','calls'):
                assert v[field]==expected['resources'][k][field]
        print(name,len(csvs),'fields. Reconstructed methods, guarded rules, calibration, coverage, calls and token totals agree.',flush=True)
if __name__=='__main__':main()
