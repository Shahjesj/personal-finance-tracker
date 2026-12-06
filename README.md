# Personal Finance Tracker

Track income and expenses, set monthly budgets, and see where your money actually goes — in a local web dashboard and CLI. No cloud, no subscription, no account. Your data stays in a local SQLite file.

![Dashboard](docs/screenshot.png)

## Features

- **Transactions** — add, edit, and delete income/expense entries (date, category, amount, note) from the dashboard or CLI
- **Monthly budgets** — set a budget per category; the dashboard flags overspending with a warning and shows % used and money left
- **Charts** — spending by category, income vs expense over time, budget vs actual (Matplotlib)
- **CSV import** — import a bank statement CSV (date / type / category / amount / note, with common header aliases). A sample is in `samples/sample_bank.csv`
- **Export** — dump all transactions to CSV or JSON
- **Insights** — total income/expense, net savings, savings rate, top spending category, daily average expense, month-over-month change
- **Web dashboard + CLI** — Flask dashboard at `http://127.0.0.1:5000`, full CLI in `finance_tracker/cli.py`
- **Seed data** — 3 months of realistic sample transactions (Oct–Dec 2026) so charts show real data on first run

## Quick start

```bash
./run.sh
# then open http://127.0.0.1:5000
```

Or manually:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m finance_tracker.cli seed        # 55 sample transactions
.venv/bin/python -m finance_tracker.cli summary     # headline numbers
.venv/bin/python -m finance_tracker.app --port 5000 # dashboard
```

## CLI examples

```bash
.venv/bin/python -m finance_tracker.cli add 2026-12-06 expense Groceries 2400 --note "Weekly shop"
.venv/bin/python -m finance_tracker.cli list --month 2026-12
.venv/bin/python -m finance_tracker.cli budget 2026-12 Groceries 12000
.venv/bin/python -m finance_tracker.cli import samples/sample_bank.csv
.venv/bin/python -m finance_tracker.cli export out.csv
.venv/bin/python -m finance_tracker.cli export out.json --format json
```

## Seed data — headline numbers

55 transactions over Oct–Dec 2026:

| | Amount |
|---|---|
| Total income | ₹283,500.00 |
| Total expense | ₹145,797.00 |
| Net savings | ₹137,703.00 |
| Savings rate | 48.6% |
| Top spending category | Rent — ₹54,000.00 |
| Daily average expense | ₹1,602.16 |

## Project layout

```
finance_tracker/
  db.py            # SQLite storage, budgets, CRUD
  analysis.py      # Pandas insights + Matplotlib charts
  import_export.py # bank CSV import, CSV/JSON export
  seed.py          # deterministic 3-month sample data
  app.py           # Flask dashboard
  cli.py           # command-line interface
templates/index.html
static/style.css
samples/sample_bank.csv
tests/            # 14 pytest tests
```

## Tests

```bash
.venv/bin/python -m pytest -q
# 14 passed
```

## Limitations (honest)

- Single user, single local database — no multi-user accounts or sync.
- No live bank connection — import is CSV-only; banks that export different columns may need a header tweak (aliases are in `finance_tracker/import_export.py`).
- Charts are static PNGs regenerated on each dashboard load, not interactive.
- Amounts are in ₹ in the sample data; the app itself is currency-agnostic (it just formats with ₹).
