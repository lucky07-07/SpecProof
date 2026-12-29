# SpecProof · Evidence for every catalog claim

**Tagline**  
Check the claim before it becomes a product specification.

**Entry**  
Future AGI Hacks · Problem 01, Real business problems · Track 01, Best agent for a real job · Omega

| Portal item | Prepared value |
|---|---|
| Project title | SpecProof |
| Public GitHub repository | <https://github.com/lucky07-07/SpecProof> |
| Demo video | <https://github.com/lucky07-07/SpecProof/releases/download/v3.0.0/SpecProof.mp4> · [MP4](submission/SpecProof.mp4) |
| Deployment | No public application endpoint. [Local and Docker commands](DEPLOY.md) |
| Tracing and evaluation proof | [API trace and recheck screenshot](trust/screens/receipt.png) · [hosted grades in the app](trust/screens/hosted-failure.png) · [operator view](trust/screens/live-evaluation.png) |
| Slides | [Eight-slide PDF](submission/SpecProof.pdf) and [talk track](submission/SPEAKER_NOTES.md) |
| Team, contact and registration | Owner to confirm in the signed-in portal |
| Work before 15 December 2026 | Owner disclosure pending. List any existing code, models, designs or research and the additions made during the event. Do not infer a negative declaration from local file dates. |

## 50 words

SpecProof checks AI-generated catalog claims against supplier listings, corrects supported errors and withholds uncertain values. Omega resumes interrupted work without duplicating staged products in our tests. Future AGI traces and evaluations expose mistakes, including harmful corrections. Judges can supply a new listing, stop the worker and inspect the underlying evidence.

## 150 words

A retailer’s product feed can turn an innocent phrase into a false specification. Our original extractor assigned a flavor to a drinking glass using words copied directly from its title. SpecProof checks which product and property each phrase describes before accepting a value. Trained extraction, field rules and optional Qwen review propose alternatives. A separate policy can reject a replacement, keep an existing value or leave a field blank. Omega coordinates the work and resumes interrupted runs. Future AGI traces and evaluations expose what happened. On 112 natural listings, SpecProof reduced fills on fields labeled absent from 18 to 3 versus raw Qwen, while increasing correct values from 250 to 280. Typed rules narrowly led on F1. Judges can submit a new listing, stop the worker during processing and inspect each individual decision, source quotation and database write. The system stages results privately for human review before any downstream use.

## Problem and intended user

A catalog manager at a small retailer turns supplier descriptions into product fields. A compatible printer model can become the cartridge’s stock number. A case quantity can become a unit count. A plausible value with a real quotation may slip through manual review. The owner needs a way to find the exact evidence, reject risky changes and recover a partially completed batch. No customer time study or monetary savings claim accompanies this entry.

## What we built

SpecProof receives a listing and optional existing field values. It generates alternatives using a trained sequence extractor, a span ranker and field-specific rules. It checks title and description offsets, the property that owns each value, conflicting quantities and untrusted text. Optional model review addresses selected disagreements. A separate policy decides which supported values may replace protected candidates. The result is a private catalog revision with a per-field explanation, review flags and an exportable audit trail.

A real failure shaped the design. Our first pipeline accepted a flavor for a drinking glass. A hosted evaluation identified the mismatch. The updated context check withholds that field, and disabling parts of the semantic checks brings the error back on this historical item. The new system also restored a missing zero in the stock number. It missed other labeled properties and lost a punctuation-sensitive size match. This is a documented regression example, outside the primary test.

## How the agent handles hallucinations

A matching phrase can describe the wrong item or property. SpecProof checks the phrase in its source context, considers competing spans and requires evidence for a change. The model may advise on a dispute. The acceptance policy can reject its advice, keep an independently supported value or withhold a field. A second pass reopens the saved revision and checks the schema, quotes and write history. Frozen labels measure missed values, incorrect additions and damage to earlier correct answers. Operators can inspect the evidence and withdraw a revision. No policy guarantees semantic truth.

## Technical contribution

Retrieval locates relevant text. A self-review prompt can repeat an earlier error, and a judge score alone does not specify a safe replacement. Conventional extraction selects values. Observability records the result. SpecProof combines field-level attribution, selective review, protection of an existing value, a durable local write and measured correction losses. Our contribution is this integration and its falsifiable evaluation. We make no priority claim about individual algorithms.

## Stack and sponsor use

- Python 3.13, aiohttp, Pydantic, SQLite, scikit-learn, CRF sequence tagging and a local ranker. The browser uses HTML, CSS and JavaScript. Playwright and axe-core test it.
- Node 24 and @future-agi/omega-core 1.15.3 run five tool stages and resume checkpoints. The supervisor manages process replacement. SQLite enforces one visible effect per job and product. This is a bounded workflow with data-dependent decisions.
- Future AGI TraceAI and OpenTelemetry export workflow spans. The FI evaluation SDK runs local schema and equality checks. Selected Turing Flash requests grade grounding. Hosted scoring is sampled and optional for an operator. The [evidence page](submission/PROOF.html) distinguishes the workflow from a separate paired recheck.
- Ollama can serve Qwen3 4B Instruct locally. Local consensus uses the trained extractor and rules without a generative call. No external publishing connector runs.

## Results, impact and limits

On 112 natural listings, five fields each, correct values rose from 181 for SpecProof 1 to 280 for SpecProof 2. Fills on absent labels fell from 14 to 3. Raw Qwen scored 84.32% F1, v2 97.39%, typed rules 97.55%. Model advice made no scored difference in this cohort. The 48 controlled stress listings and 354 historical products are separate studies. On the historical set v2 reduced absent fills from 56 to 32 versus v1 but lost 110 formerly correct values and gained nine. See [full results](BENCHMARK_RESULTS.md).

In a separate [60-product external test](transfer/README.md) using manual projections, SpecProof scored 28.86% F1. Adapted rules led at 56.17%. The one selective advice change introduced a wrong value. Omega resumed after interruption and verified all 60 staged records with no duplicates. The job checks and accuracy metrics answer different questions.

The operational benefit we can demonstrate is a reviewable staged batch, with evidence and a repeatable recovery test. We have no measured production return on investment. Next, recruit an independent merchant, collect double-reviewed labels, compare operator minutes against typed rules, and evaluate cost-weighted correction losses on a locked future batch. Purchase-order lines and support records are future experiments.

## Demo

[Three-minute recording and live directions](DEMO_SCRIPT.md) · [Questions](JUDGE_QA.md) · [Official compliance checklist](SUBMISSION_CHECKLIST.md). The public dashboard requires sign-in. Field names beyond the guide, upload size restrictions and any extra attestations remain unconfirmed.
