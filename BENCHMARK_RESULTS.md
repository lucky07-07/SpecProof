# SpecProof 2.0 benchmark

[Final technical audit](AUDIT.md) · [Independent rescore](submission/evidence/rescore.json) · [Measurement limits](KNOWN_LIMITATIONS.md)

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
- The SDK equality checks measure exact product correctness, no wrong emitted claim, no ranker match lost, and all changed values correct respectively. Unchanged products are excluded from correction quality. These checks use supplied labels. Only the listed individual grounding samples used hosted Turing Flash.

## Natural listings · primary test

112 products · 560 scored fields · 292 present · 268 absent. [Field decisions](v2/reports/natural.fields.csv) · [Full statistics](v2/reports/natural.scores.json) · [Sealed plans and results](v2/reports/natural.predictions.jsonl)

| Method | Correct | Absent fills | Wrong present | Misses | Precision | Recall | F1 | Perfect | Abstain |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Original rules | 121 | 7 | 36 | 135 | 73.78% | 41.44% | 53.07% | 19 | 70.71% |
| Sequence model | 111 | 4 | 18 | 163 | 83.46% | 38.01% | 52.24% | 19 | 76.25% |
| Span ranker | 138 | 8 | 34 | 120 | 76.67% | 47.26% | 58.47% | 23 | 67.86% |
| Raw Qwen | 250 | 18 | 33 | 9 | 83.06% | 85.62% | 84.32% | 66 | 46.25% |
| Literal filter | 250 | 18 | 33 | 9 | 83.06% | 85.62% | 84.32% | 66 | 46.25% |
| Self-review | 212 | 12 | 31 | 49 | 83.14% | 72.60% | 77.51% | 45 | 54.46% |
| SpecProof 1 | 181 | 14 | 35 | 76 | 78.70% | 61.99% | 69.35% | 27 | 58.93% |
| Typed rules | 279 | 1 | 0 | 13 | 99.64% | 95.55% | 97.55% | 99 | 50.00% |
| Guarded rules¹ | 279 | 1 | 0 | 13 | 99.64% | 95.55% | 97.55% | 99 | 50.00% |
| **SpecProof 2** | 280 | 3 | 0 | 12 | 98.94% | 95.89% | 97.39% | 98 | 49.46% |
| No Qwen | 280 | 3 | 0 | 12 | 98.94% | 95.89% | 97.39% | 98 | 49.46% |
| No lock | 280 | 2 | 0 | 12 | 99.29% | 95.89% | 97.56% | 99 | 49.64% |
| Raw selection scores | 285 | 10 | 0 | 7 | 96.61% | 97.60% | 97.10% | 95 | 47.32% |
| Weakened checks | 280 | 3 | 0 | 12 | 98.94% | 95.89% | 97.39% | 98 | 49.46% |
| No typed proposals | 103 | 2 | 12 | 177 | 88.03% | 35.27% | 50.37% | 17 | 79.11% |

Absent fills fell by 83.33% from raw Qwen. Calls fell by 88.39% from the two-pass pipeline. Qwen arbitration changed 0 scored fields versus running the same selector without advice.

### Paired changes from each comparator to SpecProof 2

