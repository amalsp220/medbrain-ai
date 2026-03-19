param(
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example. Add your OPENAI_API_KEY to .env before chatting." -ForegroundColor Yellow
}

if (-not $SkipInstall) {
    Write-Host "Installing Python dependencies..." -ForegroundColor Green
    pip install -r requirements.txt
}

$envInfo = Get-Content ".env" | Where-Object { $_ -match "^OPENAI_API_KEY=" }
if (-not $envInfo -or $envInfo -match "your_openai_api_key_here$") {
    Write-Host "OPENAI_API_KEY is not configured in .env yet." -ForegroundColor Yellow
    Write-Host "Update .env, then rerun .\\start_medbrain.ps1" -ForegroundColor Yellow
    exit 1
}

Write-Host "Starting MedBRAIN AI on http://127.0.0.1:8000" -ForegroundColor Green
$env:PORT = "8000"
$env:MEDBRAIN_RELOAD = "true"
python -m scripts.start_server
