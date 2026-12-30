# SpecProof field quality and operational evidence

## Matched replay and component selection

We ran the serving extractor, local correction and verification on the original inputs for four studies. Historical competitors use their recorded outputs on the same fields. We did not rerun Qwen, infer prices or use customer data. These are development replays after inspection. All results below are field scores before the complete-record gate. The four rows answer different questions.

| Cohort | Products | Fields | Prior review F1 | Selected review F1 | Checked F1 | Comparator F1 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Best Buy natural | 112 | 560 | 97.39% | 97.39% | **97.39%** | Typed and guarded rules 97.55% |
| Best Buy controlled stress | 48 | 240 | 88.51% | 90.58% | **93.27%** | Guarded rules 92.79%, raw Qwen 72.12% |
| WDC-PAVE retrospective | 354 | 5,465 | 83.07% | 85.96% | **85.31%** | Original extractor 87.91%, learned ranker 87.60% |
| Amazon ESCI titles | 450 | 600 | 43.06% | 43.62% | **20.82%** | Title segment and color 43.62% |

[Field outcomes](benchmark/matched-fields.jsonl) · [All competitors, correct values, losses, false fills, precision, recall and coverage](benchmark/matched.json) · [Current file hashes](benchmark/matched-lock.json) · [Replay code](benchmark/compare.py)

### How certain are the differences?

These **descriptive** intervals use the same outcomes as the table above. We drew 5,000 paired bootstrap samples within each cohort, keeping each product's fields together. Positive differences favor the checked output. Gains and losses count field matches on individual rows. We calculated differences before rounding.

| Checked output compared with | F1 difference in points | 95% interval | Matches gained | Matches lost |
| --- | ---: | ---: | ---: | ---: |
| Natural listings vs. guarded rules | −0.16 | −0.81 to +0.37 | 1 | 0 |
| Controlled stress vs. guarded rules | +0.48 | 0.00 to +1.47 | 1 | 0 |
| Controlled stress vs. raw Qwen | +21.15 | +15.61 to +26.96 | 11 | 4 |
| WDC vs. original extractor | −2.59 | −3.38 to −1.80 | 6 | 153 |
| WDC vs. historical hybrid | −1.50 | −2.00 to −1.00 | 4 | 50 |
| Short titles vs. title and color rules | −22.79 | −27.87 to −17.93 | 13 | 176 |

Guarded rules had fewer false fills on natural listings despite one fewer correct match. On stress cases, the relative reduction in absent-field fills against raw Qwen was 97.37% (pointwise interval 90.91% to 100%). Against guarded rules the reduction was zero. On WDC even the historical hybrid had one fewer absent fill than current checks. The added safeguards cost useful information.

The comparisons use fixed baselines selected after seeing the results. They do not correct for multiple comparisons, possible dependence between related variants or selection bias. None establishes a general advantage over rules. The original, frozen title study below reselected the best rule in each resample. That distinction accounts for slightly different estimates. Reproduce these additional intervals with `python -m benchmark.paired` using the [public field codes](benchmark/matched-fields.jsonl). The [paired results](benchmark/paired.json) include the input digest, seed and additional comparators.

### What the two historical percentages mean

**97.39% F1** was the original hybrid result on 112 natural Best Buy listings. The current local checks reproduced the counts on the same data. Brand, color, stock number, pack quantity and page yield account for 292 present and 268 absent fields. There were 280 correct fills, 3 fills against an absent reference, 0 wrong present values and 12 misses. Precision was 98.94% and recall 95.89%. Guarded rules alone got 279 right with just 1 absent fill. Removing the evidence lock reached 97.56% on this set, but removes a required protection against harmful edits.

**97.37% relative reduction in absent-field hallucinations** means (38 − 1) / 38 versus the saved raw Qwen draft on 48 altered listings. Four perturbations contributed 12 products each. Of 240 fields, 118 were present and 122 absent. The absent-fill rate fell from 38/122 to 1/122. Typed rules made 13 absent fills. Guarded rules and the hybrid each made 1. The hybrid recovered 104 correct values versus 103 with guarded rules. This is a controlled stress result, not a 97.37% reduction in all errors. The recorded no-Qwen ablation changed zero scored fields on both Best Buy sets. Labels include project annotations. Outcomes use normalized exact matches against any accepted reference, counting a wrong present value as both a wrong prediction and a missed reference. [Natural scores](engine/reports/natural.scores.json) · [Stress scores](engine/reports/challenge.scores.json)

### Decisions and trade-offs

