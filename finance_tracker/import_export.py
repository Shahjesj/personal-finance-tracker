"""CSV import (bank statements) and CSV/JSON export."""
import csv
import json

from finance_tracker.db import add_transaction

# Common bank CSV header aliases -> our fields
HEADER_ALIASES = {
    "date": {"date", "transaction date", "txn date", "posted date"},
    "type": {"type", "transaction type", "debit/credit", "dr/cr"},
    "category": {"category", "description", "merchant", "payee"},
    "amount": {"amount", "value", "debit", "credit"},
    "note": {"note", "narration", "memo", "remarks"},
}


def _normalise_header(name):
    return name.strip().lower()


def _map_headers(fieldnames):
    mapping = {}
    for raw in fieldnames:
        norm = _normalise_header(raw)
        for field, aliases in HEADER_ALIASES.items():
            if norm in aliases and field not in mapping:
                mapping[field] = raw
    return mapping


def import_csv(conn, path):
    """Import a bank CSV. Returns (imported, skipped, errors)."""
    imported, skipped, errors = 0, 0, []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return 0, 0, ["empty CSV — no header row"]
        mapping = _map_headers(reader.fieldnames)
        if "date" not in mapping or "amount" not in mapping:
            return 0, 0, [f"could not find date/amount columns in: {reader.fieldnames}"]
        for i, row in enumerate(reader, start=2):
            try:
                raw_amount = str(row[mapping["amount"]]).replace(",", "").replace("₹", "").strip()
                amount = abs(float(raw_amount))
                raw_type = str(row.get(mapping.get("type", ""), "") or "").strip().lower()
                if raw_type in ("debit", "dr", "expense", "withdrawal"):
                    tx_type = "expense"
                elif raw_type in ("credit", "cr", "income", "deposit"):
                    tx_type = "income"
                else:
                    # No type column: negative amount = expense, positive = income
                    tx_type = "expense" if float(raw_amount) < 0 else "income"
                category = str(row.get(mapping.get("category", ""), "") or "").strip() or "Other"
                note = str(row.get(mapping.get("note", ""), "") or "").strip()
                add_transaction(conn, str(row[mapping["date"]]).strip(), tx_type,
                                category, amount, note)
                imported += 1
            except Exception as e:  # noqa: BLE001 - report per-row, keep going
                skipped += 1
                errors.append(f"row {i}: {e}")
    return imported, skipped, errors


def export_csv(conn, path):
    rows = conn.execute(
        "SELECT date, type, category, amount, note FROM transactions ORDER BY date"
    ).fetchall()
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "type", "category", "amount", "note"])
        for r in rows:
            w.writerow([r["date"], r["type"], r["category"], r["amount"], r["note"]])
    return len(rows)


def export_json(conn, path):
    rows = conn.execute(
        "SELECT id, date, type, category, amount, note FROM transactions ORDER BY date"
    ).fetchall()
    data = [dict(r) for r in rows]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return len(data)
