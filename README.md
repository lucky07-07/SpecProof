# SpecProof

**Catch the wrong claim before it reaches the catalog.**

What flavor is a rocks glass? An extractor copied “Fashioned Anchor Fashioned” straight from the supplier title. The quotation was real. The relationship was wrong.

SpecProof is an autonomous catalog quality assurance agent for e-commerce teams. Give it supplier text, the fields you need and an optional draft. It checks what the words refer to, investigates gaps and reopens the staged record after writing. You get a source-linked export and a queue of exceptions. A person controls any downstream publication.

[Watch the captioned demo](https://github.com/lucky07-07/SpecProof/releases/latest/download/SpecProof.mp4) · [Presentation](submission/SpecProof.pdf) · [Editable slides](submission/SpecProof.pptx) · [Run the challenge](DEMO_SCRIPT.md) · [Inspect the evidence](EVIDENCE_INDEX.md)

## Run locally

From the extracted repository root on Windows with Python 3.13, Node 24 and npm, run one command.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-SpecProof.ps1
```

Open [Guided demo](http://127.0.0.1:8812/#guide) and choose **Live catalog**. Change the supplier description. Keep the stop option on. Inspect the restart and download the ready catalog. No API keys are needed. Initial setup downloads the locked dependencies and hash-checked research inputs. Use only trusted release files, including the fitted models.

[Setup and tests](QUICKSTART.md) · [Authenticated Docker deployment](DEPLOY.md) · [Architecture](ARCHITECTURE.md) · [API](trust/docs/openapi.json)

## What the agent can verify

On the original 112 Best Buy listings the checked pipeline reproduced **97.39% field F1**. Guarded rules scored **97.55%**. On a separate 48-listing controlled stress set, the number of claims for absent fields fell from 38 with raw Qwen to 1 after verification, a **97.37% relative reduction**. Guarded rules also made 1 such error.

The [matched replay](BENCHMARK_RESULTS.md) keeps suggestions separate from checked fields. On 450 already-scored titles we adopted the strongest simple title rule for review, matching its 43.62% F1 in replay. On 354 WDC products the earlier extractor had higher F1, 87.91% versus 85.31% checked, but made 56 absent fills versus 33. No universal accuracy win is claimed.

[Compare the three trace receipts](EVIDENCE_INDEX.md) · [Review paired intervals](BENCHMARK_RESULTS.md#how-certain-are-the-differences) · [See the dashboard](trust/screens/lab.png)

## Why use an agent?

A simple title rule was the best extractor on our held-out study. Use that evidence when choosing an extractor. SpecProof addresses the next job. It separates suggestions from releasable claims, preserves a supplier revision across a worker failure and shows exactly why a product was held. These controls could also wrap another extractor.

- On the [filmed run](submission/evidence/film.json), one of three constructed records qualified for export. A conflicting count and an incomplete listing were held. Omega resumed after the write with zero duplicate rows.
- In a [separate hosted control](submission/evidence/hosted-final.json), Future AGI graded the draft 0/1 and the corrected output 1/1. Three recorded runs of that cartridge have separate, confirmed trace IDs. In Guided demo, choose **Future AGI → Compare hosted receipts** to inspect each one.
- In the original frozen study on 450 held-out US titles, title and color rules scored **43.62% F1**, SpecProof proposals **43.06%** and source-checked fields **20.82%**. Source checks increased precision to 54.62% at 22.83% coverage. No extraction win was established. [Full results and uncertainty](BENCHMARK_RESULTS.md)

The review-time calculator uses your assumptions. There are no measured customer savings, independent human review times or storefront writes.

## What to inspect in three minutes

| In the workspace | What to look for |
| --- | --- |
| Guided demo → The claim | A quotation about a rocks glass can be accurate while its association with flavor is false. |
| Future AGI | Compare the failed and corrected cartridge grades. Open the linked receipts for the repeated checks. |
| Live catalog | Change the yield and interrupt the write. Compare worker IDs, the number of staged rows and the downloaded record. |
| Research lab | Compare guarded rules with the learned suggestions and see how many fields the source check withheld. |

The [recorded walkthrough](DEMO_SCRIPT.md) shortens waits. Cold starts and live retries can take longer than three minutes.

## Submission

[Project description](HACKATHON_SUBMISSION.md) · [Speaker notes](submission/SPEAKER_NOTES.md) · [Judge questions](JUDGE_QA.md) · [Limitations](KNOWN_LIMITATIONS.md) · [Sources and rights](ATTRIBUTION.md) · [MIT](LICENSE)

The application version comes from [package.json](package.json). Historical runs are retained as evidence. Live jobs always use the same policy.
