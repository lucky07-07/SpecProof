# Earlier technical review · 29 December 2026

This is the prior release audit. See [current release checks](RELEASE.md) for new tests, rights and publication status.

**Verdict**  
Suitable for a local Track 1 demonstration and owner review. At that review, publication, owner disclosure and portal acceptance remained outstanding. The data support fewer absent-label fills versus raw Qwen. The primary study does not establish a win against strong typed rules or a benefit attributable to selective model advice.

## Findings by severity

| Severity | Finding | Resolution or remaining risk |
|---|---|---|
| Critical for submission | The project tree contains operational state, dependency folders and local credentials. A published repo is required | Built an allowlisted release from the sealed experiment, excluding operator state, keys, raw WDC files, caches and dependency trees. The entrant supplies the disclosure separately |
| High | Recorded output used reference labels to select matches, but the UI offered the same export label as live mode | Differentiated reference-filtered and source-checked exports, added API selection metadata and a regression test. Evaluate from full audit or predictions only |
| High | The historical Flavor shortcut compared raw Qwen with v2. Both were blank, hiding the real error | Added the SpecProof 1 field and outcome from the frozen CSV. The drawer highlights the bad source phrase. A browser assertion checks attribution |
| High | The overview implied every claim was verified and suggested a fixed model price | Replaced the universal claim with mode-specific wording. Distinguished matched values, changed claims and source checks. Show unmetered local inference and unknown hosted charges |
| High | An ordinary checkout could omit model files, raw responses or the historical ledger | Added byte-preserving release rules, a source-stripped seed and SHA-checked publisher restore. Verified separate environment setup, restored replay and browser execution |
| High | A cold hosted run required 508.18 seconds, incompatible with a reliable three-minute live slot | Demonstrate a warmed local execution and clearly separate recorded hosted checks. Hosted startup latency remains unresolved |
| High research risk | Strong rules slightly outperform the hybrid on the new primary set. V2 loses recall on older products | Keep all baselines, failed cases and intervals visible. No general superiority or zero-loss assertion |
| Medium | Incomplete study labels and templated listings | Retain frozen scores. Report corrected-label sensitivity separately. Require a new independent merchant study before a deployment claim |
| Medium | A first version of the interruption harness expected a checkpoint even before the first one existed | Observed successful restart from input. Split the test into early and during-extraction cases. Both passed, with a separate write-boundary test |
| Medium | The legacy README started the earlier server | Preserve it as [historical documentation](LEGACY_README.md). Route judges to the operator application and a clean setup |
| Medium | A large public corpus has uncertain redistribution terms | Package publisher retrieval with hash checks instead of redistributing the corpus. The MIT decision covers original code only. See [dataset terms](ATTRIBUTION.md) |

## Methods

The [independent rescorer](submission/audit.py) imports no application scoring code. It reads the field files, label files, guarded predictions and stored decisions. It checks 45 method/cohort rows, 42 paired contrasts, exact product disagreement counts, two-sided binomial probabilities, Holm families and 5,000 matched product bootstrap draws. The independent field totals, rounded intervals and recorded product-level p-values agreed. [Results](submission/evidence/rescore.json)

A [second pass](submission/reconstruct.py) used the research implementation to regenerate comparator outputs and ablations from cached inference. It checked the guarded control, calibration, coverage, call and token totals. It did not regenerate every Qwen reply, retrain the ranker, independently re-annotate the data or reproduce elapsed times. A pre-existing original-results validator checked 354 products, 5,465 fields and 2,189 original quotes. [Reconstruction](submission/evidence/reconstruction.txt) · [Original check](submission/evidence/legacy-results.txt)

The complete workspace replay verified all 418 legacy file digests. Portable replay verifies the 46 retained files and explicitly omits 372 original runtime items. Both checked 514 products, 8,345 decisions, 2,481 literal quotations, journals, final values, stage counts and FI records. Scoring covers 6,265 field instances. The remainder are extra office-schema decisions. No observed duplicate staged products. [Full](submission/evidence/replay.txt) · [Portable](submission/evidence/portable.json)

