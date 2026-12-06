#!/usr/bin/env bash
# Personal Finance Tracker — run the web dashboard
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
fi
if [ ! -f data/finance.db ]; then
  .venv/bin/python -m finance_tracker.cli seed
fi
echo "Dashboard: http://127.0.0.1:5000"
.venv/bin/python -m finance_tracker.app --port 5000
