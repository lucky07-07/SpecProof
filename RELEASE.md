# SpecProof v3.0.0 · Catalog QA release

The application release number is independent of the extraction policy. The evaluated policy remains **SpecProof 2**. Start with [the guided walkthrough](DEMO_SCRIPT.md). The 2:52 [recording](submission/SpecProof.mp4) and [slides](submission/SpecProof.pdf) capture the prior working UI and original evidence. The guided view, complete-record gate, calculator and external challenge are additions to that release.

## What was verified

| Test | Result |
|---|---|
| Python | [7 original](submission/evidence/release-legacy.txt), [14 reliability](submission/evidence/release-reliability.txt), [21 dashboard and gate tests](submission/evidence/release-trust.txt) passed |
| Original evidence | [418 original file hashes, 514 products replayed](submission/evidence/release-check.txt). [45 method rows and 42 paired comparisons agreed](submission/evidence/release-audit.txt). [Reconstruction](submission/evidence/release-reconstruct.txt) checked scores and usage |
| Guided Chrome test | [Two real jobs](submission/evidence/guided.json), each interrupted after staging. Three checked, one eligible for export, two held and zero duplicates per job. Cold 234.20 s, warm 24.37 s. Separate [withdrawal and export test](trust/docs/live-browser-test.json) |
| Browser | [Navigation and responsive checks](trust/docs/browser-test.json) passed on rerun. The initial cold preview exceeded its timeout. [Automated axe checks](trust/docs/accessibility.json) reported no violations across 20 views in two themes. Manual accessibility review is still needed |
| Docker | [Network-isolated smoke test](trust/tests/container.py) ran as non-root. Job `b3cb32210f525a8ff2e91ed8` resumed after interruption, withheld conflicting quantity and blocked the empty feed |
| Hosted evidence | Fresh [readback of ten spans](submission/evidence/release-trace.json) matched the earlier trace. The [recorded Turing Flash comparison](submission/evidence/hosted.json) graded the revised glassware output 1 and the earlier output 0. The live guide uses local checks only |
| Transfer | [OA-Mine report](transfer/README.md) with frozen mappings, per-field states and limitations. Adapted rules won 56.17% to 28.86% F1. Selective advice introduced one wrong answer |

## Integrity and scope

Use [Quickstart](QUICKSTART.md) from a fresh checkout. Verify the inventory before running screenshot tests. Run the portable replay before starting the **legacy** server. That server creates a new `runs/live.sqlite` which the historical verifier rightly flags as changed. Use a separate disposable copy for the legacy server, run `node tests/live.mjs --kill` before `node tests/report.mjs` to populate history and use the local model described in [the legacy instructions](LEGACY_README.md). The main dashboard stores jobs separately under `trust/state`.

The public snapshot excludes local operator databases, credentials, raw WDC and OA-Mine downloads, installed dependencies and Ollama weights. [Attribution](ATTRIBUTION.md) describes fitted models and research excerpts. The old research packagers predate this handoff. Use this tag and its SHA-256 inventory for distribution. The [earlier audit](AUDIT.md) remains available for context. No merchant deployment, sales outcome, general guarantee against hallucinations or completed contest entry is asserted.
