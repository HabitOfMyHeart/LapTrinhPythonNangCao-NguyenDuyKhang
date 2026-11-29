$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PYTHONUTF8 = '1'
if (!(Test-Path '.venv/Scripts/python.exe')) {
    if (Get-Command python -ErrorAction SilentlyContinue) {
        python -m venv .venv
    } elseif (Get-Command py -ErrorAction SilentlyContinue) {
        py -3 -m venv .venv
    } else {
        throw 'Khong tim thay Python 3 (python / py). Hay cai Python 3.11+ truoc.'
    }
}
$python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
if (Test-Path 'vendor/wheels') {
    & $python -m pip install --no-index --find-links vendor/wheels -r requirements.txt
} else {
    & $python -m pip install -r requirements.txt
}
if ($LASTEXITCODE -ne 0) { throw 'Dependency install failed' }
if (!(Test-Path '.env')) { & $python scripts/local_mysql.py setup }
elseif (Test-Path '.local/mysql.json') { & $python scripts/local_mysql.py start }
if ($LASTEXITCODE -ne 0) { throw 'MySQL setup failed' }
& $python -m flask --app wsgi db upgrade
if ($LASTEXITCODE -ne 0) { throw 'Migration failed' }
& $python -m flask --app wsgi seed-demo
if ($LASTEXITCODE -ne 0) { throw 'Seed failed' }
& $python -m flask --app wsgi ai index-resources
if ($LASTEXITCODE -ne 0) { throw 'AI index failed' }
Write-Host 'Ready. Run scripts/run.ps1. Accounts: .local/demo_accounts.json'
