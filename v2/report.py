"""Write the benchmark tables from recorded observations. No inference, no network."""
from .dataset import ART,ROOT,read
import json

def load(name):
    return json.loads((ART/(name+'.json')).read_text(encoding="utf8"))

def pct(x):
    return f"{100*x:.2f}%" if x is not None else "—"

def table(header, rows):
    def line(row):
        return '| ' + ' | '.join(map(str,row)) + ' |'
    return '\n'.join([line(header),line(['---']*len(header)),*(line(r) for r in rows)])

def interval(bounds):
    return f'[{100*bounds[0]:+.2f}, {100*bounds[1]:+.2f}]'

titles={'natural':'Natural listings · primary test','challenge':'Altered listings · controlled stress test','retrospective':'WDC-PAVE · previously evaluated products'}
names=dict(rules="Original rules",sequence="Sequence model",reranked="Span ranker",qwen="Raw Qwen",literal="Literal filter",review="Self-review",specproof="SpecProof 1",typed_rules="Typed rules",guarded_rules="Guarded rules¹",consensus="**SpecProof 2**",no_llm="No Qwen",no_lock="No lock",no_calibration="Raw selection scores",no_semantics="Weakened checks",no_typed="No typed proposals")

def section(k, guarded):
    a=load(k+'.scores')
    r=load(k+'.predictions.run')
    t=load(k+'.fi')
    scores={**a['methods'],'guarded_rules':guarded}
    resources={**a['resources'],'guarded_rules':guarded}
    c=scores['consensus']
    prod=a['n']
    lines=[f"## {titles[k]}",f"{prod} products · {a['fields']:,} scored fields · {c['correct']+c['different']+c['missed']:,} present · {c['unsupported']+c['blank']:,} absent. [Field decisions](v2/reports/{k}.fields.csv) · [Full statistics](v2/reports/{k}.scores.json) · [Sealed plans and results](v2/reports/{k}.predictions.jsonl)"]
    lines.append(table(["Method","Correct","Absent fills","Wrong present","Misses","Precision","Recall","F1","Perfect","Abstain"],
        ([name,x["correct"],x["unsupported"],x["different"],x["missed"],pct(x["precision"]),pct(x["recall"]),pct(x["f1"]),x['perfect'],pct(x['abstention'])] for m,name in names.items() for x in [scores[m]])))
    lines.append(f"Absent fills fell by {pct(1-c['unsupported']/scores['qwen']['unsupported'])} from raw Qwen. Calls fell by {pct(a['call_saving'])} from the two-pass pipeline. Qwen arbitration changed {a['edited_by_llm']} scored fields versus running the same selector without advice.")
    lines.append("### Paired changes from each comparator to SpecProof 2")
    lines.append(table(["Comparator","Kept","Lost","Gained","New absent fills","Δ F1, 95% CI","Δ recall, 95% CI","Δ absent rate, 95% CI","p perfect","p clean"],
        ([name,b["retained"],b["lost"],b["gained"],b["new_unsupported"],*(interval(b["ci95"][n]) for n in ['f1','recall','unsupported_rate']),*(f"{b[n]['p_holm']:.3g}" if m!='guarded_rules' else '—' for n in ('perfect','clean'))] for m,name in names.items() if m!='consensus' for b in [scores[m]['paired']])))
    lines.append("### Resources and confidence")
    lines.append(table(["Method","Calls","Tokens","Summed seconds","Mean ms / product"],
        ([name,x["calls"],x["tokens"],f"{x['summed_ms']/1000:.3f}",f"{x['summed_ms']/prod:.2f}"] for m,name in names.items() if m in resources for x in [resources[m]])))
    lines.append(f"Omega elapsed {r['events'][-1]['at']-r['created']:.2f} s, including worker startup and any recovery. In-tool verification took {a['timing']['v2_verification_ms']/1000:.2f} s. Routing outcomes were "+", ".join(f"{n} {state.replace('_',' ')}" for state,n in a['review_status'].items())+".")
    lines.append(table(["Population","Scores","n","ECE","Brier"],
        ([pop,label,x['n'],pct(x['ece']),f"{x['brier']:.5f}"] for pop in ('candidates','accepted') for mode,label in [('raw','Raw'),('confidence','Deployed')] for x in [a['calibration'][mode][pop]])))
    lines.append(table(["Min confidence","Kept","Coverage","Correct among kept"],
        ([x["threshold"],x["n"],pct(x["coverage"]),pct(x["accuracy"])] for x in a['coverage_curve'])))
    lines.append("### Observability")
    lines.append(f"[Omega execution](v2/reports/{k}.predictions.run.json) · {r['events'][-1]['detail']} · trace `{r['trace']}` ({r['receipt']}). [Evaluation trace](v2/reports/{k}.fi.json) `{t['trace']}` ({t['receipt']}).")
    lines.append(table(["Local FI check","Passed","Measured"],([n,t[n]["passed"],t[n]["measured"]] for n in ("correctness","sufficiency","non_regression","correction"))))
    samples=[(x['id'],x['evaluations']['grounding']) for x in read(ART/(k+'.predictions.jsonl')) if x['evaluations']['grounding']['status']!='outside_sample']
    lines.extend(f"Hosted grounding sample {key} returned {obj['status']} with score {obj.get('score','unavailable')}." for key,obj in samples)
    if k=='challenge':
        lines.append("### Stress slices")
        lines.append(table(["Transformation","Products","V2 perfect","V2 absent fills","V2 misses","V2 F1","Raw Qwen absent fills"],([n,12,x['perfect'],x['unsupported'],x['missed'],pct(x['f1']),a['groups'][n]['qwen']['unsupported']] for n in ['ambiguous','contradictory','incomplete','adversarial'] for x in [a['groups'][n]['consensus']])))
    return '\n\n'.join(lines)

