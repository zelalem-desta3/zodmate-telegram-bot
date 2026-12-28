#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "Creating Python virtual environment..."
  python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate
echo "Installing dependencies..."
pip install -r requirements.txt

if [ ! -f ".env" ]; then
  echo "First-time setup detected — launching Zodmate setup wizard..."
  python3 setup_bot.py
fi

echo "Starting Zodmate Telegram Bot..."
python3 bot.py
