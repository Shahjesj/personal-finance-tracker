"""Insights and charts computed from the transactions table (Pandas)."""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

plt.rcParams["figure.figsize"] = (8, 4.5)


def load_df(conn):
    rows = conn.execute(
        "SELECT id, date, type, category, amount, note FROM transactions ORDER BY date"
    ).fetchall()
    df = pd.DataFrame([dict(r) for r in rows])
    if df.empty:
        return pd.DataFrame(columns=["id", "date", "type", "category", "amount", "note"])
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.strftime("%Y-%m")
    return df


def summary(df):
    """Headline numbers for a dataframe of transactions."""
    if df.empty:
        return {
            "total_income": 0.0,
            "total_expense": 0.0,
            "net": 0.0,
            "savings_rate": 0.0,
            "tx_count": 0,
            "top_category": None,
            "top_category_amount": 0.0,
            "daily_avg_expense": 0.0,
        }
    income = float(df.loc[df["type"] == "income", "amount"].sum())
    expense = float(df.loc[df["type"] == "expense", "amount"].sum())
    exp = df[df["type"] == "expense"]
    top = exp.groupby("category")["amount"].sum().sort_values(ascending=False)
    days = max((df["date"].max() - df["date"].min()).days + 1, 1)
    return {
        "total_income": round(income, 2),
        "total_expense": round(expense, 2),
        "net": round(income - expense, 2),
        "savings_rate": round(100 * (income - expense) / income, 1) if income else 0.0,
        "tx_count": int(len(df)),
        "top_category": str(top.index[0]) if not top.empty else None,
        "top_category_amount": round(float(top.iloc[0]), 2) if not top.empty else 0.0,
        "daily_avg_expense": round(expense / days, 2),
    }


def monthly_summary(df):
    """Per-month income/expense/net, plus month-over-month expense change %."""
    if df.empty:
        return pd.DataFrame(columns=["month", "income", "expense", "net", "mom_expense_pct"])
    piv = df.pivot_table(index="month", columns="type", values="amount",
                         aggfunc="sum", fill_value=0.0)
    for col in ("income", "expense"):
        if col not in piv.columns:
            piv[col] = 0.0
    out = piv.reset_index()[["month", "income", "expense"]].sort_values("month")
    out["net"] = out["income"] - out["expense"]
    out["mom_expense_pct"] = out["expense"].pct_change().fillna(0) * 100
    return out.round(2)


def category_breakdown(df):
    if df.empty:
        return pd.DataFrame(columns=["category", "amount"])
    exp = df[df["type"] == "expense"]
    if exp.empty:
        return pd.DataFrame(columns=["category", "amount"])
    return (exp.groupby("category")["amount"].sum()
            .sort_values(ascending=False).reset_index().round(2))


def _save(fig, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def chart_spending_by_category(df, path):
    data = category_breakdown(df)
    fig, ax = plt.subplots()
    if data.empty:
        ax.text(0.5, 0.5, "No expense data yet", ha="center")
    else:
        ax.barh(data["category"][::-1], data["amount"][::-1], color="#14B8A6")
        ax.set_xlabel("Amount (₹)")
        ax.set_title("Spending by category")
    return _save(fig, path)


def chart_income_vs_expense(df, path):
    monthly = monthly_summary(df)
    fig, ax = plt.subplots()
    if monthly.empty:
        ax.text(0.5, 0.5, "No data yet", ha="center")
    else:
        x = range(len(monthly))
        ax.bar([i - 0.2 for i in x], monthly["income"], 0.4, label="Income", color="#22C55E")
        ax.bar([i + 0.2 for i in x], monthly["expense"], 0.4, label="Expense", color="#EF4444")
        ax.set_xticks(list(x))
        ax.set_xticklabels(monthly["month"])
        ax.set_ylabel("Amount (₹)")
        ax.set_title("Income vs expense by month")
        ax.legend()
    return _save(fig, path)


def chart_budget_vs_actual(budget_status, path):
    fig, ax = plt.subplots()
    if not budget_status:
        ax.text(0.5, 0.5, "No budgets set for this month", ha="center")
    else:
        cats = sorted(budget_status)
        budgets = [budget_status[c]["budget"] for c in cats]
        spent = [budget_status[c]["spent"] for c in cats]
        x = range(len(cats))
        ax.bar([i - 0.2 for i in x], budgets, 0.4, label="Budget", color="#3B82F6")
        ax.bar([i + 0.2 for i in x], spent, 0.4, label="Spent", color="#F59E0B")
        ax.set_xticks(list(x))
        ax.set_xticklabels(cats, rotation=20, ha="right")
        ax.set_ylabel("Amount (₹)")
        ax.set_title("Budget vs actual")
        ax.legend()
    return _save(fig, path)


def generate_all_charts(conn, month, out_dir):
    df = load_df(conn)
    from finance_tracker.db import budget_status as _bs
    return {
        "category": chart_spending_by_category(df, os.path.join(out_dir, "spending_by_category.png")),
        "income_vs_expense": chart_income_vs_expense(df, os.path.join(out_dir, "income_vs_expense.png")),
        "budget_vs_actual": chart_budget_vs_actual(_bs(conn, month), os.path.join(out_dir, "budget_vs_actual.png")),
    }
