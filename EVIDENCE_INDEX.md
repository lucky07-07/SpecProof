# Judge evidence index

Open [the two-minute, 52-second demonstration](submission/SpecProof.mp4) and [saved Future AGI responses](submission/PROOF.html) first. The latter is a local rendering of API records. Open the HTML from the extracted folder. For code and tests start with [Quickstart](QUICKSTART.md).

## Evidence for each claim

| Claim to investigate | Direct artifact | Interpretation |
|---|---|---|
| A glass acquired a flavor | [Screenshot](trust/screens/flavor-detail.png), [v1 recheck](v2/reports/original-recheck.json), [historical rows](v2/reports/retrospective.fields.csv) | Find 10576019 and Flavor. Raw Qwen blank, v1 unsupported, v2 withheld |
| A digit was restored | [Operator audit](trust/docs/production-smoke.json), [highlight](trust/screens/live-correction.png) | Compare S350015 with S3500015. Separate Qwen draft and selective review. Read the other fields too |
| A replacement was rejected | [Correction history](trust/screens/protected-detail.png), [historical rows](v2/reports/retrospective.fields.csv) | Filter 15624966 and Interface. Compare consensus to no_lock |
| The lock can also fail | [Natural rows](v2/reports/natural.fields.csv) | Filter 8246134 and Manufacturer Stock Number |
| An unseen input can be interrupted | [Manual API challenge](submission/challenge.py), [during extraction](submission/evidence/manual.json), [before checkpoint](submission/evidence/early.json) | Two synthetic 12-item batches with independent random inputs. Inspect actual control, retry and resume or start events |
| A stage retry left one product | [Recorded browser job](submission/evidence/demo-run.json), [timeline](trust/screens/resumed.png), [recovery](trust/screens/demo-recovery.png) | Compare PIDs 27036 and 24068, repeated stage and a single commit |
| Real Future AGI calls | [Retrieved span tree](submission/evidence/trace.json), [paired recheck](submission/evidence/hosted.json), [screenshot](trust/screens/receipt.png) | Workflow c0a9a8842a9340e796520f44ba5d4861. Separate regrade 0d0e1cfc204c4ea2af721e2f195c92ae. Project access is needed for a new readback |
| Reliable calculations | [Independent script](submission/audit.py), [recomputed statistics](submission/evidence/rescore.json), [reconstruction](submission/evidence/reconstruction.txt) | All 45 method/cohort cells and 42 contrasts. Read [audit](AUDIT.md) for what was reused |
| Data provenance and boundaries | [Sources](ATTRIBUTION.md), [splitter](v2/dataset.py), [protocol](v2/PROTOCOL.md), [reference lock](v2/reports/reference-lock.json), [policy lock](v2/reports/policy-lock.json) | No raw WDC corpus included. Use [restore](submission/restore.py) |
| Correction-quality caveats | [Sensitivity](v2/reports/sensitivity.json), [ablation tables](BENCHMARK_RESULTS.md), [limitations](KNOWN_LIMITATIONS.md) | Inspect exact loss counts and two known annotation defects |
| Interfaces and deployment | [Architecture diagrams](ARCHITECTURE.md), [runner](specproof/omega.mjs), [API](trust/docs/openapi.json), [operator guide](trust/docs/OPERATOR.md) | Omega controls workflow steps. Local tools and the database own effects |

## Benchmark records

| Set | Field and reference evidence | Machine metrics and FI checks | Sealed predictions and interruption log |
|---|---|---|---|
| 112 natural | [CSV](v2/reports/natural.fields.csv) · [labels](v2/data/natural.reference.jsonl) | [stats](v2/reports/natural.scores.json) · [FI](v2/reports/natural.fi.json) · [by product](v2/reports/natural.fi.jsonl) | [output](v2/reports/natural.predictions.jsonl) · [events](v2/reports/natural.predictions.run.json) |
| 48 controlled stress | [CSV](v2/reports/challenge.fields.csv) · [labels](v2/data/challenge.reference.jsonl) | [stats](v2/reports/challenge.scores.json) · [FI](v2/reports/challenge.fi.json) · [by product](v2/reports/challenge.fi.jsonl) | [output](v2/reports/challenge.predictions.jsonl) · [events](v2/reports/challenge.predictions.run.json) |
| 354 historical | [CSV](v2/reports/retrospective.fields.csv) · [original outcomes](results/decisions.jsonl) | [stats](v2/reports/retrospective.scores.json) · [FI](v2/reports/retrospective.fi.json) · [by product](v2/reports/retrospective.fi.jsonl) | [output](v2/reports/retrospective.predictions.jsonl) · [events](v2/reports/retrospective.predictions.run.json) |

The [guarded rules](v2/reports/guarded.json) are a separate exploratory comparator. The [original results](results/summary.json) and the [research baseline code](v2/score.py) are retained. See [experiments](EXPERIMENTS.md) for fresh inference. Do not use the label-filtered matches export to calculate accuracy.

## Test receipts

- Python [v1](submission/evidence/legacy.txt), [v2](submission/evidence/reliability.txt), [operator](submission/evidence/trust.txt), [v1 validation](submission/evidence/legacy-results.txt), [full checks](submission/evidence/replay.txt), [portable checks](submission/evidence/portable.json).
- [Clean install run](submission/evidence/clean-install.json), [browser navigation](trust/docs/browser-test.json), [automated accessibility](trust/docs/accessibility.json), [live job and withdrawal](trust/docs/live-browser-test.json), [cold timing](submission/evidence/cold.json), [container](submission/evidence/docker.txt).
- [Original Qwen journey](submission/evidence/legacy-browser.json), [legacy report](submission/evidence/report.txt), [recorded explorer](submission/evidence/test_explorer.txt), [operator Qwen verification](submission/evidence/production-browser.txt).
- [Desktop](trust/screens/overview.png), [mobile](trust/screens/mobile.png), [dark](trust/screens/dark.png), [playground](trust/screens/playground.png), [comparison](trust/screens/natural-lab.png), [evaluation](trust/screens/evaluations.png) and [saved graded failure](trust/screens/hosted-failure.png).
- [Video format and duration](submission/evidence/media.json), [public URL checks](submission/evidence/urls.json), [slide notes](submission/SPEAKER_NOTES.md), [video storyboard](DEMO_SCRIPT.md), [compliance matrix](SUBMISSION_CHECKLIST.md). Claims of commercial impact, competition performance or complete truth are unsupported.

## Catalog release

- [Recorded cold and warm jobs with publication gate results](submission/evidence/guided.json) and [warm feed screenshot](trust/screens/feed.png)
- [Hosted trace fetched again](submission/evidence/release-trace.json) and [paired grounding grades](submission/evidence/hosted.json)
- [External evaluation](transfer/README.md), [configuration lock](transfer/lock.json), [field states](transfer/fields.json) and [scores](transfer/scores.json)
- [Release testing](RELEASE.md) and [the guided judging script](DEMO_SCRIPT.md)
