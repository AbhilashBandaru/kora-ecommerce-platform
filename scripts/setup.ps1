# Local setup script for Windows PowerShell
Write-Host "Setting up KORA E-Commerce Platform..." -ForegroundColor Cyan

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example — remember to customize secrets." -ForegroundColor Yellow
}

if (-not (Test-Path "backend\.venv")) {
    python -m venv backend\.venv
}

backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm --prefix frontend install

Write-Host "Setup complete! See README.md for run instructions." -ForegroundColor Green
