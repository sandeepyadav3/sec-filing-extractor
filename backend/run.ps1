# Run the API using the project virtualenv (required — global Python lacks dependencies).
$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$Port = if ($env:PORT) { [int]$env:PORT } else { 8000 }
$BindHost = if ($env:API_HOST) { $env:API_HOST } else { "127.0.0.1" }

if (-not (Test-Path $Python)) {
    Write-Host "Virtualenv not found. Run:" -ForegroundColor Yellow
    Write-Host "  cd backend"
    Write-Host "  python -m venv .venv"
    Write-Host "  .\.venv\Scripts\Activate.ps1"
    Write-Host "  pip install -r requirements.txt"
    exit 1
}

$inUse = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($inUse) {
    $pid = $inUse[0].OwningProcess
    Write-Host "Port $Port is already in use (PID $pid)." -ForegroundColor Yellow
    Write-Host "Stop that process first, or use a different port:"
    Write-Host "  `$env:PORT=8001; .\run.ps1"
    exit 1
}

Set-Location $Root
Write-Host "Starting API at http://${BindHost}:${Port}" -ForegroundColor Green
& $Python -m uvicorn app.main:app --reload --host $BindHost --port $Port