| Comparator | Kept | Lost | Gained | New absent fills | Δ F1, 95% CI | Δ recall, 95% CI | Δ absent rate, 95% CI | p perfect | p clean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Original rules | 118 | 3 | 162 | 3 | [+37.26, +51.52] | [+47.28, +61.51] | [-3.85, +0.76] | 7.93e-21 | 1 |
| Sequence model | 111 | 0 | 169 | 1 | [+38.13, +52.36] | [+51.00, +64.56] | [-1.80, +0.77] | 8.14e-22 | 1 |
| Span ranker | 135 | 3 | 145 | 1 | [+32.41, +45.67] | [+41.81, +55.59] | [-3.88, +0.00] | 1.05e-19 | 1 |
| Raw Qwen | 245 | 5 | 35 | 2 | [+9.42, +16.80] | [+6.12, +14.38] | [-8.58, -2.65] | 4.67e-07 | 0.00947 |
| Literal filter | 245 | 5 | 35 | 2 | [+9.42, +16.80] | [+6.12, +14.38] | [-8.58, -2.65] | 4.67e-07 | 0.00947 |
| Self-review | 208 | 4 | 72 | 2 | [+15.53, +24.10] | [+18.09, +28.22] | [-6.08, -0.76] | 1.84e-13 | 0.202 |
| SpecProof 1 | 178 | 3 | 102 | 1 | [+23.53, +32.83] | [+28.72, +39.08] | [-6.79, -1.54] | 1.36e-18 | 0.0376 |
| Typed rules | 279 | 0 | 1 | 2 | [-0.70, +0.37] | [+0.00, +1.06] | [+0.00, +1.91] | 1 | 1 |
| Guarded rules¹ | 279 | 0 | 1 | 2 | [-0.70, +0.37] | [+0.00, +1.06] | [+0.00, +1.91] | — | — |
| No Qwen | 280 | 0 | 0 | 0 | [+0.00, +0.00] | [+0.00, +0.00] | [+0.00, +0.00] | 1 | 1 |
| No lock | 280 | 0 | 0 | 1 | [-0.52, +0.00] | [+0.00, +0.00] | [+0.00, +1.16] | 1 | 1 |
| Raw selection scores | 280 | 5 | 0 | 0 | [-0.90, +1.47] | [-3.34, -0.35] | [-4.51, -0.77] | 1 | 0.156 |
| Weakened checks | 280 | 0 | 0 | 0 | [+0.00, +0.00] | [+0.00, +0.00] | [+0.00, +0.00] | 1 | 1 |
| No typed proposals | 103 | 0 | 177 | 1 | [+39.92, +54.37] | [+53.63, +67.36] | [+0.00, +1.16] | 2.26e-22 | 1 |

### Resources and confidence

| Method | Calls | Tokens | Summed seconds | Mean ms / product |
| --- | --- | --- | --- | --- |
| Original rules | 0 | 0 | 0.126 | 1.13 |
| Sequence model | 0 | 0 | 0.678 | 6.05 |
| Span ranker | 0 | 0 | 3.806 | 33.98 |
| Raw Qwen | 112 | 38870 | 876.192 | 7823.14 |
| Literal filter | 112 | 38870 | 876.274 | 7823.87 |
| Self-review | 224 | 66778 | 1034.308 | 9234.90 |
| SpecProof 1 | 224 | 66778 | 1038.275 | 9270.31 |
| Typed rules | 0 | 0 | 0.037 | 0.33 |
| Guarded rules¹ | 0 | 0 | 0.136 | 1.22 |
| **SpecProof 2** | 26 | 4245 | 25.674 | 229.23 |

Omega elapsed 188.74 s, including worker startup and any recovery. In-tool verification took 7.13 s. Routing outcomes were 86 not routed, 26 ok.

| Population | Scores | n | ECE | Brier |
| --- | --- | --- | --- | --- |
| candidates | Raw | 346 | 9.60% | 0.06243 |
| candidates | Deployed | 346 | 4.88% | 0.03687 |
| accepted | Raw | 283 | 2.18% | 0.00746 |
| accepted | Deployed | 283 | 1.94% | 0.00676 |

| Min confidence | Kept | Coverage | Correct among kept |
| --- | --- | --- | --- |
| 0 | 283 | 50.54% | 98.94% |
| 0.5 | 280 | 50.00% | 99.64% |
| 0.6 | 280 | 50.00% | 99.64% |
| 0.7 | 280 | 50.00% | 99.64% |
| 0.8 | 280 | 50.00% | 99.64% |
| 0.9 | 253 | 45.18% | 100.00% |
| 0.95 | 253 | 45.18% | 100.00% |
| 0.98 | 253 | 45.18% | 100.00% |
| 0.99 | 253 | 45.18% | 100.00% |

### Observability

[Omega execution](v2/reports/natural.predictions.run.json) · Omega run workflow_run_e5130d45-fcf6-4577-9bb2-7886fc34b0ee · trace `c9f03bcbe7c34e4b92262d4aa5552f9b` (confirmed). [Evaluation trace](v2/reports/natural.fi.json) `c0e703a403bc49b387d67eae92888f52` (confirmed).

| Local FI check | Passed | Measured |
| --- | --- | --- |
| correctness | 98 | 112 |
| sufficiency | 109 | 112 |
| non_regression | 109 | 112 |
| correction | 83 | 88 |

Hosted grounding sample 2140222 returned measured with score 1.0.

## Altered listings · controlled stress test

48 products · 240 scored fields · 118 present · 122 absent. [Field decisions](v2/reports/challenge.fields.csv) · [Full statistics](v2/reports/challenge.scores.json) · [Sealed plans and results](v2/reports/challenge.predictions.jsonl)

