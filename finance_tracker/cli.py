"""CLI for the Personal Finance Tracker."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from finance_tracker.analysis import load_df, monthly_summary, summary  # noqa: E402
from finance_tracker.db import (  # noqa: E402
    add_transaction,
    budget_status,
    connect,
    delete_transaction,
    get_budgets,
    list_transactions,
    set_budget,
)
from finance_tracker.import_export import export_csv, export_json, import_csv  # noqa: E402
from finance_tracker.seed import seed  # noqa: E402

DEFAULT_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "data", "finance.db")


def _conn(args):
    return connect(args.db)


def cmd_add(args):
    c = _conn(args)
    tx_id = add_transaction(c, args.date, args.type, args.category, args.amount, args.note or "")
    print(f"Added transaction #{tx_id}: {args.date} {args.type} {args.category} ₹{args.amount:.2f}")
    c.close()


def cmd_list(args):
    c = _conn(args)
    rows = list_transactions(c, month=args.month, tx_type=args.type, category=args.category)
    for r in rows:
        print(f"#{r['id']:>3} {r['date']} {r['type']:<7} {r['category']:<15} ₹{r['amount']:>9.2f}  {r['note']}")
    if not rows:
        print("No transactions found.")
    c.close()


def cmd_summary(args):
    c = _conn(args)
    df = load_df(c)
    s = summary(df)
    print(f"Transactions : {s['tx_count']}")
    print(f"Total income : ₹{s['total_income']:,.2f}")
    print(f"Total expense: ₹{s['total_expense']:,.2f}")
    print(f"Net savings  : ₹{s['net']:,.2f} ({s['savings_rate']}% savings rate)")
    print(f"Top category : {s['top_category']} (₹{s['top_category_amount']:,.2f})")
    print(f"Daily avg exp: ₹{s['daily_avg_expense']:,.2f}")
    print("\nMonth by month:")
    for _, row in monthly_summary(df).iterrows():
        print(f"  {row['month']}: income ₹{row['income']:,.2f}  expense ₹{row['expense']:,.2f}  "
              f"net ₹{row['net']:,.2f}  MoM expense {row['mom_expense_pct']:+.1f}%")
    c.close()


def cmd_budget(args):
    c = _conn(args)
    if args.amount is not None:
        set_budget(c, args.month, args.category, args.amount)
        print(f"Budget set: {args.month} {args.category} ₹{args.amount:.2f}")
    status = budget_status(c, args.month)
    if not status:
        print(f"No budgets for {args.month}.")
    for cat, st in sorted(status.items()):
        flag = " ⚠ OVERSPENT" if st["overspent"] else ""
        print(f"  {cat:<15} spent ₹{st['spent']:>9.2f} / ₹{st['budget']:>9.2f} "
              f"({st['pct_used']}% used, ₹{st['remaining']:,.2f} left){flag}")
    c.close()


def cmd_delete(args):
    c = _conn(args)
    print("Deleted." if delete_transaction(c, args.id) else "Not found.")
    c.close()


def cmd_import(args):
    c = _conn(args)
    imported, skipped, errors = import_csv(c, args.file)
    print(f"Imported {imported}, skipped {skipped}")
    for e in errors:
        print("  " + e)
    c.close()


def cmd_export(args):
    c = _conn(args)
    n = export_csv(c, args.file) if args.format == "csv" else export_json(c, args.file)
    print(f"Exported {n} transactions to {args.file}")
    c.close()


def cmd_seed(args):
    c = _conn(args)
    print(f"Seeded {seed(c)} transactions")
    c.close()


def build_parser():
    p = argparse.ArgumentParser(prog="finance", description="Personal Finance Tracker CLI")
    p.add_argument("--db", default=DEFAULT_DB)
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("add", help="add a transaction")
    a.add_argument("date"); a.add_argument("type", choices=["income", "expense"])
    a.add_argument("category"); a.add_argument("amount", type=float)
    a.add_argument("--note", default="")
    a.set_defaults(func=cmd_add)

    l = sub.add_parser("list", help="list transactions")
    l.add_argument("--month"); l.add_argument("--type", choices=["income", "expense"])
    l.add_argument("--category")
    l.set_defaults(func=cmd_list)

    s = sub.add_parser("summary", help="show headline numbers")
    s.set_defaults(func=cmd_summary)

    b = sub.add_parser("budget", help="set or view monthly budgets")
    b.add_argument("month"); b.add_argument("category", nargs="?", default=None)
    b.add_argument("amount", type=float, nargs="?", default=None)
    b.set_defaults(func=cmd_budget)

    d = sub.add_parser("delete", help="delete a transaction")
    d.add_argument("id", type=int)
    d.set_defaults(func=cmd_delete)

    i = sub.add_parser("import", help="import a bank CSV")
    i.add_argument("file")
    i.set_defaults(func=cmd_import)

    e = sub.add_parser("export", help="export to CSV or JSON")
    e.add_argument("file"); e.add_argument("--format", choices=["csv", "json"], default="csv")
    e.set_defaults(func=cmd_export)

    sd = sub.add_parser("seed", help="seed 3 months of sample data")
    sd.set_defaults(func=cmd_seed)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
