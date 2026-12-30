# Evidence index

**Start with the [filmed local job](submission/evidence/film.json).** It recovered a yield of 1,885 pages. The hosted control used a different cartridge with a yield of 1,240 pages. The three links below identify repeated measurements of that one constructed control. Each records a 0/1 draft grade, a 1/1 corrected grade, one commit and zero duplicates.

| Where it appears | Confirmed trace | Saved response |
| --- | --- | --- |
| First control | `a862df41ec1b4fafb92883e4279d6961` | [Initial correction](submission/evidence/correction.json) |
| Presentation, slide 6 | `12047715f711406f884647cefdbb225c` | [Quoted evaluator response](submission/evidence/hosted-recheck.json) |
| Dashboard and submission | `238728b7f3034b2881a0f4797099e183` | [Latest recorded control](submission/evidence/hosted-final.json) |

Open **Guided demo → Future AGI → Compare hosted receipts** to inspect all three. These repeat checks measured the same example. They cannot establish a production reliability rate.

[Matched evaluation](benchmark/matched.json) · [Field outcomes](benchmark/matched-fields.jsonl) · [Code and model hashes](benchmark/matched-lock.json) · [Fresh hosted check and Omega restart](submission/evidence/hosted-final.json) · [Pitch](submission/SpecProof.pdf)

## What actually ran

| Question | Artifact | What to check |
| --- | --- | --- |
| Did a genuine hosted check change? | [Cartridge control](submission/evidence/correction.json) | The incorrect color and printer code fail. The pack count stays. The revised 1,240-page record passes. |
| Did the restricted SDK installation work? | [Independent execution of the same control](submission/evidence/hosted-recheck.json) | Trace 12047715f711406f884647cefdbb225c was confirmed by provider lookup. Two hosted scores, one commit, zero duplicate writes. This repeats the same constructed input. |
| Was the glassware correction measured? | [Hosted recheck](submission/evidence/hosted.json) · [Captured trace](submission/evidence/trace.json) | Recorded glassware grades and a separate Omega trace. Do not combine their IDs. |
| What does the video show? | [Job audit and ready record](submission/evidence/film.json) · [Movie](submission/SpecProof.mp4) · [SRT](submission/SpecProof.srt) | The local job used a constructed listing. Three checked, one ready, two held. The video shortens waits. |
| Can the operator withdraw a revision? | [Browser receipt](trust/docs/live-browser-test.json) | A real local run, restart, zero duplicates, withdrawal and held output. |
| Which checks ran? | [Release checks](submission/evidence/release-checks.json) · [Browser](trust/docs/browser-test.json) · [Accessibility](trust/docs/accessibility.json) | See [test commands](QUICKSTART.md). The scan covers selected views. Some checks still need human review. |

Provider authentication is required to view private traces. The recorded receipts expose no login credentials. Only the hosted controls used the Turing judge. A successful local equality check is a different measurement.

## Research

[One report](BENCHMARK_RESULTS.md) describes [the selection sample](benchmark/selection.json), [frozen configuration, confidence intervals and curve](benchmark/results.json), [paired decisions](benchmark/outcomes.jsonl) and [reproduction code](benchmark/study.py). Public decision codes omit catalog text. Obtain raw references from their original source under its terms.

[Historical scores](engine/reports/natural.scores.json), [stress tests](engine/reports/challenge.scores.json), [transfer scores](transfer/scores.json), [broader archived comparisons](benchmark/historical-metrics.csv) and [the original audit fixture](submission/evidence/demo-run.json) are separate evidence. Their scoring policies and fields differ. They do not measure this release on a new test.

[Source attribution](ATTRIBUTION.md) · [Installation](QUICKSTART.md) · [Limitations](KNOWN_LIMITATIONS.md) · [Release inventory](SHA256.json)