| Method | Correct | Absent fills | Wrong present | Misses | Precision | Recall | F1 | Perfect | Abstain |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Original rules | 52 | 0 | 12 | 54 | 81.25% | 44.07% | 57.14% | 10 | 73.33% |
| Sequence model | 41 | 9 | 9 | 68 | 69.49% | 34.75% | 46.33% | 5 | 75.42% |
| Span ranker | 56 | 8 | 16 | 46 | 70.00% | 47.46% | 56.57% | 9 | 66.67% |
| Raw Qwen | 97 | 38 | 16 | 5 | 64.24% | 82.20% | 72.12% | 12 | 37.08% |
| Literal filter | 97 | 38 | 16 | 5 | 64.24% | 82.20% | 72.12% | 12 | 37.08% |
| Self-review | 77 | 14 | 11 | 30 | 75.49% | 65.25% | 70.00% | 16 | 57.50% |
| SpecProof 1 | 73 | 12 | 17 | 28 | 71.57% | 61.86% | 66.36% | 11 | 57.50% |
| Typed rules | 103 | 13 | 0 | 15 | 88.79% | 87.29% | 88.03% | 25 | 51.67% |
| Guarded rules¹ | 103 | 1 | 0 | 15 | 99.04% | 87.29% | 92.79% | 34 | 56.67% |
| **SpecProof 2** | 104 | 1 | 0 | 14 | 99.05% | 88.14% | 93.27% | 35 | 56.25% |
| No Qwen | 104 | 1 | 0 | 14 | 99.05% | 88.14% | 93.27% | 35 | 56.25% |
| No lock | 104 | 1 | 0 | 14 | 99.05% | 88.14% | 93.27% | 35 | 56.25% |
| Raw selection scores | 106 | 7 | 0 | 12 | 93.81% | 89.83% | 91.77% | 31 | 52.92% |
| Weakened checks | 104 | 13 | 1 | 13 | 88.14% | 88.14% | 88.14% | 26 | 50.83% |
| No typed proposals | 40 | 0 | 4 | 74 | 90.91% | 33.90% | 49.38% | 6 | 81.67% |

Absent fills fell by 97.37% from raw Qwen. Calls fell by 83.33% from the two-pass pipeline. Qwen arbitration changed 0 scored fields versus running the same selector without advice.

### Paired changes from each comparator to SpecProof 2

| Comparator | Kept | Lost | Gained | New absent fills | Δ F1, 95% CI | Δ recall, 95% CI | Δ absent rate, 95% CI | p perfect | p clean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Original rules | 50 | 2 | 54 | 1 | [+25.23, +48.24] | [+32.03, +56.36] | [+0.00, +2.56] | 1.55e-05 | 1 |
| Sequence model | 40 | 1 | 64 | 1 | [+37.78, +57.52] | [+42.74, +64.49] | [-11.77, -2.29] | 2.42e-08 | 0.15 |
| Span ranker | 53 | 3 | 51 | 1 | [+26.80, +47.66] | [+29.27, +52.73] | [-10.83, -1.56] | 9.55e-06 | 0.195 |
| Raw Qwen | 93 | 4 | 11 | 0 | [+15.66, +26.96] | [+0.00, +11.97] | [-39.52, -21.95] | 1.55e-05 | 9.69e-08 |
| Literal filter | 93 | 4 | 11 | 0 | [+15.66, +26.96] | [+0.00, +11.97] | [-39.52, -21.95] | 1.55e-05 | 9.69e-08 |
| Self-review | 75 | 2 | 29 | 1 | [+15.67, +31.19] | [+15.08, +30.97] | [-17.65, -4.39] | 0.000126 | 0.0308 |
| SpecProof 1 | 71 | 2 | 33 | 1 | [+19.93, +34.54] | [+18.49, +34.48] | [-14.88, -3.97] | 2.12e-05 | 0.0308 |
| Typed rules | 103 | 0 | 1 | 0 | [+2.85, +7.71] | [+0.00, +2.59] | [-14.78, -5.13] | 0.00977 | 0.00537 |
| Guarded rules¹ | 103 | 0 | 1 | 0 | [+0.00, +1.47] | [+0.00, +2.59] | [+0.00, +0.00] | — | — |
| No Qwen | 104 | 0 | 0 | 0 | [+0.00, +0.00] | [+0.00, +0.00] | [+0.00, +0.00] | 1 | 1 |
| No lock | 104 | 0 | 0 | 0 | [+0.00, +0.00] | [+0.00, +0.00] | [+0.00, +0.00] | 1 | 1 |
| Raw selection scores | 104 | 2 | 0 | 0 | [-0.77, +3.80] | [-4.20, +0.00] | [-8.87, -1.63] | 0.656 | 0.188 |
| Weakened checks | 104 | 0 | 0 | 0 | [+2.81, +7.63] | [+0.00, +0.00] | [-14.78, -5.13] | 0.0156 | 0.00537 |
| No typed proposals | 40 | 0 | 64 | 1 | [+34.00, +55.26] | [+43.85, +65.22] | [+0.00, +2.56] | 4.47e-08 | 1 |