- **Review suggestions.** We retain the title segment and color baseline for short, description-free listings. A checked result guides review for richer listings. For a missing field outside the five core fields, an eligible learned span can appear as a suggestion. Explicit contradictions suppress suggestions. Only the separate verified decision can progress. This selection used the replay. The original 450-title proposal result is still 43.06%.
- **Why no unrestricted fallback?** Letting the ranker fill gaps across all fields scored 93.81% on stress, but natural F1 fell to 96.92% with 8 absent fills and title F1 fell to 42.87%. See rejected_mix. The selected hints also cost precision on WDC. They produced 54 absent fills versus 33 for prior hints, gaining 89 correct values in aggregate. They never reach the writer as evidence.
- **Correction.** Retain typed locks, the five category sequence models and span ranker, calibration, contextual rejection, source rechecks and durable staging. On WDC the earlier extractor scored 87.91% with 56 absent fills. The earlier hybrid scored 86.81% with 32. The current source checks scored 85.31% with 33. We keep the ownership and conflict safeguards despite this regression. No tested approach is best on every endpoint.
- **Separate research.** The private 715-product training experiment used a different ten-category schema. Its matched 2,899-product comparison is linked below. The best F1 methods by cohort were selective advice (64.39%), raw span extraction (54.55%) and a prefix baseline (16.83%). They produced 450, 734 and 947 incorrect values respectively. Those models have no validated mapping to this application's five schemas. We excluded them from deployment and retained the study, including unfavorable results. No numerical head-to-head claim crosses these datasets.
- **Workflow.** The [fresh hosted test](submission/evidence/hosted-final.json) used a constructed cartridge. Future AGI confirmed trace 238728b7f3034b2881a0f4797099e183 and measured 0/1 then 1/1. Omega resumed after interruption with one commit, zero duplicate writes and no publication. This is one repeated control, not a reliability rate.

### Reproduction boundary

