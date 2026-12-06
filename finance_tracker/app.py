"""Flask web dashboard for the Personal Finance Tracker."""
import os

from flask import Flask, jsonify, redirect, render_template, request, send_from_directory, url_for

from finance_tracker.analysis import (
    category_breakdown,
    chart_budget_vs_actual,
    chart_income_vs_expense,
    chart_spending_by_category,
    generate_all_charts,
    load_df,
    monthly_summary,
    summary,
)
from finance_tracker.db import (
    DEFAULT_CATEGORIES,
    add_transaction,
    budget_status,
    connect,
    delete_transaction,
    get_budgets,
    list_transactions,
    set_budget,
    update_transaction,
)
from finance_tracker.seed import seed as seed_db

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def create_app(db_path=None):
    app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"),
                static_folder=os.path.join(BASE_DIR, "static"))
    app.config["DB_PATH"] = db_path or os.path.join(BASE_DIR, "data", "finance.db")
    app.config["CHART_DIR"] = os.path.join(BASE_DIR, "static", "charts")

    def conn():
        return connect(app.config["DB_PATH"])

    @app.route("/")
    def index():
        month = request.args.get("month", "2026-12")
        c = conn()
        df = load_df(c)
        summ = summary(df)
        monthly = monthly_summary(df)
        budgets = budget_status(c, month)
        charts = generate_all_charts(c, month, app.config["CHART_DIR"])
        txs = list_transactions(c, limit=50)
        c.close()
        return render_template(
            "index.html",
            summary=summ,
            monthly=monthly.to_dict("records"),
            budgets=budgets,
            transactions=txs,
            month=month,
            categories=sorted({cat for _, cat in DEFAULT_CATEGORIES}),
            chart_files={k: os.path.basename(v) for k, v in charts.items()},
        )

    @app.route("/add", methods=["POST"])
    def add():
        c = conn()
        try:
            add_transaction(
                c,
                request.form["date"],
                request.form["type"],
                request.form["category"],
                float(request.form["amount"]),
                request.form.get("note", ""),
            )
        except (ValueError, KeyError) as e:
            c.close()
            return str(e), 400
        c.close()
        return redirect(url_for("index", month=request.form["date"][:7]))

    @app.route("/delete/<int:tx_id>", methods=["POST"])
    def delete(tx_id):
        c = conn()
        delete_transaction(c, tx_id)
        c.close()
        return redirect(url_for("index"))

    @app.route("/edit/<int:tx_id>", methods=["POST"])
    def edit(tx_id):
        c = conn()
        fields = {k: v for k, v in request.form.items() if k in ("date", "type", "category", "amount", "note") and v != ""}
        if "amount" in fields:
            fields["amount"] = float(fields["amount"])
        try:
            update_transaction(c, tx_id, **fields)
        except ValueError as e:
            c.close()
            return str(e), 400
        c.close()
        return redirect(url_for("index"))

    @app.route("/budget", methods=["POST"])
    def budget():
        c = conn()
        try:
            set_budget(c, request.form["month"], request.form["category"], float(request.form["amount"]))
        except ValueError as e:
            c.close()
            return str(e), 400
        c.close()
        return redirect(url_for("index", month=request.form["month"]))

    @app.route("/api/summary")
    def api_summary():
        c = conn()
        result = summary(load_df(c))
        result["monthly"] = monthly_summary(load_df(c)).to_dict("records")
        result["categories"] = category_breakdown(load_df(c)).to_dict("records")
        c.close()
        return jsonify(result)

    @app.route("/api/budgets")
    def api_budgets():
        month = request.args.get("month", "2026-12")
        c = conn()
        result = budget_status(c, month)
        c.close()
        return jsonify(result)

    @app.route("/charts/<path:filename>")
    def charts(filename):
        return send_from_directory(app.config["CHART_DIR"], filename)

    @app.cli.command("seed")
    def seed_command():
        c = conn()
        n = seed_db(c)
        c.close()
        print(f"Seeded {n} transactions")

    return app


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Personal Finance Tracker web dashboard")
    parser.add_argument("--db", default=os.path.join(BASE_DIR, "data", "finance.db"))
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--seed", action="store_true", help="seed sample data first")
    args = parser.parse_args()
    if args.seed:
        c = connect(args.db)
        print(f"Seeded {seed_db(c)} transactions")
        c.close()
    app = create_app(args.db)
    app.run(host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