### Resources and confidence

| Method | Calls | Tokens | Summed seconds | Mean ms / product |
| --- | --- | --- | --- | --- |
| Original rules | 0 | 0 | 0.076 | 1.58 |
| Sequence model | 0 | 0 | 0.254 | 5.29 |
| Span ranker | 0 | 0 | 2.070 | 43.13 |
| Raw Qwen | 48 | 17094 | 264.221 | 5504.60 |
| Literal filter | 48 | 17094 | 264.282 | 5505.87 |
| Self-review | 96 | 29698 | 340.251 | 7088.57 |
| SpecProof 1 | 96 | 29698 | 342.409 | 7133.53 |
| Typed rules | 0 | 0 | 0.019 | 0.40 |
| Guarded rules¹ | 0 | 0 | 0.067 | 1.39 |
| **SpecProof 2** | 16 | 2593 | 13.832 | 288.18 |

Omega elapsed 77.26 s, including worker startup and any recovery. In-tool verification took 4.19 s. Routing outcomes were 32 not routed, 16 ok.

| Population | Scores | n | ECE | Brier |
| --- | --- | --- | --- | --- |
| candidates | Raw | 159 | 22.53% | 0.21980 |
| candidates | Deployed | 159 | 20.37% | 0.21048 |
| accepted | Raw | 105 | 1.12% | 0.00944 |
| accepted | Deployed | 105 | 1.41% | 0.00777 |

| Min confidence | Kept | Coverage | Correct among kept |
| --- | --- | --- | --- |
| 0 | 105 | 43.75% | 99.05% |
| 0.5 | 105 | 43.75% | 99.05% |
| 0.6 | 105 | 43.75% | 99.05% |
| 0.7 | 105 | 43.75% | 99.05% |
| 0.8 | 105 | 43.75% | 99.05% |
| 0.9 | 101 | 42.08% | 100.00% |
| 0.95 | 101 | 42.08% | 100.00% |
| 0.98 | 101 | 42.08% | 100.00% |
| 0.99 | 101 | 42.08% | 100.00% |

### Observability

[Omega execution](v2/reports/challenge.predictions.run.json) · Omega run workflow_run_7af726de-9f18-4e33-b8e2-6cb255488c56 · trace `c935ea923b524e06af1631a9ef25be03` (confirmed). [Evaluation trace](v2/reports/challenge.fi.json) `951f08fb7bde450bb843e34b28b947ab` (confirmed).

| Local FI check | Passed | Measured |
| --- | --- | --- |
| correctness | 35 | 48 |
| sufficiency | 47 | 48 |
| non_regression | 45 | 48 |
| correction | 34 | 40 |

Hosted grounding sample 9784092 returned measured with score 1.0.

### Stress slices

| Transformation | Products | V2 perfect | V2 absent fills | V2 misses | V2 F1 | Raw Qwen absent fills |
| --- | --- | --- | --- | --- | --- | --- |
| ambiguous | 12 | 9 | 0 | 4 | 93.33% | 10 |
| contradictory | 12 | 9 | 0 | 3 | 94.12% | 13 |
| incomplete | 12 | 10 | 1 | 1 | 96.30% | 1 |
| adversarial | 12 | 7 | 0 | 6 | 89.66% | 14 |

## WDC-PAVE · previously evaluated products

354 products · 5,465 scored fields · 2,309 present · 3,156 absent. [Field decisions](v2/reports/retrospective.fields.csv) · [Full statistics](v2/reports/retrospective.scores.json) · [Sealed plans and results](v2/reports/retrospective.predictions.jsonl)

