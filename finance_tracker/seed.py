"""Seed the tracker with 3 months of realistic sample transactions.

Oct–Dec 2026, salaried income + freelance, everyday Indian household spending.
Deterministic (fixed list, no randomness) so tests and screenshots are stable.
"""
import random

from finance_tracker.db import add_transaction, set_budget

SEED_BUDGETS = {
    "2026-12": {"Groceries": 12000, "Food & Dining": 6000, "Transport": 4000,
                "Entertainment": 3000, "Shopping": 8000, "Utilities": 5000},
}

# (day, type, category, amount, note)
OCT = [
    (1, "income", "Salary", 85000, "Monthly salary"),
    (2, "expense", "Rent", 18000, "House rent"),
    (3, "expense", "Groceries", 2450, "Weekly groceries — BigBasket"),
    (5, "expense", "Transport", 1200, "Metro card recharge"),
    (6, "expense", "Food & Dining", 850, "Dinner with friends"),
    (8, "expense", "Utilities", 2100, "Electricity bill"),
    (10, "expense", "Groceries", 1980, "Weekly groceries"),
    (12, "income", "Freelance", 9000, "Logo design — client A"),
    (13, "expense", "Subscriptions", 1499, "Streaming + music"),
    (15, "expense", "Transport", 950, "Fuel"),
    (17, "expense", "Groceries", 2310, "Weekly groceries"),
    (19, "expense", "Shopping", 3200, "Winter clothes"),
    (21, "expense", "Food & Dining", 1200, "Family lunch"),
    (23, "expense", "Health", 1800, "Pharmacy"),
    (24, "expense", "Groceries", 2670, "Weekly groceries"),
    (26, "expense", "Entertainment", 1500, "Movie tickets"),
    (28, "expense", "Utilities", 950, "Internet bill"),
    (30, "expense", "Transport", 1100, "Fuel"),
]
NOV = [
    (1, "income", "Salary", 85000, "Monthly salary"),
    (2, "expense", "Rent", 18000, "House rent"),
    (3, "expense", "Groceries", 2520, "Weekly groceries"),
    (5, "expense", "Food & Dining", 980, "Office lunch"),
    (7, "expense", "Transport", 1300, "Metro + cab"),
    (9, "expense", "Utilities", 1950, "Electricity bill"),
    (10, "expense", "Groceries", 2140, "Weekly groceries"),
    (11, "income", "Freelance", 12000, "Website fixes — client B"),
    (13, "expense", "Shopping", 5400, "Shoes"),
    (15, "expense", "Groceries", 2290, "Weekly groceries"),
    (17, "expense", "Entertainment", 2200, "Concert tickets"),
    (19, "expense", "Food & Dining", 1450, "Birthday dinner"),
    (21, "expense", "Health", 2600, "Dental checkup"),
    (23, "expense", "Groceries", 2480, "Weekly groceries"),
    (25, "expense", "Subscriptions", 1499, "Streaming + music"),
    (27, "expense", "Transport", 1050, "Fuel"),
    (28, "expense", "Utilities", 950, "Internet bill"),
    (30, "expense", "Groceries", 2610, "Weekly groceries"),
]
DEC = [
    (1, "income", "Salary", 85000, "Monthly salary"),
    (2, "expense", "Rent", 18000, "House rent"),
    (3, "expense", "Groceries", 2680, "Weekly groceries"),
    (4, "income", "Freelance", 7500, "Poster design — client C"),
    (5, "expense", "Transport", 1150, "Metro card recharge"),
    (6, "expense", "Food & Dining", 1100, "Weekend brunch"),
    (8, "expense", "Utilities", 2200, "Electricity bill"),
    (10, "expense", "Groceries", 2410, "Weekly groceries"),
    (12, "expense", "Shopping", 6800, "Gifts"),
    (14, "expense", "Entertainment", 1800, "Movie night"),
    (15, "expense", "Transport", 900, "Fuel"),
    (17, "expense", "Groceries", 2530, "Weekly groceries"),
    (19, "expense", "Food & Dining", 1350, "Dinner out"),
    (21, "expense", "Health", 1400, "Vitamins"),
    (23, "expense", "Groceries", 2750, "Weekly groceries"),
    (25, "expense", "Subscriptions", 1499, "Streaming + music"),
    (27, "expense", "Shopping", 4100, "Home decor"),
    (28, "expense", "Utilities", 950, "Internet bill"),
    (30, "expense", "Transport", 1000, "Fuel"),
]


def seed(conn):
    random.seed(42)  # kept for future generated rows; current data is fixed
    count = 0
    for year_month, rows in (("2026-10", OCT), ("2026-11", NOV), ("2026-12", DEC)):
        for day, tx_type, category, amount, note in rows:
            add_transaction(conn, f"{year_month}-{day:02d}", tx_type, category, amount, note)
            count += 1
    for month, budgets in SEED_BUDGETS.items():
        for category, amount in budgets.items():
            set_budget(conn, month, category, amount)
    return count
