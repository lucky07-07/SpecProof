# Run SpecProof

Use a clean release checkout on Windows with Python 3.13 (64-bit), Node 24, npm and network access during setup. Never load models from an untrusted archive. Check `python -m submission.verify` from the extracted root before modifying any file.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-SpecProof.ps1
```

The script creates a private project virtual environment, installs the pinned QA runtime, runs npm ci without install scripts, restores the historical inputs, validates the frontend and starts the service at [127.0.0.1:8812](http://127.0.0.1:8812/#guide). Use 127.0.0.1, not localhost. Allow time for cold imports. Stop with Ctrl+C. Reopening the same state directory preserves the catalog.

## Use a trusted local workstation

- Leave keys unset for local SDK checks. In **Guided demo → Future AGI**, expand **Compare hosted receipts** to inspect the three runs on the same cartridge. They are separate from the glassware recheck. A recorded receipt cannot grade new data.
- For live hosted evaluations set `FI_API_KEY` and `FI_SECRET_KEY` in the parent environment or add `-Keys C:\private\specproof` with two text files named `apikey.env` and `secretkey.env`, each containing only its own value. Keep these outside the repository. In Playground enable hosted evaluation only for data approved for external processing. The first listing is sampled. Third-party charges may apply.
- Desktop mode grants this machine's browser access without a password. Use a private machine, never forward the port and never expose it through a tunnel. For service mode see [deployment](DEPLOY.md).
- If upstream research downloads fail, acquire the three exact WDC files through the [official source](ATTRIBUTION.md) and run `.\.venv\Scripts\python.exe -m submission.restore --from-dir C:\private\wdc` before restarting. The script rejects changed files.
- The runtime uses one evaluation SDK with the unused LiteLLM adapter excluded. [The installer](submission/install.py) checks the upstream wheel hash, marks that adapter as optional and defers its two imports. It builds a temporary local wheel with a new file manifest. No score, evaluator, network transport or tracer is replaced. This local packaging adjustment is maintained here. Installing requirements-lock.txt alone is insufficient.

## Reproduce the checks

With the desktop service running, open a second PowerShell and run from the same root. Browser checks need Chrome. They create new local runs, perform a synthetic withdrawal and write test receipts and screenshots.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest tests.test_specproof engine.test_reliability trust.tests.test_api trust.tests.test_catalog trust.tests.test_consolidation trust.tests.test_matched
npm ci --prefix trust/tests --ignore-scripts
New-Item -ItemType Directory -Force trust/screens | Out-Null
$env:SP_URL='http://127.0.0.1:8812'
foreach ($test in 'browser','accessibility','live','guide') {
    node "trust/tests/$test.mjs"
    if ($LASTEXITCODE) { throw "$test failed" }
}
```

For an explicit hosted test with keys configured, run `.\.venv\Scripts\python.exe -m submission.verify_hosted --port 8812 --home trust/state --fresh`. It uses a constructed listing, spends real evaluation calls, writes its receipt privately and fails if either expected grade or trace confirmation is missing. The hosted judge can disagree on another run.

[Reproduce the study](BENCHMARK_RESULTS.md) · [Docker](DEPLOY.md) · [Narration and video](DEMO_SCRIPT.md)
