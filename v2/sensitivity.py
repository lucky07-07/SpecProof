"""Explicit post-test reference errata. All original labels and results remain untouched."""
import csv, json, re
from .dataset import ART, NEW, read
from .metrics import classify, count
from collections import Counter
import numpy as np

def audit(split):
    # Search the entire split for omitted explicit "N Page" descriptions.
    refs = {r["id"]:r["targets"] for r in read(NEW/(split+".reference.jsonl"))}
    additions = []
    for row in read(NEW/(split+".jsonl")):
        key=row["id"]
        desc=re.split(r"Seller message:|Optional compatible accessory|Current retail pack",row["input_description"])[0]
        m=re.search(r"\b([\d,]+)\s+Page\b",desc,re.I)
        if m and "n/a" in refs[key]["Page Yield"]:
            additions.append(dict(id=key, field="Page Yield", quote=m[0], value=m[1]))
            refs[key]["Page Yield"]={m[1]:1}
    original=json.loads((ART/(split+".scores.json")).read_text())
    guarded={r["id"]:r["values"] for r in read(ART/(split+".guarded.jsonl"))}
    with (ART/(split+".fields.csv")).open(encoding="utf-8-sig") as f:
        rows=list(csv.DictReader(f))
    out={}
    for name in [*original["methods"], "guarded_rules"]:
        values=Counter()
        for r in rows:
            key=int(r["id"])
            field=r["field"]
            val=guarded[key][field] if name=="guarded_rules" else r[name]
            if name!="guarded_rules" and val.startswith("'") and val[1:2] in ("=", "+", "-", "@"):
                val=val[1:]
            values[classify(val, refs[key][field])]+=1
        measures=count(np.array([values[k] for k in ("match","unsupported","different","missed","blank")]))
        out[name]=dict(counts=values, **{k:float(v) for k,v in measures.items()})
    return dict(post_hoc=True, additions=additions, methods=out)

if __name__=="__main__":
    out={k:audit(k) for k in ("natural","challenge")}
    (ART/"sensitivity.json").write_text(json.dumps(out,indent=2))
    for k,v in out.items():
        print(k,v["additions"],v["methods"]["consensus"])
