# SpecProof

Future AGI Hacks · Problem 01 — Real Business Problems · Track 01 — Best Agent for a Real Job

What flavor is a rocks glass?

A catalog extractor answered “Fashioned Anchor Fashioned.” The words were in the supplier title. They described glassware. A quotation check would have let a false flavor into a shopping filter.

SpecProof checks product data before a catalog team publishes it. Give it a supplier listing, required fields and an optional draft. It checks each claim against the product it belongs to, repairs mistakes with stronger evidence and returns a source-linked download. Conflicts and missing facts go to a review queue. A person controls publication.

Watch the 2:34 captioned demo (recorded execution, waits shortened)
https://github.com/lucky07-07/SpecProof/releases/latest/download/SpecProof.mp4

Try to break it
Open Guided demo → Live catalog. Change the page yield, introduce a conflicting pack count and stop Omega just after the database write. A replacement worker resumes the checkpoint, recognizes the saved revision and reads it back against the supplier text.

In the filmed challenge, 832 was the compatible printer model. SpecProof recovered the actual yield of 1,885 pages, corrected black to cyan and kept the two-pack. Of three constructed listings, one qualified for export and two needed review. The restart produced zero duplicate records. Nothing went to a storefront.

How the agent decides
Rules protect explicit facts. Trained sequence models and a span ranker propose missing values. Separate checks test ownership, units, conflicts and exact quotations. A suggestion cannot authorize export. The agent rechecks a correction and holds the record if required evidence or a passing check is missing.

In a separate constructed test, Future AGI’s hosted evaluator flagged an incorrect color and a printer code used as page yield. The agent recovered cyan and 1,240 pages. Three confirmed traces of that same example each record grounding grades of 0/1 before correction and 1/1 afterward. Those are repeat checks on one input.

Where rules win
On 112 historical Best Buy listings, checked field F1 was 97.39%. Guarded rules led at 97.55%. On 48 controlled variants, fills against absent fields fell from 38 with raw Qwen to 1 after checks, a 97.37% relative reduction. Guarded rules also made 1. Selective generative advice changed no scored fields on those two tests, so generative extraction is off.

On 450 held-out US titles, rules led proposals 43.62% to 43.06% F1. The paired 95% interval for the difference included zero. We adopted the rule for review suggestions after scoring. Checks achieved 54.62% precision at 22.83% coverage. On 354 earlier WDC listings, checks reduced absent fills from 56 to 33 versus the original extractor, while F1 fell from 87.91% to 85.31%.

Omega restart and catalog audit
https://github.com/lucky07-07/SpecProof/blob/main/submission/evidence/film.json

Hosted traces and evaluator responses
https://github.com/lucky07-07/SpecProof/blob/main/EVIDENCE_INDEX.md

Benchmarks, paired intervals and limitations
https://github.com/lucky07-07/SpecProof/blob/main/BENCHMARK_RESULTS.md

Pre-event disclosure
Only the idea existed before 15 December 2026. All implementation was done during the event.

[Presentation](https://github.com/lucky07-07/SpecProof/releases/latest/download/SpecProof.pdf) · [GitHub](https://github.com/lucky07-07/SpecProof)
