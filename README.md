# SpecProof

**Catch the wrong claim before it reaches the catalog.**

What flavor is a rocks glass? An extractor copied “Fashioned Anchor Fashioned” straight from the supplier title. The quotation was real. The relationship was wrong.

SpecProof is an autonomous catalog quality assurance agent for e-commerce teams. Give it supplier text, the fields you need and an optional draft. It checks what the words refer to, investigates gaps and reopens the staged record after writing. You get a source-linked export and a queue of exceptions. A person controls any downstream publication.

[Watch the captioned demo](https://github.com/lucky07-07/SpecProof/releases/latest/download/SpecProof.mp4) · [Presentation](submission/SpecProof.pdf) · [Run the challenge](DEMO_SCRIPT.md) · [Inspect the evidence](EVIDENCE_INDEX.md)

## Run locally

From the extracted repository root on Windows with Python 3.13, Node 24 and npm, run one command.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-SpecProof.ps1
```

Open [Guided demo](http://127.0.0.1:8812/#guide) and choose **Live catalog**. Change the supplier description. Keep the stop option on. Inspect the restart and download the ready catalog. No API keys are needed. Initial setup downloads the locked dependencies and hash-checked research inputs. Use only trusted release files, including the fitted models.

[Setup and tests](QUICKSTART.md) · [Authenticated Docker deployment](DEPLOY.md) · [Architecture](ARCHITECTURE.md) · [API](trust/docs/openapi.json)

## Why use an agent?

A simple title rule was the best extractor on our held-out study. Use that evidence when choosing an extractor. SpecProof addresses the next job. It separates suggestions from releasable claims, preserves a supplier revision across a worker failure and shows exactly why a product was held. These controls could also wrap another extractor.

- On the [filmed run](submission/evidence/film.json), one of three constructed records qualified for export. A conflicting count and an incomplete listing were held. Omega resumed after the write with zero duplicate rows.
- In a [separate hosted control](submission/evidence/correction.json), Future AGI graded the draft 0/1 and the corrected output 1/1. The returned trace ID was confirmed. Local checks and recorded evidence have separate labels.
- On 450 held-out US titles, title and color rules scored **43.62% F1**, SpecProof proposals **43.06%** and source-checked fields **20.82%**. Source checks increased precision to 54.62% at 22.83% coverage. No extraction win was established. [Full results and uncertainty](BENCHMARK_RESULTS.md)

The review-time calculator uses your assumptions. There are no measured customer savings, independent human review times or storefront writes.

## Submission

[Project description](HACKATHON_SUBMISSION.md) · [Speaker notes](submission/SPEAKER_NOTES.md) · [Judge questions](JUDGE_QA.md) · [Limitations](KNOWN_LIMITATIONS.md) · [Sources and rights](ATTRIBUTION.md) · [MIT](LICENSE)

The application version comes from [package.json](package.json). Historical runs are retained as evidence. Live jobs always use the same policy.
