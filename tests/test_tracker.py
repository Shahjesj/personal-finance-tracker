import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from finance_tracker.analysis import (  # noqa: E402
    category_breakdown,
    load_df,
    monthly_summary,
    summary,
)
from finance_tracker.db import (  # noqa: E402
    add_transaction,
    budget_status,
    connect,
    delete_transaction,
    get_budgets,
    list_transactions,
    set_budget,
    update_transaction,
)
from finance_tracker.import_export import export_csv, export_json, import_csv  # noqa: E402
from finance_tracker.seed import seed  # noqa: E402


@pytest.fixture
def conn(tmp_path):
    c = connect(str(tmp_path / "test.db"))
    yield c
    c.close()


@pytest.fixture
def seeded(tmp_path):
    c = connect(str(tmp_path / "seed.db"))
    seed(c)
    yield c
    c.close()


def test_add_and_list(conn):
    tx_id = add_transaction(conn, "2026-12-01", "expense", "Groceries", 1500, "test shop")
    rows = list_transactions(conn)
    assert len(rows) == 1
    assert rows[0]["id"] == tx_id
    assert rows[0]["amount"] == 1500
    assert rows[0]["category"] == "Groceries"


def test_add_rejects_bad_type_and_amount(conn):
    with pytest.raises(ValueError):
        add_transaction(conn, "2026-12-01", "gift", "Other", 100)
    with pytest.raises(ValueError):
        add_transaction(conn, "2026-12-01", "expense", "Other", -50)
    with pytest.raises(ValueError):
        add_transaction(conn, "not-a-date", "expense", "Other", 50)


def test_update_and_delete(conn):
    tx_id = add_transaction(conn, "2026-12-01", "expense", "Transport", 500)
    assert update_transaction(conn, tx_id, amount=750, note="cab")
    row = conn.execute("SELECT * FROM transactions WHERE id=?", (tx_id,)).fetchone()
    assert row["amount"] == 750 and row["note"] == "cab"
    assert delete_transaction(conn, tx_id)
    assert list_transactions(conn) == []
    assert not delete_transaction(conn, tx_id)


def test_budget_overspend_warning(conn):
    set_budget(conn, "2026-12", "Groceries", 1000)
    add_transaction(conn, "2026-12-03", "expense", "Groceries", 1400)
    status = budget_status(conn, "2026-12")
    assert status["Groceries"]["overspent"] is True
    assert status["Groceries"]["remaining"] == -400
    assert status["Groceries"]["pct_used"] == 140.0


def test_budget_on_track(conn):
    set_budget(conn, "2026-12", "Transport", 4000)
    add_transaction(conn, "2026-12-03", "expense", "Transport", 1000)
    status = budget_status(conn, "2026-12")
    assert status["Transport"]["overspent"] is False
    assert status["Transport"]["remaining"] == 3000
    assert get_budgets(conn, "2026-12") == {"Transport": 4000}


def test_seed_counts(seeded):
    df = load_df(seeded)
    assert len(df) == 55
    assert set(df["month"].unique()) == {"2026-10", "2026-11", "2026-12"}


def test_summary_headline_numbers(seeded):
    s = summary(load_df(seeded))
    # 3 x 85000 salary + 9000 + 12000 + 7500 freelance
    assert s["total_income"] == 283500.0
    assert s["total_expense"] == 145797.0
    assert s["net"] == 137703.0
    assert s["savings_rate"] == 48.6
    assert s["top_category"] == "Rent"
    assert s["top_category_amount"] == 54000.0
    assert s["tx_count"] == 55


def test_monthly_summary_mom(seeded):
    m = monthly_summary(load_df(seeded))
    assert list(m["month"]) == ["2026-10", "2026-11", "2026-12"]
    assert list(m["income"]) == [94000.0, 97000.0, 92500.0]
    assert m.iloc[0]["mom_expense_pct"] == 0.0
    # Nov expense up vs Oct
    assert m.iloc[1]["mom_expense_pct"] > 0


def test_category_breakdown(seeded):
    b = category_breakdown(load_df(seeded))
    assert b.iloc[0]["category"] == "Rent"
    assert b["amount"].sum() == 145797.0


def test_import_sample_csv(conn, tmp_path):
    src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "samples", "sample_bank.csv")
    imported, skipped, errors = import_csv(conn, src)
    assert imported == 8 and skipped == 0 and errors == []
    assert len(list_transactions(conn)) == 8


def test_import_rejects_bad_csv(conn, tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("foo,bar\n1,2\n")
    imported, skipped, errors = import_csv(conn, str(bad))
    assert imported == 0 and errors


def test_export_csv_and_json(seeded, tmp_path):
    csv_path = str(tmp_path / "out.csv")
    json_path = str(tmp_path / "out.json")
    assert export_csv(seeded, csv_path) == 55
    assert export_json(seeded, json_path) == 55
    with open(csv_path) as f:
        assert f.readline().strip() == "date,type,category,amount,note"
    import json as _json
    with open(json_path) as f:
        data = _json.load(f)
    assert len(data) == 55 and data[0]["category"] == "Salary"


def test_charts_generated(seeded, tmp_path):
    from finance_tracker.analysis import generate_all_charts
    charts = generate_all_charts(seeded, "2026-12", str(tmp_path / "charts"))
    assert set(charts) == {"category", "income_vs_expense", "budget_vs_actual"}
    for path in charts.values():
        assert os.path.exists(path) and os.path.getsize(path) > 5000


def test_dashboard_renders(seeded, tmp_path):
    from finance_tracker.app import create_app
    app = create_app(str(tmp_path / "seed.db"))
    # point the test app at the seeded db file by copying rows in: simpler — use same path
    app.config["TESTING"] = True
    client = app.test_client()
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Personal Finance Tracker" in resp.data
    assert b"283,500" in resp.data or b"283500" in resp.data
