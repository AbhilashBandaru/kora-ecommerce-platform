#!/usr/bin/env bash
set -euo pipefail

echo "Setting up KORA E-Commerce Platform..."

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "Created .env from .env.example — remember to customize secrets."
fi

if [ ! -d "backend/.venv" ]; then
  python3 -m venv backend/.venv
fi

backend/.venv/bin/pip install -r backend/requirements.txt
npm --prefix frontend install

echo "Setup complete! See README.md for run instructions."
