param()
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path '.venv\Scripts\python.exe')) {
    $python = Join-Path $env:LOCALAPPDATA 'Python\bin\python.exe'
    if (-not (Test-Path $python)) { $python = 'python' }
    & $python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 or later is required' }
    & .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependencies installation failed' }
}
& .\.venv\Scripts\python.exe main.py