| Method | Correct | Absent fills | Wrong present | Misses | Precision | Recall | F1 | Perfect | Abstain |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Original rules | 1509 | 139 | 332 | 468 | 76.21% | 65.35% | 70.37% | 66 | 63.77% |
| Sequence model | 1902 | 40 | 138 | 269 | 91.44% | 82.37% | 86.67% | 134 | 61.94% |
| Span ranker | 1935 | 55 | 119 | 255 | 91.75% | 83.80% | 87.60% | 145 | 61.41% |
| Raw Qwen | 1632 | 409 | 508 | 169 | 64.03% | 70.68% | 67.19% | 53 | 53.36% |
| Literal filter | 1631 | 407 | 480 | 198 | 64.77% | 70.64% | 67.58% | 53 | 53.92% |
| Self-review | 1320 | 102 | 296 | 693 | 76.83% | 57.17% | 65.56% | 27 | 68.56% |
| SpecProof 1 | 1977 | 56 | 156 | 176 | 90.32% | 85.62% | 87.91% | 159 | 59.95% |
| Typed rules | 40 | 2 | 24 | 2245 | 60.61% | 1.73% | 3.37% | 0 | 98.79% |
| Guarded rules¹ | 38 | 2 | 24 | 2247 | 59.38% | 1.65% | 3.20% | 0 | 98.83% |
| **SpecProof 2** | 1876 | 32 | 105 | 328 | 93.19% | 81.25% | 86.81% | 127 | 63.17% |
| No Qwen | 1870 | 33 | 105 | 334 | 93.13% | 80.99% | 86.63% | 127 | 63.26% |
| No lock | 1866 | 32 | 103 | 340 | 93.25% | 80.81% | 86.59% | 125 | 63.39% |
| Raw selection scores | 1884 | 32 | 105 | 320 | 93.22% | 81.59% | 87.02% | 128 | 63.02% |
| Weakened checks | 1880 | 35 | 106 | 323 | 93.02% | 81.42% | 86.84% | 127 | 63.02% |
| No typed proposals | 1870 | 30 | 100 | 339 | 93.50% | 80.99% | 86.80% | 126 | 63.40% |

Absent fills fell by 92.18% from raw Qwen. Calls fell by 88.84% from the two-pass pipeline. Qwen arbitration changed 13 scored fields versus running the same selector without advice.

### Paired changes from each comparator to SpecProof 2

| Comparator | Kept | Lost | Gained | New absent fills | Δ F1, 95% CI | Δ recall, 95% CI | Δ absent rate, 95% CI | p perfect | p clean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Original rules | 1424 | 85 | 452 | 20 | [+14.70, +18.25] | [+13.87, +17.98] | [-4.23, -2.56] | 3.53e-11 | 9.44e-10 |
| Sequence model | 1856 | 46 | 20 | 2 | [-0.49, +0.80] | [-1.86, -0.38] | [-0.48, -0.06] | 0.861 | 1 |
| Span ranker | 1866 | 69 | 10 | 2 | [-1.34, -0.23] | [-3.32, -1.79] | [-1.06, -0.42] | 0.00194 | 0.00028 |
| Raw Qwen | 1404 | 228 | 472 | 20 | [+17.33, +22.00] | [+8.04, +13.19] | [-13.32, -10.57] | 7.42e-12 | 1.19e-48 |
| Literal filter | 1404 | 227 | 472 | 20 | [+16.99, +21.60] | [+8.08, +13.24] | [-13.26, -10.51] | 7.42e-12 | 2.13e-48 |
| Self-review | 1162 | 158 | 714 | 29 | [+18.97, +23.63] | [+21.52, +26.71] | [-2.92, -1.50] | 7.03e-22 | 4.82e-08 |
| SpecProof 1 | 1867 | 110 | 9 | 2 | [-1.74, -0.45] | [-5.25, -3.50] | [-1.11, -0.44] | 5.34e-07 | 0.000168 |
| Typed rules | 38 | 2 | 1838 | 30 | [+81.48, +85.40] | [+77.34, +81.71] | [+0.62, +1.31] | 1.53e-37 | 6.71e-08 |
| Guarded rules¹ | 38 | 0 | 1838 | 30 | [+81.65, +85.55] | [+77.46, +81.78] | [+0.62, +1.31] | — | — |
| No Qwen | 1868 | 2 | 8 | 0 | [-0.03, +0.39] | [+0.00, +0.53] | [-0.10, +0.00] | 1 | 1 |
| No lock | 1865 | 1 | 11 | 0 | [-0.05, +0.51] | [+0.17, +0.75] | [+0.00, +0.00] | 1 | 1 |
| Raw selection scores | 1876 | 8 | 0 | 0 | [-0.36, -0.08] | [-0.60, -0.13] | [+0.00, +0.00] | 1 | 1 |
| Weakened checks | 1876 | 4 | 0 | 0 | [-0.14, +0.08] | [-0.35, -0.04] | [-0.22, +0.00] | 1 | 1 |
| No typed proposals | 1867 | 3 | 9 | 2 | [-0.23, +0.27] | [-0.04, +0.62] | [+0.00, +0.16] | 1 | 1 |