def main():
    guarded=load('guarded')
    result=["""# SpecProof 2.0 benchmark

**The useful improvement was recognizing which product and property a phrase describes.** On the five-field natural test, Qwen arbitration changed no scored decisions. Typed rules alone slightly exceeded the hybrid F1. On the broader historical replay, the hybrid suppressed unsupported claims at a substantial recall cost. Keep the original pipeline available for recall-sensitive use.

Read [the research interpretation](RESEARCH.md), [audit](ERROR_ANALYSIS.md) and [reproduction guide](EXPERIMENTS.md). The three panels have different scopes. Never pool them into a headline result.

## Reading the tables

- An absent fill is any value against an absent reference. Wrong present means an incorrect value for an annotated property. An omission of a present property is a miss. Precision counts both kinds of wrong fill. Recall counts wrong present and missing values. Exact products require every **scored** field, including absences, to match. Abstention includes correct blanks.
- Kept, lost and gained count exact, nonempty correct fields. A new absent fill replaces a correct blank. The span ranker is the pre-correction state. Positive changes favor v2 for recall and F1. Negative changes favor v2 for absent rate. All interval bounds are in percentage points.
- Intervals use 5,000 product-level paired bootstrap draws, seed 4901. Two-sided exact McNemar tests compare perfect products and products with zero absent fills. Holm adjustment covers the 13 original comparison rows per endpoint per cohort. Tests address product outcomes, not F1. There is no adjustment across cohorts. Templated variants can make these intervals optimistic.
- ¹ Guarded rules are an exploratory control added after observing initial results. They use explicit typed evidence plus role and conflict checks with no trained model. Their interval is descriptive. They are outside the original test family. [Control results](v2/reports/guarded.json)
- The final five rows are conditional ablations. They reuse eligible votes. Removing typed proposals recomputes the candidate pool. Weakened checks retain masks and some role-dependent logic. Raw selection uses raw confidence for ordering and thresholds, with calibrated override margins retained. These are not separately trained and retuned alternatives.
- Summed time adds recorded computation or request durations. Original Qwen variants share calls. Parallel requests can overlap. Separate runs used different concurrency and system load. Omega wall time includes SDK work and worker startup, excluding most initialization and trace confirmation. Do not interpret the ratio of summed times as a production speedup.
- Local Ollama inference incurred no metered model API fee. Electricity, hardware and FI charges were unavailable. No claim is made about total dollar savings. Token counts cover local model replies and prompts with available usage. Hosted grading is separate.
- ECE uses ten equal-width bins. Accepted means the same deployed output set rescored with raw and deployed confidence. Candidates are spans surviving alignment. Coverage is retained values divided by all scored fields, including absent fields. Filtering those outputs is descriptive. ECE and Brier measure alignment with these references only.
- The SDK equality checks measure exact product correctness, no wrong emitted claim, no ranker match lost, and all changed values correct respectively. Unchanged products are excluded from correction quality. These checks use supplied labels. Only the listed individual grounding samples used hosted Turing Flash."""]
    result.extend(section(k,guarded[k]) for k in titles)
    sensitivity=load("sensitivity")
    result.extend(["## Reference sensitivity after unblinding","A review of explicit singular page counts found two omitted yields. The frozen tables above remain primary. This secondary analysis adds only the missing numbers to the affected references for every method. [Complete secondary scores](v2/reports/sensitivity.json).",table(["Split","SKU","Added quote","Method","Absent fills","F1"],([s,entry['id'],entry['quote'],names[m],v['counts'].get('unsupported',0),pct(v['f1'])] for s,d in sensitivity.items() for entry in d['additions'] for m in ('qwen','typed_rules','guarded_rules','consensus') for v in [d['methods'][m]]))])
    (ROOT/'BENCHMARK_RESULTS.md').write_text('\n\n'.join(result)+'\n',encoding='utf8')
if __name__=='__main__':main()