The [sealed report](benchmark/results.json) belongs to [the original frozen commit](https://github.com/lucky07-07/SpecProof/tree/6afb1500db1a42073681ef26f551058dbec0a68a). Reproduce the original study there using the instructions below. For the current comparison, install the current checkout and restore the WDC inputs. Copy input.json, blind.json and scored.json from that study's private trust/state/confirmation directory to the corresponding directory of the current checkout. Run `python -m benchmark.compare` with the project environment. It checks the original input and prediction hashes and recorded counts, then regenerates coded outcomes. Reference values remain outside the inference contract. The repository includes the Best Buy annotations and omits raw ESCI and WDC corpora. The field audit is keyed by zero-based input row and field. For ESCI, unannotated fills are unknown. Zero in its absent-fills column means no explicit absent labels were scored.


## Original frozen comparison

**Use SpecProof for supervised quality assurance.** When the goal is maximum extraction F1 on these title fields, the best standalone method was a simple title segment and color rule. The frozen proposal policy did not beat it. The chart below preserves the preselected proposal policy. The selected title hints are evaluated separately above.

## Confirmation study

We used [Amazon ESCI](https://github.com/amazon-science/esci-data) catalog metadata as a reference, not independently adjudicated product truth. The [selection sample](benchmark/selection.json) had 300 titles. A first-word brand and color rule scored 43.84% F1 against 17.28% for a stricter policy. This motivated inexpensive title suggestions for review. Explicit typed evidence takes priority. Learned recovery can fill a remaining gap. A title position is never enough for export.

We then froze [the study](benchmark/study.py), model artifacts, rules, worker, normalization and scoring. The [report](benchmark/results.json) includes the file hashes, selection and prediction seals and timestamps. It selected 150 US titles per keyword-defined category in salted ID order. We excluded prior ID hashes and families using lowercased word sets without numbers, exact first-four-word matches and Jaccard similarity of at least 0.78. The [exclusion inventory](benchmark/exclusions.json) contains 6,275 token sets and 3,199 identifier hashes. Ten IDs, 36 short or same-prefix titles and two near matches were skipped. Heuristics cannot eliminate every related variant.

The confirmation sample contains 450 different products. Brand was requested throughout and color on 150 office products. The code queried reference columns only after sealing predictions. This is a local, procedural holdout from a previously used public corpus. There was no independent custodian or guarantee against pretraining overlap. The 48 slots without usable labels are excluded from precision and recall and included in coverage.

All methods saw identical titles without descriptions or confirmation labels. Each could use the same frozen source training assets. No method was fitted to ESCI reference labels. Algorithms use different portions of that information. The dictionary uses training values. The sequence taggers and ranker are prefit. Simple title heuristics require no labels. Prior externally trained models on another schema are historical evidence only.

### Micro-averaged field scores

| Method | Precision | Recall | F1 | Right | Wrong | Unlabeled fills | Coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Title segment and color | 44.91% | 42.39% | 43.62% | 234 | 287 | 24 | 90.83% |
| First word and color | 44.72% | 42.21% | 43.43% | 233 | 288 | 24 | 90.83% |
| Typed, title and dictionary | 44.15% | 41.67% | 42.87% | 230 | 291 | 24 | 90.83% |
| Dictionary | 39.53% | 9.24% | 14.98% | 51 | 78 | 15 | 24.00% |
| Typed only | 25.00% | 1.27% | 2.41% | 7 | 21 | 0 | 4.67% |
| Sequence tags | 46.20% | 14.31% | 21.85% | 79 | 92 | 9 | 30.00% |
| Learned ranker | 47.51% | 15.58% | 23.47% | 86 | 95 | 15 | 32.67% |
| SpecProof proposals | 44.34% | 41.85% | 43.06% | 231 | 290 | 24 | 90.83% |
| SpecProof source checks | 54.62% | 12.86% | 20.82% | 71 | 59 | 7 | 22.83% |

Exact match uses case folding and whitespace normalization. Precision divides correct fills by all fills on known references. Recall divides by 552 known slots. An incorrect fill hurts both. Coverage divides all fills by 600. Source-checked scores precede the complete-product export gate. A mismatch can be a valid alternative spelling. Unlabeled fills may include omissions. There was no independent review of unsupported claims, so that rate is **unknown**.

### Paired comparisons and ablations

Five thousand paired product-level bootstrap resamples kept fields together and reselected the best of five rule baselines per draw. The proposal gap was **−0.56 F1 points**, percentile 95% interval **[−2.26, +0.38]**. There were 11 additional matches and 14 lost matches. For source checks the gap was **−22.80 points**, interval **[−27.81, −18.34]**. They gained 13, lost 176 and raised precision by 9.71 points. Only 137 of 600 slots survived. Neither the five-point target nor no-loss target was met. These are comparisons between policies, not 176 incorrect writes. Secondary slices are descriptive. We make no simultaneous superiority claim.

- The rules draft and final proposals had identical aggregate scores. There is no demonstrated net learned gain at that stage. Against protected fields alone, the checked policy added 64 matches and lost none. That narrower comparison cannot establish superiority over the strongest baseline.
- Without the lock, checked F1 was 20.38%. Without calibration, it was 23.40%. The latter recovered 11 additional matches. The frozen output was left unchanged. Brier score was 0.338 on emitted labeled fields. Even the 0.90 cutoff produced only 31 matches in 55 fills. Treat confidence as a ranking signal.
- The offline extraction path took 6.86 ms median and 10.19 ms p95 per title, excluding model startup, Omega, queueing, hosted calls and human review. There were zero generative extraction calls and no token charges from this study. Hosted evaluation prices and total operating costs were not measured.

| Slice | Slots | Best rules F1 | Proposals F1 | Checked F1 |
| --- | ---: | ---: | ---: | ---: |
| Office products | 300 | 50.72% | 50.31% | 31.82% |
| Grocery | 150 | 36.36% | 32.87% | 13.71% |
| Jewelry | 150 | 40.94% | 40.94% | 3.87% |
| Familiar field and value | 67 | 83.61% | 79.67% | 71.56% |
| Unfamiliar field and value | 485 | 39.37% | 38.32% | 11.17% |

Familiarity means the normalized field and value appeared together in the large WDC training file. Each row uses its own strongest rules. Low transfer on jewelry and unfamiliar values argues against automatic publication.

## Operations and business impact

The [filmed job](submission/evidence/film.json) staged three constructed records, resumed after process termination, returned one complete product, held two and recorded zero duplicate writes. Its elapsed 379.14 seconds included queueing. The [hosted control](submission/evidence/correction.json) preserved a supported pack count, corrected two fields, passed the regression check and moved from 0/1 to 1/1 grounding. No storefront publication was attempted. These tests demonstrate mechanisms. They cannot estimate production failure rates or labor savings. No merchant or human comparison group was available.

## Historical evidence kept separate

- On 112 natural Best Buy listings, typed rules reached 97.55% F1 and the historical hybrid reached 97.39%. Removing Qwen changed zero scored fields on those listings and the separate controlled stress set. These are narrow-template findings.
- On a historical 60-title manually mapped OA-Mine study, adapted rules reached 56.17% versus 28.86%. The adapted dictionary had 715 extra training examples. This comparison is unequal and uses different scoring.
- A separate [historical study](benchmark/historical-metrics.csv) used 1,000 familiar, 1,000 shifted and 899 different-schema products. Selective reasoning improved over that study's local agent on the first two cohorts (51.98% to 64.39% and 34.28% to 53.61% F1) and abstained on the third. It added 89 and 122 wrong values respectively. [Paired intervals](benchmark/historical-llm-versus-agent.json) and [execution counts](benchmark/historical-integrity.json) are preserved. That policy, training set and task differ from this release. No LLM is used in the live extractor. Optional hosted evaluation is a separate service.

## Reproduce

Install as described in [Quickstart](QUICKSTART.md). In a clean checkout obtain the [ESCI product parquet](https://media.githubusercontent.com/media/amazon-science/esci-data/main/shopping_queries_dataset/shopping_queries_dataset_products.parquet) and save it outside the repo. The reader rejects any different content hash. The optional research dependency is isolated from serving.

```powershell
.\.venv\Scripts\python.exe -m pip install duckdb==1.4.3
.\.venv\Scripts\python.exe -m benchmark.study ..\esci.parquet
.\.venv\Scripts\python.exe -m benchmark.outcomes
```

Results and raw local predictions are under `trust/state/confirmation`. Repeat scoring with `--score`. Compare counts and [paired field outcomes](benchmark/outcomes.jsonl). Timings and freeze timestamps vary. Reproduction is not a new blind evaluation.
