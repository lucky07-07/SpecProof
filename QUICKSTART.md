# Run SpecProof

Use the root of the extracted **submission release** or a byte-preserving checkout of it. The original research workspace contains private state and has different ignore rules. Use a trusted source for the fitted models. Loading Python joblib files can execute code.

## Fast path for Windows

Install Python 3.13 x64 and Node 24 with npm. Start in PowerShell.

```powershell
python --version
node --version
.\Start-SpecProof.ps1
```

The launcher creates a virtual environment if needed, installs dependencies, restores the historical records when missing, builds six local assets and starts a desktop service. [Open SpecProof](http://127.0.0.1:8812/). Use an unused port and separate state directory for another instance, for example `.\Start-SpecProof.ps1 -Port 8815 -State trust/state/judges`. Do not share desktop mode over a network.

The release omits the WDC corpus. Initial setup needs access to the npm and Python registries and raw.githubusercontent.com. Restore fetches test, train and train_large directly from the WDC repository, checks SHA-256 against the original manifest, reconstructs the label-free offers, fills the missing source column in a copy of the replay seed and rebuilds the offline explorer. It never overwrites an existing experiment database. To use previously downloaded originals, run `python -m submission.restore --from-dir PATH_TO_JSONL_FILES` after dependency setup. Subsequent local checks run offline.

## Explicit setup

Use a clean Python 3.13 environment. For macOS or Linux activate `.venv/bin/activate` instead. The container and Windows are the tested platforms.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --no-deps -r requirements-lock.txt
python -m pip check
npm ci --ignore-scripts --no-audit --no-fund
python -m submission.restore
python -m trust.build
python -m trust.server --desktop --port 8812
```

A clean clone has no operator jobs. Check `/readyz`. Run one disposable product before a timed demo. The first process startup can take over a minute. Leave the service running. The supplied recording is separate from live execution.

Open [Guided demo](http://127.0.0.1:8812/#guide) for the three-minute walkthrough. Run one full rehearsal before the timed slot. See [deployment commands](DEPLOY.md) for a Docker host.

## Optional services

- Local consensus runs the trained extractor and evidence policy through Omega with local Future AGI SDK checks. No model is downloaded on launch.
- For **Qwen + consensus**, install Ollama and run `ollama pull qwen3:4b-instruct-2507-q4_K_M`. Check the tag and [recorded digest](v2/reports/model.json). Hardware and inference versions can change predictions. Hybrid makes a separate draft call for the UI and may request dispute review. Benchmark calls count selective advice separately.
- For **hosted** tracing and grading, set `FI_API_KEY` and `FI_SECRET_KEY` in the server environment or pass `-Keys PATH_TO_PRIVATE_FOLDER` containing `apikey.env` and `secretkey.env` as bare one-line values. Keep them outside the repository. Restart, enable hosted evaluation only for authorized public inputs and inspect Future AGI. This sends data outside the machine and may incur charges. No OpenAI key is needed.
- Review [deployment and authentication](trust/docs/DEPLOYMENT.md), [operator workflow](trust/docs/OPERATOR.md) and [API contract](trust/docs/openapi.json). A reverse proxy and access controls are required for a shared deployment.

## Verify the release

Run in a second terminal after activation. The first command checks every listed release member against its inventory. Use an independently obtained archive checksum where possible. Never use `-O` for verification.

```powershell
python -m submission.verify
python -m submission.acceptance
python -m unittest discover -s tests -v
python -m unittest v2.test_reliability -v
python -m unittest discover -s trust/tests -v
python -m v2.check --portable
python submission/audit.py
python -m submission.reconstruct
npm ci --prefix trust/tests --ignore-scripts
$env:SP_URL='http://127.0.0.1:8812'
node trust/tests/browser.mjs
node trust/tests/accessibility.mjs
node trust/tests/guide.mjs
node trust/tests/live.mjs
node v2/test_explorer.mjs
```

The Chrome tests refresh screenshot and QA logs. Verify hashes before those tests and run them on disposable state. The live test withdraws its own sample. For direct intervention, use `python -m submission.challenge --home trust/state --port 8812 --out manual-log.json` against a desktop instance with a generated local key. It creates twelve synthetic listings and interrupts the actual worker through the API. Set the home and port to match the instance. Do not publish local state.

See [full experimental procedure](EXPERIMENTS.md) for fresh inference in another directory. For an optional external recheck use `python -m submission.recheck --keys PATH_TO_PRIVATE_FOLDER --out recheck.json`. It sends the original and revised public glassware outputs to Turing Flash. It can return a different score. To read the saved workflow from Future AGI use `python -m submission.receipt --keys PATH_TO_PRIVATE_FOLDER --out trace.json` with project access.

## Troubleshooting

If an upstream download changes, restore the original pinned bytes. Never update the hash to make a failed check pass. A missing hosted receipt is unconfirmed. Failed hosted grading is separate from local readback. Use the saved [trace view](submission/PROOF.html) when a network is unavailable. A locked workspace belongs to another supervisor. Choose another directory or stop that supervisor first.
