# SpecProof

**What flavor is a rocks glass?** The original extractor wrote “Fashioned Anchor Fashioned” into a flavor field. Every word appeared in the title. The relationship was wrong.

SpecProof is an autonomous product catalog quality assurance agent for e-commerce teams. It checks draft specifications against a listing, corrects supported errors, withholds doubtful claims and challenges replacements that could damage a good value. It stages a reviewable record and checks what was written. An operator controls any downstream use.

[Watch the 2:52 demo](submission/SpecProof.mp4) · [Run it locally](QUICKSTART.md) · [Open the slide deck](submission/SpecProof.pdf) · [Inspect the evidence](EVIDENCE_INDEX.md)

![SpecProof checks whether an exact quote describes a product’s flavor](trust/screens/guided.png)

## Challenge it live

Future AGI Hacks · Problem 01, real business problems · Track 01, best agent for a real job.

On Windows with Python 3.13 and Node 24, unpack a trusted release, open PowerShell here and run `.\Start-SpecProof.ps1`. Visit [the local workspace](http://127.0.0.1:8812/). The first launch downloads dependencies and pinned public research inputs. Local mode needs no account, GPU or API key. See [setup and offline options](QUICKSTART.md).

Start with [Guided demo](http://127.0.0.1:8812/#guide). The first three steps use recorded examples and Future AGI results. In the fourth, change any supplier text, run Omega and interrupt it. Inspect the resumed job and download the ready catalog. [See the measured example](submission/evidence/guided.json). The local job does not publish to a storefront.

| Supplier problem | What the operator sees |
|---|---|
| A printer model number was used for page yield | The source-backed yield and the exact supporting span |
| The draft says black and the listing only supports magenta | The unsupported draft and the selected color |
| The title and description give competing pack sizes | A hold with the conflicting field named |
| A required value is absent | A review item, excluded from the publication feed |

The strict feed requires verified evidence for every requested field, an active commit and successful readback. Hosted runs also require a passing measured item grade. A justified omission may be safe to display in the audit but insufficient to publish. Review [the release policy](trust/docs/OPERATOR.md). Explore the [impact calculator](http://127.0.0.1:8812/#impact) with your own volumes, labor minutes, rate and operating costs. The output is a scenario. We have no production savings estimate.

## Other ways to test

1. Open **Playground**. Provide a new supplier listing and optional existing claims. Change the values as you like.
2. Choose **Local consensus**, enable **Interrupt after staging** and start the run. For an unscheduled stop, use **Interrupt worker** during a running job instead.
3. Check **Agent monitor** and **Recovery** for a process change, checkpoint and completed readback. Compare the source in **Claim inspector** with both JSON exports. A missing value can be the right response.
4. Open **Future AGI** in Recorded mode to inspect real evaluations. [Saved API evidence](submission/PROOF.html) works without credentials. The **Research lab** compares methods on frozen inputs. Recorded results never incorporate play sessions.

## What the evidence supports

| Evaluation | Raw Qwen absent fills | SpecProof 1 | SpecProof 2 | Important comparison |
|---|---:|---:|---:|---|
| 112 primary natural listings | 18 | 14 | 3 | Typed rules had 1 and led F1 by 0.16 points |
| 48 separate modified listings | 38 | 12 | 1 | Exploratory guarded rules also had 1 |
| 354 previously evaluated listings | 409 | 56 | 32 | V2 lost 110 correct v1 values and gained 9 |

An absent fill means the reference marks a field absent but the method emits a value. Some labels are incomplete. On the primary study, v2 found 280 correct values versus 250 for raw Qwen. Removing selective Qwen advice changed no scored field there. We recommend a rules-first decision for narrow stable formats. The agent's strongest demonstration is an inspectable, interruptible catalog job with explicit evidence and measured failure modes.

[Benchmark](BENCHMARK_RESULTS.md) · [Independent audit](AUDIT.md) · [Limits](KNOWN_LIMITATIONS.md) · [Architecture](ARCHITECTURE.md) · [Three-minute walkthrough](DEMO_SCRIPT.md) · [Judge questions](JUDGE_QA.md)

**Why not rules alone?** On natural listings typed rules won 97.55% to 97.39% F1. Selective advice changed zero scored fields on both natural and stress cohorts. In a [separate locked OA-Mine transfer study](transfer/README.md), SpecProof beat the best existing rules 28.86% to 14.21% F1. A dictionary using external training labels with guarded fallback won at 56.17%. Qwen changed one field incorrectly. None of the ten new categories worked natively. Our evidence favors rules on a known format. The job-level contribution is a recoverable, auditable review and export process.

[Release checks](RELEASE.md) · [Deployment commands](DEPLOY.md) · [MIT for original code](LICENSE)

## Repository map

| Path | Purpose |
|---|---|
| `trust/` | Operator dashboard, API, job supervision, authentication, tests, screenshots and deployment guide |
| `specproof/` | Shared Omega runner, extractors, original policy and model interface |
| `v2/` | Evidence rules, consensus, journal, evals, frozen protocols, predictions, score tables and replay |
| `data/`, `models/`, `results/` | WDC schema and restored inputs, fitted local models and original experiment outputs |
| `tests/`, `web/` | Original regression suite and earlier UI |
| `transfer/` | Locked external test, per-field scores, method comparison and process evidence |
| `submission/` | Narrated video, subtitles, PDF, offline trace viewer, test evidence, independent scorer and restore tools |

For the earlier application see [original instructions](LEGACY_README.md). Study the [experiment procedure](EXPERIMENTS.md) before rerunning inference. See [rights and attribution](ATTRIBUTION.md) before public distribution. The [submission fields](HACKATHON_SUBMISSION.md) and [checklist](SUBMISSION_CHECKLIST.md) distinguish verified work from owner actions.