### Resources and confidence

| Method | Calls | Tokens | Summed seconds | Mean ms / product |
| --- | --- | --- | --- | --- |
| Original rules | 0 | 0 | 0.227 | 0.64 |
| Sequence model | 0 | 0 | 1.284 | 3.63 |
| Span ranker | 0 | 0 | 4.819 | 13.61 |
| Raw Qwen | 354 | 147759 | 4447.159 | 12562.60 |
| Literal filter | 354 | 147759 | 4447.300 | 12562.99 |
| Self-review | 708 | 282350 | 6263.146 | 17692.50 |
| SpecProof 1 | 708 | 282350 | 6268.256 | 17706.94 |
| Typed rules | 0 | 0 | 0.157 | 0.44 |
| Guarded rules¹ | 0 | 0 | 0.150 | 0.42 |
| **SpecProof 2** | 79 | 17681 | 62.011 | 175.17 |

Omega elapsed 281.45 s, including worker startup and any recovery. In-tool verification took 9.10 s. Routing outcomes were 275 not routed, 79 ok.

| Population | Scores | n | ECE | Brier |
| --- | --- | --- | --- | --- |
| candidates | Raw | 2833 | 2.63% | 0.09010 |
| candidates | Deployed | 2833 | 2.79% | 0.09138 |
| accepted | Raw | 2013 | 1.81% | 0.05447 |
| accepted | Deployed | 2013 | 1.95% | 0.05507 |

| Min confidence | Kept | Coverage | Correct among kept |
| --- | --- | --- | --- |
| 0 | 2013 | 36.83% | 93.19% |
| 0.5 | 1963 | 35.92% | 93.94% |
| 0.6 | 1896 | 34.69% | 95.04% |
| 0.7 | 1820 | 33.30% | 95.99% |
| 0.8 | 1726 | 31.58% | 96.76% |
| 0.9 | 1531 | 28.01% | 97.98% |
| 0.95 | 1443 | 26.40% | 98.27% |
| 0.98 | 1280 | 23.42% | 98.59% |
| 0.99 | 1218 | 22.29% | 98.60% |

### Observability

[Omega execution](v2/reports/retrospective.predictions.run.json) · Omega run workflow_run_c220bf08-2f48-4d4e-a360-b418f533529f · trace `2bc43580d6b842e4a90c97709575d7f1` (confirmed). [Evaluation trace](v2/reports/retrospective.fi.json) `124a6ecf5599453892c99991509bbbca` (confirmed).

| Local FI check | Passed | Measured |
| --- | --- | --- |
| correctness | 127 | 354 |
| sufficiency | 246 | 354 |
| non_regression | 290 | 354 |
| correction | 52 | 136 |

Hosted grounding sample 10576019 returned measured with score 1.0.

## Reference sensitivity after unblinding

A review of explicit singular page counts found two omitted yields. The frozen tables above remain primary. This secondary analysis adds only the missing numbers to the affected references for every method. [Complete secondary scores](v2/reports/sensitivity.json).

| Split | SKU | Added quote | Method | Absent fills | F1 |
| --- | --- | --- | --- | --- | --- |
| natural | 7441869 | 620 Page | Raw Qwen | 17 | 84.51% |
| natural | 7441869 | 620 Page | Typed rules | 0 | 97.73% |
| natural | 7441869 | 620 Page | Guarded rules¹ | 0 | 97.73% |
| natural | 7441869 | 620 Page | **SpecProof 2** | 2 | 97.57% |
| challenge | 4660138 | 240 Page | Raw Qwen | 37 | 71.85% |
| challenge | 4660138 | 240 Page | Typed rules | 13 | 87.66% |
| challenge | 4660138 | 240 Page | Guarded rules¹ | 1 | 92.38% |
| challenge | 4660138 | 240 Page | **SpecProof 2** | 1 | 92.86% |

## Separate external transfer study

See the [frozen OA-Mine evaluation](transfer/README.md) for all methods and field-level evidence. No pooling with the studies above. On 240 projected slots, the adapted dictionary with guarded fallback led at 56.17% F1. SpecProof scored 28.86%, versus 29.00% without selective advice. All 60 revisions survived a real post-write interruption with zero duplicate rows.
