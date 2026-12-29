# Installation, API and deployment

Use [Quickstart](../../QUICKSTART.md) first for the submission release. Restore the public source inputs before building a container. Recorded `/outputs` selects reference matches for review. Live `/outputs` uses source checks. The `selection` field distinguishes them. Use `/audit` to see errors.

## Local launch

From a trusted SpecProof snapshot use Windows x64, Python 3.13, npm and Node 24. Keep the project directory intact, including the frozen models and reports. Joblib files can execute Python when loaded. The SHA-256 inventory in the release is for integrity checks. Obtain it through a trusted channel.

```powershell
.\Start-SpecProof.ps1
```

The default URL is http://127.0.0.1:8812/. If this port is in use, pass `-Port 8820`. The first launch uses the existing virtual environment or creates one, installs missing dependencies, builds six static assets and the OpenAPI contract, and starts the local service. Do not run two supervisors on the same state directory. A process lock enforces that restriction.

The explicit equivalent for a clean checkout is below. Use the exact lockfiles supplied with this snapshot.

```powershell
python -m venv .venv
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m pip install --no-deps -r requirements-lock.txt
& $py -m pip check
npm ci --ignore-scripts
& $py -m submission.restore
& $py -m trust.build
& $py -m trust.server --desktop
```

Desktop mode grants an eight-hour HttpOnly session on direct loopback browser navigation. Local processes and other users of that workstation must be trusted. Do not expose it through a tunnel or proxy. The local API key is generated in `trust/state/api.key` when SPECPROOF_API_KEY is unset. It remains on disk and is never returned by the API. Use a private user account and restrict the state directory to that account. The earlier research server on 8796 is independent.

### Optional features

- For Hybrid, install Ollama on the host and run `ollama pull qwen3:4b-instruct-2507-q4_K_M`. The worker creates a private loopback server for its run. Local uses the category CRF, learned span ranker, typed evidence and deterministic gates without language-model calls.
- To enable the hosted checkbox, privately provide FI_API_KEY and FI_SECRET_KEY in the service environment, or pass `-Keys ..` to the launcher for apikey.env and secretkey.env one directory above the project. Do not put them in the archive. Missing or partial configuration cannot produce a hosted success receipt.
- The [environment template](../.env.example) lists process settings. The application reads its process environment and does not automatically source dotenv files. Use a secret manager in server mode.
- The UI requests a new receipt for an already confirmed hosted trace via the authenticated backend. The service checks the actual Future AGI trace endpoint for that ID. A trace from another workspace might be inaccessible. Remote failures do not change stored receipts. Trace identifiers in research reports refer to the original project.

## API contract

[OpenAPI 3.1](openapi.json) is also served at /api/openapi.json after authentication. The UI's Developer API page contains a copyable Python example. The following PowerShell example uses a local desktop key without printing it. Keep the idempotency key unchanged for retries of this request.

```powershell
$Base = 'http://127.0.0.1:8812/api'
$Secret = (Get-Content -Raw -LiteralPath trust/state/api.key).Trim()
$Headers = @{ Authorization = "Bearer $Secret"; 'Idempotency-Key' = [guid]::NewGuid().ToString() }
$Payload = @{
    name = 'Catalog check'
    model = 'local'
    rows = @(@{
        id = 'part-01'
        category = 'Office Products'
        input_title = 'Northfield - Ink Cartridge 2-Pack - Cyan'
        input_description = 'Rated for 450 pages. Current retail quantity: 4 units.'
        fields = @('Brand', 'Color(s)', 'Pack Quantity', 'Page Yield')
        claims = @{ 'Color(s)' = 'Black' }
    })
} | ConvertTo-Json -Depth 8
$Job = Invoke-RestMethod "$Base/runs" -Headers $Headers -Method Post -ContentType 'application/json' -Body $Payload
$Run = "$Base/runs/$($Job.id)"
do {
    Start-Sleep -Seconds 2
    $Status = Invoke-RestMethod $Run -Headers $Headers
} while ($Status.state -in @('queued','running'))
if ($Status.state -ne 'done') { throw $Status.failure }
Invoke-RestMethod "$Run/outputs" -Headers $Headers
Invoke-RestMethod "$Run/audit" -Headers $Headers -OutFile "$($Job.id)-audit.json"
```