## Independence and fairness

- WDC training sets and test IDs and cluster IDs are disjoint. Best Buy development, calibration, natural and challenge IDs and normalized titles are disjoint. The [sampler](v2/dataset.py) also filters names, model codes and UPCs. [Policy](v2/reports/policy-lock.json) and [reference](v2/reports/reference-lock.json) hashes support replay. The locks do not prove that nobody ever saw public listings or that a foundation model never trained on them.
- The 112-item primary set is distinct from 48 intentionally modified cases and from 354 previously evaluated historical items. The WDC sample used for hosted debugging is selected by ID for grading. Example shortcuts select saved inputs or saved records. The selection policy does not answer live tasks by product ID.
- The simplest comparison is the same five fields under the same labels. Methods differ in training, tools and operating cost. Post-hoc guarded rules are outside the original significance family. Scores on this version are now development knowledge for future work.
- Product-level F1 differences versus raw Qwen and typed rules have respective 95% intervals of +9.42 to +16.80 and −0.70 to +0.37 percentage points. Historical F1 versus v1 has a negative interval of −1.74 to −0.45 points. The Holm-adjusted no-absent-fill test versus raw Qwen is 0.00947. It is a test of products, separate from F1.
- A successful correction in the overview uses the Qwen draft as comparator. The FI changed-product metric requires all differences from the trained ranker to match their labels. Natural 83/88, challenge 34/40 and historical 52/136 passed. The protection mechanism is demonstrably imperfect.

## Direct examination

**Flavor, 10576019.** A title substring became a property value in SpecProof 1. Raw Qwen omitted the field. The context check now blocks it. The new paired hosted recheck gave 0 and 1. The revised record still misses Brand, Product Type and Packing Type and differs from the exact reference on “11 oz.”. Hosted grading therefore cannot stand in for reference accuracy.

**Stock code, 10576019.** A separate Qwen operator draft emitted S350015. The source contains S3500015 at title positions [15, 23). The selected code matches. The workflow retrieved a public hosted trace with ten spans, including two stage calls. The local run journal shows one commit and zero duplicate rows.

**Protected value, 15624966.** The selector retained SAS. The more verbose proposal would fail the exact benchmark, although it may be semantically equivalent. **Counterexample, 8246134.** The evidence lock kept DG1TR against an absent reference. Turning the lock off removed this error.

## Acceptance gate

| Test | Observed result |
|---|---|
| Python suites | 7 original, 14 reliability, 12 operator. 33 passed, 0 failed |
| Installed release | New virtual environment, locked dependencies, npm install, pip check, frontend build, all readiness checks, Chrome navigation and live interruption passed |
| Browser | Eight operator views on desktop and mobile, themes, filters, invalid uploads, evidence, recorded failure and protected case. Live injection, downloads, recovery and withdrawal passed |
| Accessibility | 16 view/theme combinations. Zero reported violations in the selected axe checks. This is a partial automated assessment |
| Legacy browser and field explorer | Original report, original local Qwen stop and restart, offline field filters and responsive checks passed |
| Container | Authentication, idempotency, network-disabled local interruption, conflict handling and verified readback passed |
| Fresh interrupted runs | During extraction 12/12 and before checkpoint 12/12 completed with zero duplicates. A distinct post-commit demo staged one product in 20.34 seconds |
| Hosted check | Eight stored trace IDs re-confirmed, one new paired trace confirmed. Ten workflow spans retrieved directly. Fresh Turing Flash grades measured 0 and 1 |
| Assets | Eight reviewed slides with notes, PDF rendered and text checked, MP4 decoded with audio and English subtitles. Duration 172.02 seconds |
| External | Public links reachable. Dashboard redirects to sign-in. Public GitHub clone and portal upload remain untested |

The [evidence index](EVIDENCE_INDEX.md) links each result. The initial screen recording attempt collapsed an already-open claims panel. The capture now checks visibility. The PDF uses rendered slides with searchable text because the live editor produced no local PowerPoint export. The editable source remains in Spaces.
