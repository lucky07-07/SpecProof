[CmdletBinding()]
param(
    [int]$Port = 8812,
    [string]$Keys,
    [string]$State,
    [switch]$Server
)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $Python)) {
        python -m venv .venv
        if ($LASTEXITCODE) { throw 'Create a Python 3.13 virtual environment first.' }
    }
    & $Python -c "import importlib.util as u; import sys; sys.exit(int(any(u.find_spec(k) is None for k in ('aiohttp','fi','sklearn_crfsuite','fi_instrumentation','pydantic'))))"
    if ($LASTEXITCODE) {
        & $Python -m pip install --no-deps -r requirements-lock.txt
        if ($LASTEXITCODE) { throw 'Failed to install locked dependencies.' }
    }
    if (-not (Test-Path -LiteralPath 'node_modules\@future-agi\omega-core\package.json')) {
        npm.cmd ci --ignore-scripts --no-audit --no-fund
        if ($LASTEXITCODE) { throw 'Failed to install the locked Omega runtime.' }
    }
    if ((Test-Path 'submission/replay.seed') -and (-not (Test-Path 'data/offers.jsonl') -or -not (Test-Path 'v2/work/consensus.sqlite') -or -not (Test-Path 'v2/reports/explorer.html'))) {
        & $Python -m submission.restore
        if ($LASTEXITCODE) { throw 'WDC restoration failed. See QUICKSTART.md for the offline option.' }
    }
    & $Python -m trust.build
    if ($LASTEXITCODE) { throw 'Frontend or contract validation failed.' }
    $Launch = @('-u', '-m', 'trust.server', '--port', "$Port")
    if (-not $Server) { $Launch += '--desktop' }
    if ($Keys) { $Launch += @('--keys', $Keys) }
    if ($State) { $Launch += @('--home', $State) }
    Write-Output "SpecProof will listen at http://127.0.0.1:$Port/ on this workstation."
    & $Python @Launch
    if ($LASTEXITCODE) { throw 'SpecProof stopped unexpectedly.' }
} finally {
    Pop-Location
}
