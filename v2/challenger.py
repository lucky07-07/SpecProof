"""Post-hoc control. Keep the frozen predictions and their multiplicity family untouched."""
import json
from time import perf_counter
from .dataset import ART, NEW, DATA, read, save
from .evidence import alignment, canonical, evidence, typed, independent
from .consensus import contradiction
from .score import sealed
from .metrics import summarize

def guarded_rules(row):
    """Resolve only unambiguous strong structural evidence, without learned weights or Qwen."""
    pool = typed(row)
    values = {}
    for field in row["fields"]:
        valid = []
        for value, role, strength in pool[field]:
            if strength < .9:
                continue
            quote = evidence(row, value)
            check = alignment(row, field, value, quote, [role], 0)
            if check != "supported":
                continue
            candidate = dict(value=quote["quote"], normalized=canonical(value), check=check,
                             evidence=quote, roles=[role], typed=strength, support=0)
            if independent(row, field, candidate):
                valid.append(candidate)
        values[field] = valid[0]["value"] if valid and not contradiction(field, valid) else None
    return values

def evaluate(name):
    legacy = name == "retrospective"
    source = read(DATA / "offers.jsonl" if legacy else NEW / (name + ".jsonl"))
    start = perf_counter()
    outputs = [dict(id=row["id"], values=guarded_rules(row)) for row in source]
    duration = 1000 * (perf_counter() - start)
    save(ART / (name + ".guarded.jsonl"), outputs)
    locked = sealed(name)
    labels = read(DATA / "test.jsonl" if legacy else NEW / (name + ".reference.jsonl"))
    truth = {r["id"]: r["target_scores" if legacy else "targets"] for r in labels}
    samples = []
    for doc, control in zip(locked, outputs, strict=True):
        key = doc["id"]
        assert key == control["id"]
        samples.append(dict(id=key, truth=truth[key], records=doc["decision"]["records"],
                            pred=dict(guarded_rules=control["values"], consensus=doc["decision"]["values"])))
    stats = summarize(samples)["methods"]["guarded_rules"]
    stats.update(summed_ms=duration, calls=0, tokens=0, post_hoc=True)
    print(name, stats["f1"], stats["unsupported"], stats["correct"], flush=True)
    return stats

if __name__ == "__main__":
    all_scores = {k:evaluate(k) for k in ("natural","challenge","retrospective")}
    (ART/"guarded.json").write_text(json.dumps(all_scores, indent=2))
