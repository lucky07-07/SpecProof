# Authenticated deployment

This is a single-operator service. The repository is public. Customer records, audit exports and service keys belong in private storage. Use Linux containers, Docker Compose and a private loopback binding. No public instance or shared password is included.

From the checked-out root on a host with Docker, Node 24 and Python 3.13, prepare the three WDC inputs and launch the service. In PowerShell on Windows the following commands generate a private login key for the current shell. Retain it securely before closing the shell.

```powershell
python -m submission.restore
$env:SPECPROOF_API_KEY = python -c "import secrets; print(secrets.token_urlsafe(36))"
docker compose -f trust/compose.yaml up -d --build
docker compose -f trust/compose.yaml ps
Invoke-RestMethod http://127.0.0.1:8812/readyz
```

If research input restoration requires the runtime, run the [local installer](QUICKSTART.md) first. Stop any desktop service using port 8812. Use the configured key to sign in or send it as a bearer token. Do not expose shell history, logs or compose configuration containing keys. Use a secret manager for a longer-lived deployment. Omit both FI variables unless hosted submission of supplier text is authorized.

For a private HTTPS gateway set `SPECPROOF_ORIGIN` to the exact external origin without a trailing slash, preserve Host and Origin and restrict ingress to authorized operators. Keep database storage persistent and local to one service replica. Protect backups and rotate credentials. Do not expose desktop mode, direct container ports, state directories, endpoint keys or an unrestricted hosted evaluation account. This project is not designed for public multi-tenant use.

## Docker execution check

```powershell
docker build -f trust/Dockerfile -t specproof:local .
Get-Content -Raw trust/tests/container.py | docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges -i specproof:local python -
```

The smoke test checks non-root execution, missing credentials, held output and a conflicting count using an isolated disposable database. Stop a Compose deployment with `docker compose -f trust/compose.yaml down`. Leave its data volume intact.

## Client example

```powershell
$headers = @{Authorization="Bearer $env:SPECPROOF_API_KEY"; 'Idempotency-Key'=[guid]::NewGuid().ToString()}
$body = '{"rows":[{"id":"item-1","input_title":"Oak - Ink Cartridge 2-Pack - Cyan","input_description":"Yields 700 pages.","fields":["Page Yield","Color(s)","Pack Quantity"]}]}'
$base = 'http://127.0.0.1:8812/api/runs'
$job = Invoke-RestMethod -Uri $base -Method Post -Headers $headers -ContentType 'application/json' -Body $body
Invoke-RestMethod -Uri "$base/$($job.id)" -Headers $headers
```

Poll until done or error. Reuse the same key only to retry an identical submission. Append `/catalog`, `/audit` or `/feed` to the job URL for holds, decisions or export. A changed request with the same key is rejected. [Full contract](trust/docs/openapi.json)
