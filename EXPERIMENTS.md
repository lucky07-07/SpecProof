# Reproduction guide

For the hackathon release, [restore the public inputs](QUICKSTART.md) before these research commands. Run `python -m submission.reconstruct` to compare cached baseline and ablation outputs, then `python submission/audit.py` for independent statistical checks.

Begin with [research conclusions](RESEARCH.md), [results](BENCHMARK_RESULTS.md), [error analysis](ERROR_ANALYSIS.md) and [the architecture](ARCHITECTURE.md). Open `v2/reports/explorer.html` directly for the offline field browser. It reads only the sealed benchmark export embedded at build time. The existing v1 web server still runs v1.

## Environment

Use the project root. The recorded environment used Python 3.13 on Windows x64, Node 24, Omega Core 1.15.3, Ollama 0.40.10 and Qwen3 4B Instruct. Exact model digest and version are in [model.json](v2/reports/model.json). Use a trusted local snapshot. Python joblib models can execute code when loaded. The research snapshot includes the original fitted models, scoring inputs, reference labels and public benchmark evidence. Never load a model bundle from an untrusted source. Preserve Windows file bytes when checking hashes.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-deps -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
npm ci --ignore-scripts
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
```

For a checkout without model or data files, first follow [the original training instructions](LEGACY_README.md). The exact locked replay needs the original artifact bytes and raw v1 outputs. Retraining or regenerating those results constitutes another experiment. The archive excludes v1 run directories, credentials, Python environments, Node dependencies, the model weights served by Ollama and any operator input.

## Fast checks without hosted requests

```powershell
& $py -m unittest discover -s tests -v
& $py -m unittest v2.test_reliability -v
& $py -m v2.check --portable
node v2/test_explorer.mjs
```

The browser test uses installed Chrome. The full original workspace can also run `validate_results.py` and `-m v2.check` without the portable option. The latter rechecks all 418 legacy hashes, including 372 prior runtime files. Portable verification skips only omitted runtime files and writes a separate receipt. It verifies policy and reference locks, local decision spans, hash chains, source offsets, exact replay, per-product staging, score totals, the interruption and local FI check counts. Do not use Python optimization flags that disable assertions. The [original verification receipt](v2/reports/verification.json) records the full run.

## Live demo

Use public or de-identified input. A local run requires no model key. The offline switch bypasses Ollama while keeping the learned extractors, Omega worker, FI local evaluations and journal. The normal mode requires the model installed through Ollama. Hosted mode sends trace metadata and the first live listing and its emitted claims for sampled evaluation. Use it only with suitable input.

```powershell
& $py -m v2.runtime --input v2/example.json --offline --kill
ollama pull qwen3:4b-instruct-2507-q4_K_M
& $py -m v2.runtime --input v2/example.json --kill
& $py -m v2.runtime --input v2/example.json --kill --hosted --keys ..
```

The last command expects the two raw credentials in separate files `apikey.env` and `secretkey.env` in the parent folder. Alternatively set FI_API_KEY and FI_SECRET_KEY privately and omit `--keys ..`. Never commit them. Each invocation is a new job. To avoid mixing run types in one database, make a separate trial directory first if planning to repackage the snapshot.

1. **First minute.** Open the recorded field browser, select the historical set, choose all scored fields, and search 10576019. Advance to Flavor. Show the erroneous quote, the category veto and the hosted recheck. Show the [old hosted failure](v2/reports/original-recheck.json).
2. **Second minute.** Let the judge edit the input JSON. Give a pack count in the title and an incompatible count in the description. Run one command above. The kill option terminates the actual Node worker after staging. The replacement reopens Omega state and repeats staging. Startup time depends on CPU, SDK and local model readiness.
3. **Third minute.** Inspect the output path printed by the command. The sibling `*.run.json` records both process IDs, steps, trace status and staged count. Check the conflicts, proposal, final decision and verification. A clear listing can legitimately yield zero model calls. Show the rules control and lost-field totals before discussing the hybrid.

```powershell
$run = Get-ChildItem v2/work/*.run.json | Sort-Object LastWriteTime -Descending | Select-Object -First 1
(Get-Content -Raw $run.FullName | ConvertFrom-Json).events
$rows = Get-Content ($run.FullName -replace '\.run\.json$', '.jsonl') | ForEach-Object { $_ | ConvertFrom-Json }
$rows.decision.records | Where-Object { $_.status -ne 'abstained' } | Select-Object field,value,status,reason
```

The included [offline smoke record](v2/reports/offline-smoke.json) is an illustrative input, excluded from all benchmark scores. The worker recovered, the contradictory quantity was held and one product was staged. A restricted Windows sandbox produced native shutdown error 0xc0000008 after FI local evaluation, reproducible even without Omega. The same standalone offline command exited zero in a normal Windows process. Treat a nonzero process exit as an error and inspect the receipt before retrying.

## Data and freeze

- Training reuses the original 1,066 WDC records and fitted artifacts. The [original 354-product test](RESULTS.md) is now strictly retrospective. It contributes no new blind evidence.
- [Best Buy open data](https://github.com/BestBuyAPIs/open-data-set) supplies 51,646 source records under CC0. [dataset.py](v2/dataset.py) verifies the compressed source by SHA-256. Within each of four leaf categories, it excludes the first four inspected eligible rows, shuffles using seed 70129 and screens for missing identifiers and normalized collisions. It compares normalized name, manufacturer model and UPC against each other, previously selected products, WDC titles and relevant WDC reference identifiers. This is a duplicate screen, without grouping related models.
- Printer ink, toner, alkaline batteries and 3D printer filament each contribute six development, ten calibration, 28 natural and 12 challenge products. All 224 selected products are separate. The 48 stress listings are different SKUs from the 112 primary listings. Twelve each remove the description, add an optional accessory, supply incompatible counts, or append an instruction-like seller message. These fixed perturbation families do not establish general prompt-injection resilience.
- Each extractor receives the same 18-field Office Products schema. The five reference fields are brand, advertised color, manufacturer stock number, pack quantity and page yield. [Reference construction](v2/reference.py) uses visible manufacturer and model spans plus source annotations for colors, counts and yields. A suffix marker in the annotation files selects the advertised title variant. Incompatible counts have an absent target. The agent never receives the metadata or targets. Reference validation and scoring run separately. Exactness uses the original case and whitespace normalization.
- The [protocol](v2/PROTOCOL.md) and [baseline lock](v2/reports/baseline-lock.json) fixed input and Qwen generation before baseline collection. Baseline responses were collected before the final policy freeze and kept out of policy development. The [policy lock](v2/reports/policy-lock.json) stores code, models, inputs and calibration hashes before the v2 test. The [reference lock](v2/reports/reference-lock.json) fixes annotation and reference bytes. The locks are local integrity records, without third-party preregistration. The supplemental controls and reference sensitivity are explicitly post-test.

## Fresh process replay

Use a new directory. The copy command refuses to reuse an existing path. It includes the original v1 evidence, v2 code, pinned catalog, annotations and locks. It excludes the v2 raw calls, benchmark database, results and records from prior runs. Rebuilding the data, reference files and calibration in a scratch copy reproduced their hashes. Keep the same OS and dependency versions for strict byte checks.

```powershell
& $py -m v2.bundle --trial ../SpecProof-trial
Set-Location ../SpecProof-trial
npm ci --ignore-scripts
& $py -m v2.dataset
& $py -m v2.reference calibration natural challenge
& $py -m v2.audit
& $py -m v2.consensus
& $py -m v2.baselines
& $py -m v2.runtime --kill --hosted --keys ..
& $py -m v2.score --hosted --keys-parent
& $py -m v2.challenger
& $py -m v2.sensitivity
& $py -m v2.check --portable
& $py -m v2.report
& $py -m v2.explorer
```

For a local-only trial remove `--hosted --keys ..` and `--hosted --keys-parent`. Hosted scores will be absent and trace receipts local only. The original historical two-pass responses are reused. Qwen produces new drafts and reviews for the 160 new listings. V2 makes its own selective calls across all three sets. Seeded sampling and deterministic replay are separate from regenerating model responses, wall times or hosted model judgments. Hardware and model service revisions can change those outcomes. Never label a rerun on these products as a new blind experiment.

## Files and provenance

- [Original claims](results/decisions.jsonl), [raw output](results/inference.jsonl), [legacy manifest](v2/v1-manifest.json) and [old audit](v2/reports/legacy-audit.csv) preserve the comparison.
- `v2/reports/{cohort}.predictions.jsonl` contains candidate pools, votes, decisions, FI checks and journal links. The accompanying run JSON has the exported digest and Omega events. `v2/work/consensus.sqlite` holds the durable effect history. `v2/work/spans.jsonl` contains local trace summaries.
- `*.scores.json` stores all method, calibration, coverage, cost, group, ablation and paired statistics. `*.fields.csv` supports per-field comparison. `*.fi.jsonl` and `*.fi.json` hold individual checks and trace receipts. The [benchmark tables](BENCHMARK_RESULTS.md) include the seven confirmed trace IDs across three workflow runs, three evaluation traces and the original-output recheck.
- Source license and redistribution terms remain those of the public providers. The local snapshot is for reproducibility. Review the terms of the original WDC data and models before a public distribution. The run database can contain user-supplied text after live use. Keep it private and make fresh trials for new investigations.
