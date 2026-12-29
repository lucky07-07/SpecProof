# SpecProof 2.0

**Can a catalog agent correct an unsupported claim without losing information that was already right?** We tested this at the individual field level. Net gains obscure losses. A field can be quoted exactly, accepted by two models and still describe the wrong entity.

[Set up the offline evidence review](QUICKSTART.md) · [Results and paired tests](BENCHMARK_RESULTS.md) · [Root causes](ERROR_ANALYSIS.md) · [Implementation](ARCHITECTURE.md) · [Reproduce](EXPERIMENTS.md)

## Decision

Keep both generations. Use guarded structural extraction as the inexpensive comparison for standardized supply listings. For a pilot that needs a complete evidence trail on such listings, start with the v2 offline path. Selective Qwen did not change a single **scored** field on the two new sets. The old full pipeline still has the best measured F1 across the original broad catalog. The strict v2 pipeline is useful where unsupported additions carry a high cost and omitted values can be reviewed.

| Evaluation | Raw Qwen absent fills | Sequence | SpecProof 1 | SpecProof 2 | V2 correct | V2 F1 | V2 / original calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| 112 unmodified listings, 560 fields | 18 | 4 | 14 | 3 | 280 | 97.39% | 26 / 224 |
| 48 additional perturbed listings, 240 fields | 38 | 9 | 12 | 1 | 104 | 93.27% | 16 / 96 |
| 354 historical WDC listings, 5,465 fields | 409 | 40 | 56 | 32 | 1,876 | 86.81% | 79 / 708 |

These are measured outcomes under the [frozen protocol](v2/PROTOCOL.md). Only the first panel is the primary new test. The original 354 products informed the design and have been seen before. We cannot exclude public catalog exposure during Qwen pretraining.

## What the experiment established

1. **Quotation alone failed.** Every one of the 212 original wrong or unlabelled fills had quoted evidence. On the natural listings the literal Qwen filter had exactly the same errors as raw Qwen. Field and entity roles deserve their own tests.
2. **Structured evidence drove most of the improvement.** Removing typed proposals dropped natural F1 from 97.39% to 50.37%. A typed parser alone scored 97.55%. It takes the first strong value and therefore failed many injected conflicts. When given the same conflict and role checks after initial evaluation, guarded rules reached 92.79% on the stress set against v2 at 93.27%. This control is exploratory. It should be included up front next time.
3. **The LLM contribution depends on the data.** All 42 selective calls on the new products were completed. Ignoring their votes left the 800 scored values unchanged. The other 13 fields per listing were outside the reference scope and could trigger a call. On the historical data, 79 calls changed 13 scored decisions, gaining eight previously missed correct values and losing two. Its paired F1 change interval includes zero. There is no demonstrated general accuracy advantage for the LLM here.
4. **Protecting a value can protect a mistake.** Without the lock, the natural set had one fewer unsupported addition. On the historical data the lock gained 11 correct values and lost one, with unchanged absent-fill count. It can reduce churn but cannot prove correctness.
5. **Confidence improved unevenly.** On new natural candidates, calibration reduced Brier loss from 0.06243 to 0.03687. On the historical data it went from 0.09010 to 0.09138. The calibration sample is narrow. On WDC, disabling calibrated ranking gained eight correct values with no increase in absent fills. This is a useful follow-up candidate, preserved as an ablation. It has not received a fresh independent test.
6. **Operational recovery worked.** The real Omega worker died after committing 112 products. Its replacement retried staging. All 112 revisions replayed exactly once in the catalog. Across the three runs, 514 products, 8,345 field decisions and 2,481 emitted quotes passed the local integrity checks. Statistical quality still depends on the references.

## Targets and limitations

| Target | Observed evidence | Verdict |
|---|---|---|
| Reduce absent fills by 95% vs Qwen | 83.33% natural, 97.37% stress, 92.18% historical | Stress only |
| Fewer than the trained sequence extractor | 3 vs 4, 1 vs 9, 32 vs 40 | Lower counts in each set. No Holm-significant advantage in the clean-product endpoint against sequence |
| 90% F1 on comparable broad data | 86.81% vs original 87.91%. Both fresh sets cover just five fields | Unmet |
| Zero lost correct fields | 3, 3 and 69 lost from the respective span rankers | Unmet |
| Reduce two-pass model calls by 70% | 88.39%, 83.33%, 88.84% | Met |
| Recovery and traceability | Process termination and restart, checked journals, verified trace IDs, individual decisions recorded locally | Demonstrated at the tested boundary |

The 354-product F1 change versus SpecProof 1 is **−1.09 percentage points** with paired 95% interval [−1.74, −0.45]. The agent recovered nine previous misses or mistakes, but lost 110 correct fields. The reduction in unsupported additions cannot be described as lossless.

## Generalization and next experiment

The [Best Buy catalog](https://github.com/BestBuyAPIs/open-data-set) is independently sourced under CC0. Its repetitive formatting and title suffixes favor structure-sensitive methods. The public [WDC-PAVE benchmark](https://webdatacommons.org/structureddata/wdc-pave/) covers more diverse categories and attribute definitions. The two scores cannot be used as a before-and-after measure of broad generalization.

The sampled products were held out from development and calibration, with exact title, model and UPC exclusions. There is no product-family or time split. The annotation process used catalog metadata plus an assistant review of source text, without independent human adjudication. It favors visible supplier codes and explicit title variants. Two omitted singular page counts surfaced on inspection. The [separate sensitivity analysis](v2/reports/sensitivity.json) slightly changes scores without overturning the rules comparison. No threshold or primary reference was changed after evaluation.

For a stronger trial, collect a second supplier with a different template and measured business penalties for wrong fields and omissions. Hold out entire product families. Ask two independent annotators to record property, entity, role and all acceptable spans before scoring. Compare guarded rules, offline consensus, selective consensus, historical v1 and any new retention policy under equal schemas. Require paired superiority on the safety endpoint and a predeclared recall non-inferiority margin before adoption. This study does not justify auto-publishing product claims.
