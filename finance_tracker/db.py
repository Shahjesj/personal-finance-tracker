"""Personal Finance Tracker — SQLite storage, budgets, insights, charts."""
import os
import sqlite3
from datetime import date

DEFAULT_CATEGORIES = [
    ("income", "Salary"),
    ("income", "Freelance"),
    ("income", "Other Income"),
    ("expense", "Rent"),
    ("expense", "Groceries"),
    ("expense", "Transport"),
    ("expense", "Food & Dining"),
    ("expense", "Entertainment"),
    ("expense", "Shopping"),
    ("expense", "Utilities"),
    ("expense", "Health"),
    ("expense", "Subscriptions"),
    ("expense", "Other"),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('income', 'expense')),
    category TEXT NOT NULL,
    amount REAL NOT NULL CHECK (amount > 0),
    note TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS budgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    month TEXT NOT NULL,
    category TEXT NOT NULL,
    amount REAL NOT NULL CHECK (amount > 0),
    UNIQUE (month, category)
);
"""


def connect(db_path):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.commit()
    return conn


def add_transaction(conn, tx_date, tx_type, category, amount, note=""):
    if tx_type not in ("income", "expense"):
        raise ValueError("type must be 'income' or 'expense'")
    if float(amount) <= 0:
        raise ValueError("amount must be positive")
    # validate date format YYYY-MM-DD
    date.fromisoformat(str(tx_date))
    cur = conn.execute(
        "INSERT INTO transactions (date, type, category, amount, note)"
        " VALUES (?, ?, ?, ?, ?)",
        (str(tx_date), tx_type, category, float(amount), note or ""),
    )
    conn.commit()
    return cur.lastrowid


def get_transaction(conn, tx_id):
    return conn.execute("SELECT * FROM transactions WHERE id = ?", (tx_id,)).fetchone()


def list_transactions(conn, month=None, tx_type=None, category=None, limit=500):
    sql = "SELECT * FROM transactions WHERE 1=1"
    params = []
    if month:
        sql += " AND substr(date, 1, 7) = ?"
        params.append(month)
    if tx_type:
        sql += " AND type = ?"
        params.append(tx_type)
    if category:
        sql += " AND category = ?"
        params.append(category)
    sql += " ORDER BY date DESC, id DESC LIMIT ?"
    params.append(limit)
    return conn.execute(sql, params).fetchall()


def update_transaction(conn, tx_id, **fields):
    allowed = {"date", "type", "category", "amount", "note"}
    sets, params = [], []
    for key, value in fields.items():
        if key not in allowed:
            raise ValueError(f"cannot update {key}")
        if key == "amount" and float(value) <= 0:
            raise ValueError("amount must be positive")
        if key == "date":
            date.fromisoformat(str(value))
        sets.append(f"{key} = ?")
        params.append(value)
    if not sets:
        return False
    params.append(tx_id)
    cur = conn.execute(f"UPDATE transactions SET {', '.join(sets)} WHERE id = ?", params)
    conn.commit()
    return cur.rowcount > 0


def delete_transaction(conn, tx_id):
    cur = conn.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
    conn.commit()
    return cur.rowcount > 0


def set_budget(conn, month, category, amount):
    if float(amount) <= 0:
        raise ValueError("budget amount must be positive")
    conn.execute(
        "INSERT INTO budgets (month, category, amount) VALUES (?, ?, ?)"
        " ON CONFLICT(month, category) DO UPDATE SET amount = excluded.amount",
        (month, category, float(amount)),
    )
    conn.commit()


def get_budgets(conn, month):
    rows = conn.execute(
        "SELECT category, amount FROM budgets WHERE month = ? ORDER BY category", (month,)
    ).fetchall()
    return {r["category"]: r["amount"] for r in rows}


def budget_status(conn, month):
    """Per-category {budget, spent, remaining, overspent} for a month."""
    budgets = get_budgets(conn, month)
    spent_rows = conn.execute(
        "SELECT category, SUM(amount) AS total FROM transactions"
        " WHERE type = 'expense' AND substr(date, 1, 7) = ? GROUP BY category",
        (month,),
    ).fetchall()
    spent = {r["category"]: r["total"] for r in spent_rows}
    out = {}
    for category, budget in budgets.items():
        s = spent.get(category, 0.0)
        out[category] = {
            "budget": budget,
            "spent": round(s, 2),
            "remaining": round(budget - s, 2),
            "overspent": s > budget,
            "pct_used": round(100 * s / budget, 1) if budget else 0.0,
        }
    return out
