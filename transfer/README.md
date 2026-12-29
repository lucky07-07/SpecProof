# Do the extraction gains survive a new catalog?

**No advantage over the best adapted rules.** Keep deterministic extraction where the merchant has a stable schema and labeled examples. SpecProof's demonstrated value here is running the review, preserving evidence, checking the write and recovering after a stop. A rules engine could also use those controls.

## How this test differs

We used the University of Mannheim WBS group's [OA-Mine subset](https://github.com/wbsg-uni-mannheim/SelfRefinement4ExtractGPT/tree/6fbfdf3a64021db217127a234f107836c92a07e9/data/processed_datasets/oa-mine) from SelfRefinement4ExtractGPT. The source publishes separate training and test data. The original OA-Mine project and subset authors retain their rights. Only hashes, status codes, aggregates and code are distributed here. Use upstream terms for research downloads.

Before retrieving the test file we inspected the training file, fixed the [protocol](PROTOCOL.md), selected category mappings and locked the [scorer](study.py), policy and model identifiers in [lock.json](lock.json). The local timestamp is not an independent preregistration. Neither public data nor a hash proves absence from model pretraining. This was a new evaluation for this project. Future reruns are reproductions. No test-time editing of rules or mappings.

Six titles per category, ten categories. Exact normalized training and prior study title overlaps were excluded. These were sparse title annotations, without descriptions. All methods saw the same 60 titles and 240 projected slots. The best deterministic F1 among five predeclared methods is an optimistic comparison selected after scoring. The two adapted dictionaries used the 715 external training examples, an advantage the existing agent did not receive.

## Scorecard

| Method | Exact | Wrong | Missed | Unlabeled fills | Empty | Slot accuracy | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Typed | 9 | 4 | 132 | 5 | 90 | 41.25% | 11.04% |
| Guarded | 9 | 4 | 132 | 5 | 90 | 41.25% | 11.04% |
| Original dictionary rules | 13 | 9 | 123 | 16 | 79 | 38.33% | 14.21% |
| Adapted dictionary | 63 | 15 | 67 | 3 | 92 | 64.58% | 55.75% |
| Adapted dictionary + guarded fallback | 66 | 16 | 63 | 8 | 87 | 63.75% | **56.17%** |
| Trained ranker | 23 | 24 | 98 | 20 | 75 | 40.83% | 21.70% |
| Without advice | 29 | 17 | 99 | 9 | 86 | 47.92% | 29.00% |
| SpecProof with selective Qwen | 29 | 18 | 98 | 9 | 86 | 47.92% | **28.86%** |

- **Accuracy and support.** A wrong present value counts against both precision and recall. Unlabeled fills count against precision by convention. Blank predictions on unlabeled fields count toward slot accuracy. Sparse reference data cannot establish that all nine fills were hallucinations. All methods had zero emitted values absent from normalized title text. Quoting alone cannot prove correct association.
- **Schema transfer.** The native validator accepted 0/60 external category names. Manually mapping 10 categories to two existing profiles and 40 category/field pairs exposed 145 of 301 labeled positives. Only 29/145 (20%) matched with SpecProof, 66/145 (45.52%) with the best adapted rules. Counting all original positives, coverage was 9.63% and 21.93%. Unmapped fields remain unsupported. There is no automatic schema onboarding result. We did not time configuration work.
- **Corrections.** From the ranker, 38 changed selections gained 8 exact values and lost 2. Against the best adapted rules there were 9 gains and 46 losses. Against the strongest original rules there were 17 gains and one loss.
- **Model contribution.** Two successful selective requests, 286 tokens. The sole change converted a miss into a wrong value. No exact match was gained. This comparison isolates selective advice. The base learned extractor remains active without advice.
- **Workflow.** Local Omega worker 3180 was stopped after staging. Worker 7952 resumed at staging. All 60 revisions passed local schema, evidence and readback checks with zero duplicate rows. The runner took 61.18 seconds excluding setup and separate baseline scoring. No hosted score, baseline speed advantage, production performance or statistical significance is inferred.

## Reproduce

Read the [setup guide](../QUICKSTART.md) and restore pinned inputs. Use the exact model tag and digest, Node dependencies, Python environment and Ollama. From the repository root run the following.

```sh
python -m unittest discover -s trust/tests -p test_catalog.py
ollama pull qwen3:4b-instruct-2507-q4_K_M
python -m transfer.study run
```

The first command independently recomputes F1, accuracy and gains/losses from [field statuses](fields.json) without network or a model. The full run checks locked hashes and model identity, downloads pinned sources, starts local inference, stops the Omega worker and writes a separate private trial under `trust/state/final/`. Do not refreeze the study. Runtime and model outputs may vary. Compare against the [original scores and recovery events](scores.json).
