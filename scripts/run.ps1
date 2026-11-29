$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PYTHONUTF8 = '1'
$python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Chay scripts/setup.ps1 truoc.' }
if (Test-Path '.local/mysql.json') {
    & $python scripts/local_mysql.py start
    if ($LASTEXITCODE -ne 0) { throw 'Project MySQL failed to start' }
}
& $python -m waitress --listen=127.0.0.1:5000 wsgi:app