Submit the original title and description as evidence. Proposed claims are optional. Read categories and fields from GET /api/config. IDs allow letters, digits, period, underscore and dash. Titles are limited to 400 characters, descriptions to 1,600, names to 64 and claim values to 250. Unknown keys, duplicate IDs, unsupported fields, oversized bodies and compressed request bodies are rejected. A changed request using a previously bound idempotency key returns 409. Rate limits apply per peer address, including 40 writes, 12 previews, 12 remote receipt reads and eight login attempts per minute. Requests over the limit return 429.

The state machine uses queued, running, done and error. Job creation is asynchronous. GET /api/runs/{run}/products/{sku} includes candidates, original comparison, offsets, confidence, history and evaluation records. The initial stand-alone preview is ephemeral. Run-created drafts and all decisions are persisted. A completed run may contain abstentions or held products. Clients must consume the outputs endpoint for active data, since audit records retain withdrawn history. The API's active output is a snapshot. Recheck before any external side effect.

## Single-workspace deployment

Set a randomly generated URL-safe SPECPROOF_API_KEY of 32–192 characters, the exact external origin without a trailing slash, and a persistent TRUST_HOME. Start `python -m trust.server --host 0.0.0.0` inside a private network or use the container. Do not pass --desktop. All API routes except health and login require a bearer credential or an authenticated same-origin session. A session-based write must include X-SpecProof with value 1. Secure cookies are enabled for HTTPS origins. Direct browser login uses the configured workspace key. Rotate the key by replacing the secret and restarting the service, invalidating prior browser sessions.

```powershell
# Set SPECPROOF_API_KEY through the deployment environment first.
docker compose -f trust/compose.yaml up --build -d
docker compose -f trust/compose.yaml ps
```

Compose binds to loopback and keeps the database in a named volume. The image runs as a non-root user. The default image supports local consensus, recorded studies and optional FI export with network access and credentials. It does not bundle Ollama or language-model weights. Use the native launcher for Hybrid. Health checks are GET /healthz for process liveness and GET /readyz for required artifacts, database, scheduler and installed runtime. Readiness does not imply an already warmed model or hosted-service connectivity.

The production assets are served locally without a CDN. The server uses one persistent local evaluation subprocess and a separate on-demand hosted subprocess, one serial execution lane and a 20-job pending limit. The default worker timeout is 900 seconds, configurable with --timeout. Service startup requeues interrupted jobs until the automatic recovery limit. A model call or hosted grade can repeat if its process dies before persisting the result. The transaction boundary protects catalog staging, not third-party billing. The database uses SQLite WAL and positive readback. Back it up using a transactionally consistent SQLite backup. Input evidence and local trace files are unencrypted at rest.

### Before external exposure

No public deployment is included. A real deployment needs an authorized target and account, hostname, TLS termination, private ingress, persistent encrypted storage, backup/retention policy, access controls and secret management. Preserve the external Host header and configured origin at the reverse proxy. Restrict reverse proxy timeouts and request sizes. Use a dedicated workspace per trusted team. This release has a shared workspace credential and no tenant isolation, SSO, role separation, high availability or independent security certification. Require stronger identity and role controls before sharing with untrusted users. Confirm catalog data rights and supplier consent before remote grading.

The domain boundary is in [contract.py](../contract.py) and [worker.py](../worker.py). New domains require a field registry, a trained extractor or adapter, evidence association rules, separate calibration and a frozen reference evaluation. The current reported results apply to the product studies only.
