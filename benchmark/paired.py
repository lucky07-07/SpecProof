"""Descriptive paired analysis of the released, label-free field outcome codes."""
from collections import defaultdict
from pathlib import Path
import json
import hashlib
from typing import TypedDict
import numpy as np

ROOT = Path(__file__).parent
COMPARISONS = {
    "natural": ("guarded", "typed_rules", "qwen"),
    "challenge": ("guarded", "qwen"),
    "retrospective": ("specproof", "consensus", "rules"),
    "titles": ("segment",),
}

def compare(records, comparator, draws, method="checked"):
    # Each slot contributes to both the precision and recall denominators if filled and labeled.
    counts = np.zeros((len(records), 2, 3), dtype=np.int64)
    gained = lost = 0
    for i,fields in enumerate(records):
        for outputs in fields:
            a,b = outputs[method], outputs[comparator]
            gained += a == "match" and b != "match"
            lost += b == "match" and a != "match"
            for j,v in enumerate((a,b)):
                counts[i,j,0] += v == "match"
                counts[i,j,1] += 2 if v in ("match","different") else int(v in ("unsupported","missed"))
                counts[i,j,2] += v == "unsupported"
    def delta(data):
        scores = 200 * data[...,0] / data[...,1]
        return scores[...,0] - scores[...,1]
    samples = np.einsum("dp,pmk->dmk", draws, counts)
    lo,hi = np.percentile(delta(samples), [2.5,97.5])
    result = dict(method=method, comparator=comparator, delta_f1_pp=round(float(delta(counts.sum(0))),2),
                  interval_95_pp=[round(float(v),2) for v in (lo,hi)], gained=gained, lost=lost)
    if counts[:,1,2].sum():
        valid=samples[:,1,2]>0
        reductions=100*(1-samples[valid,0,2]/samples[valid,1,2])
        result["absent_reduction_95_pct"]=[round(float(x),2) for x in np.percentile(reductions,[2.5,97.5])]
        result["defined_reduction_draws"]=int(valid.sum())
    return result

class ReplayReport(TypedDict):
    scope: str
    draws: int
    seed: int
    sha256: str
    cohorts: dict[str,list[dict]]

def report(seed=4021, n=5000) -> ReplayReport:
    lines=(ROOT/"matched-fields.jsonl").read_bytes()
    summary=json.loads((ROOT/"matched.json").read_bytes())
    output=ReplayReport(scope="Descriptive replay, fixed comparators, pointwise intervals",draws=n,seed=seed,
                sha256=hashlib.sha256(lines).hexdigest(),cohorts={})
    grouped=defaultdict(lambda:defaultdict(dict))
    for line in lines.splitlines():
        r=json.loads(line)
        row=grouped[r['split']][r['row']]
        if r['field'] in row: raise ValueError("Repeated field in matched outcomes")
        row[r["field"]]=r["outcomes"]
    rng=np.random.default_rng(seed)
    for split,comparators in COMPARISONS.items():
        records=[row.values() for row in grouped[split].values()]
        size=len(records)
        if size != summary[split]["products"]: raise ValueError("Product count mismatch")
        draws=rng.multinomial(size,np.full(size,1/size),size=n)
        pairs=[compare(records,c,draws) for c in comparators]
        if split=="titles": pairs.append(compare(records,"segment",draws,"suggestions"))
        output["cohorts"][split]=pairs
    return output

if __name__=="__main__":
    (ROOT/"paired.json").write_bytes((json.dumps(report(),indent=2)+"\n").encode())
