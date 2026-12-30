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
        $Installed = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
        if (Test-Path -LiteralPath $Installed) { & $Installed -m venv .venv }
        elseif (Get-Command py.exe -ErrorAction SilentlyContinue) { py.exe -3.13 -m venv .venv }
        else { python -m venv .venv }
        if ($LASTEXITCODE) { throw 'Create a Python 3.13 virtual environment first.' }
    }
    & $Python -c "import importlib.util as u; import sys,importlib.metadata as m; sys.exit(int(u.find_spec('litellm') is not None or u.find_spec('fi') is None or m.version('ai-evaluation')!='1.1.0+restricted' or any(u.find_spec(k) is None for k in ('aiohttp','fi','sklearn_crfsuite','fi_instrumentation','pydantic'))))"
    if ($LASTEXITCODE) {
        & $Python -m submission.install
        if ($LASTEXITCODE) { throw 'Failed to install locked dependencies.' }
    }
    if (-not (Test-Path -LiteralPath 'node_modules\@future-agi\omega-core\package.json')) {
        npm.cmd ci --ignore-scripts --no-audit --no-fund
        if ($LASTEXITCODE) { throw 'Failed to install the locked Omega runtime.' }
    }
    if (-not (Test-Path 'data/offers.jsonl')) {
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
