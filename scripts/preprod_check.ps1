# Pre-production readiness check for KORA (Windows PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "=== KORA Pre-Production Readiness Check ===" -ForegroundColor Cyan

Write-Host "`n1. Backend tests (pytest)..." -ForegroundColor Yellow
backend\.venv\Scripts\pytest.exe -c backend\pytest.ini backend\tests

Write-Host "`n2. Backend lint (ruff)..." -ForegroundColor Yellow
backend\.venv\Scripts\ruff.exe check backend\apps backend\tests --select E,F,W --ignore E501

Write-Host "`n3. Backend security scan (bandit)..." -ForegroundColor Yellow
backend\.venv\Scripts\bandit.exe -q -r backend\apps -x backend\apps\*\migrations -ll

Write-Host "`n4. Django migrations drift check..." -ForegroundColor Yellow
$env:USE_SQLITE_FALLBACK = "True"
$env:DJANGO_SETTINGS_MODULE = "config.settings.test"
backend\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run

Write-Host "`n5. Frontend typecheck, unit tests & production build..." -ForegroundColor Yellow
npm --prefix frontend run typecheck
npm --prefix frontend test
npm --prefix frontend run build

Write-Host "`n6. Production settings safety check (weak secret & live payments guard)..." -ForegroundColor Yellow
$env:DJANGO_SETTINGS_MODULE = "config.settings.prod"
$env:USE_SQLITE_FALLBACK = "False"
$env:DJANGO_SECRET_KEY = "prod-check-strong-random-key-0123456789abcdefghijklmnopqrstuvwxyz"
$env:RAZORPAY_MODE = "test"
$env:ALLOW_LIVE_PAYMENTS = "False"
backend\.venv\Scripts\python.exe backend\manage.py check --deploy

Write-Host "`nPre-production checks finished!" -ForegroundColor Green
