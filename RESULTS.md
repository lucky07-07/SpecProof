# SpecProof test report

**The strict goal was not met.** SpecProof had the highest observed recall and F1 among the seven evaluated pipelines. The strongest comparator by F1 made one fewer unsupported addition, and eight correct comparator fields were lost. The sequence tagger was best on unsupported additions. These results do not support a general claim of zero hallucinations or lossless correction.

## Evaluation population

The [public WDC-PAVE all-attributes split](https://github.com/wbsg-uni-mannheim/wdc-pave/tree/main/data/processed_datasets/wdc_with_all_attributes) contributed 354 held-out offers across five categories. The 1,066 training offers share zero product IDs and zero cluster IDs with this split. Public data may have appeared in pretraining. Test rows were used for file and schema inspection, including an example in earlier dataset exploration. No test labels were used for model fitting, prompt examples, or routing. The data was not a private blind challenge.

There are 5,465 decisions per method. Of those, 3,156 have no labeled value and 2,309 have at least one. An unsupported addition means a value supplied for a field annotated absent. It does not imply the real product necessarily lacks that property. A different value on an annotated field is reported separately and may reflect a formatting or annotation difference.

## All methods

| Method | Unsupported ↓ | Exact ↑ | Different | Missed | Precision | Recall | F1 | Fully exact offers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Dictionary and patterns | 139 | 1,509 | 332 | 468 | 76.21% | 65.35% | 70.37% | 66 |
| Sequence tagger | **40** | 1,902 | 138 | 269 | 91.44% | 82.37% | 86.67% | 134 |
| Learned span ranking | 55 | 1,935 | **119** | 255 | **91.75%** | 83.80% | 87.60% | 145 |
| Qwen3 4B draft | 409 | 1,632 | 508 | 169 | 64.03% | 70.68% | 67.19% | 53 |
| Qwen + literal match | 407 | 1,631 | 480 | 198 | 64.77% | 70.64% | 67.58% | 53 |
| Qwen + role review | 102 | 1,320 | 296 | 693 | 76.83% | 57.17% | 65.56% | 27 |
| SpecProof | 56 | **1,977** | 156 | 176 | 90.32% | **85.62%** | **87.91%** | **159** |

The public research paper uses its own task settings and scoring conventions. This table reports head-to-head reruns with the same input, schema, reference values and local scoring code. It does not claim a published leaderboard record.

## What changed on individual fields

Changes below are SpecProof minus the comparator. Intervals are paired 95% percentile intervals from 5,000 resamples of whole products. Percentage point changes use the same eligible fields in both systems.

| Comparator | Previously correct fields lost | New exact matches | Recall change, 95% interval | Unsupported rate change, 95% interval |
|---|---:|---:|---:|---:|
| Qwen | 151 | 496 | +14.94 pp [+12.59, +17.37] | −11.18 pp [−12.59, −9.76] |
| Sequence tagger | 19 | 94 | +3.25 pp [+2.40, +4.13] | +0.51 pp [+0.21, +0.85] |
| Learned span ranking | 8 | 50 | +1.82 pp [+1.19, +2.46] | +0.03 pp [−0.16, +0.25] |

Against Qwen, unsupported additions fell 86.3% relative. Against the span ranker, five unsupported predictions were removed and six were introduced. The [eight lost fields](results/lost-fields.csv) include six values withheld and two changed to a different span. Neither set of changes should be hidden behind the net gain. The exploratory F1 difference versus the span ranker is +0.31 percentage points with a 95% interval from −0.17 to +0.79. It is too small to call a reliable win.

## Category breakdown

| Category | Offers | Qwen unsupported | Ranker unsupported | SpecProof unsupported | Ranker exact | SpecProof exact |
|---|---:|---:|---:|---:|---:|---:|
| Computers and accessories | 109 | 134 | 14 | 14 | 567 | 579 |
| Grocery and gourmet food | 20 | 5 | 7 | 7 | 97 | 103 |
| Home and garden | 89 | 164 | 14 | 15 | 546 | 558 |
| Jewelry | 62 | 7 | 7 | 7 | 304 | 306 |
| Office products | 74 | 99 | 13 | 13 | 421 | 431 |

## Execution evidence

- All 708 Qwen draft and review calls completed on the local GPU. Three concurrent workers took 1,047.47 seconds wall time for inference. Non-LLM baselines avoid that expense. The reranked extractor measured 4.82 seconds of summed shared extraction and ranking time. This figure excludes model loading, workflow, storage and evaluation. It is an incremental code timing, not a separate end-to-end wall-clock trial.
- Omega processed the sealed drafts, ran the actual hybrid repair pipeline, staged the 354 records and was killed before the stage acknowledgment. PID 18424 was replaced by 22108. Replay returned exactly 354 staged records and all 354 readbacks matched. Each of 2,189 emitted fields matched its cited source substring. Provenance does not guarantee correct attribution.
- Future AGI confirmed the workflow trace `a8015f8d9ffa444d85a303cbc82157ba` and scoring trace `85c77664acc84baf8a758b1d24e1d505`. All 354 FI local absence checks completed. 305 products passed and 49 had additions. The separate hosted Turing grounding sample scored four ones and a zero for product 10576019. Five sampled checks do not measure the entire test set. No hosted price or cost estimate was available from these checks.
- A live browser test exposed a Windows pipe error on interruption during model inference. The supervisor now handles that case and the original job resumed. A fresh kill-and-resume test in Chrome also passed with a matching downloaded record and no browser exceptions. These training-example traces were confirmed as `d3171455e4964c4fb427a354450a1a2e` and `16d8152282e4464496fa79d5174b6139`.
- The [as-run supervisor](results/workflow.as-run.txt) is archived for exact hash verification. Only worker-pipe handling changed after the scored benchmark. No model, selection or scoring changes were made to improve the published result.

## Recommendation

Use the sequence model where an unsupported addition carries a high cost. The learned ranker is the stronger default for fast batch work. Treat the hybrid as an investigation tool for disputed attributes. A new experiment could limit model calls to conflicts and evaluate whether a human review queue protects existing correct fields. Freeze that approach before collecting a new test set.

Run `python validate_results.py` to recompute counts, individual losses, source offsets, stored effects when present and hashes. Run `python paired_analysis.py` to reproduce the additional F1 intervals and the eight loss records.
