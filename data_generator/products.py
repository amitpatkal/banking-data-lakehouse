"""Synthetic branch directory and year-end credit exposures in INR."""

import csv
from datetime import date, timedelta
from random import Random

LOCATIONS = [
    ("Mumbai", "Maharashtra"), ("Pune", "Maharashtra"), ("Delhi", "Delhi"),
    ("Bengaluru", "Karnataka"), ("Chennai", "Tamil Nadu"), ("Hyderabad", "Telangana"),
    ("Kolkata", "West Bengal"), ("Ahmedabad", "Gujarat"), ("Jaipur", "Rajasthan"),
    ("Kochi", "Kerala"), ("Lucknow", "Uttar Pradesh"), ("Indore", "Madhya Pradesh"),
]
AS_OF = date(2025, 12, 31)


def write_branches(output):
    ids = []
    with (output / "branches.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["branch_id", "branch_name", "city", "state"])
        for city, state in LOCATIONS:
            for area in ("Central", "North"):
                ids.append(f"B{len(ids) + 1:03d}")
                writer.writerow([ids[-1], f"{city} {area}", city, state])
    return ids


def write_products(output, seed):
    loans, cards = Random(seed + 4), Random(seed + 5)
    loan_count = card_count = 0
    with (
        (output / "accounts.csv").open(encoding="utf-8", newline="") as accounts,
        (output / "loans.csv").open("w", encoding="utf-8", newline="") as loan_file,
        (output / "credit_cards.csv").open("w", encoding="utf-8", newline="") as card_file,
    ):
        loan = csv.writer(loan_file)
        card = csv.writer(card_file)
        loan.writerow(["loan_id", "account_id", "loan_type", "disbursed_on", "principal",
                       "annual_rate_pct", "term_months", "outstanding_principal", "status"])
        card.writerow(["card_id", "account_id", "network", "issued_on", "expires_on",
                       "credit_limit", "outstanding_balance", "status"])
        for row in csv.DictReader(accounts):
            if row["account_type"] != "SAVINGS":
                continue
            account = row["account_id"]
            opened = date.fromisoformat(row["opened_at"][:10])
            months = (AS_OF.year - opened.year) * 12 + AS_OF.month - opened.month
            if loans.random() < 0.30:
                loan_count += 1
                kind, term, units, rate = loans.choice([
                    ("HOME", 240, (100, 800), (750, 1000)),
                    ("AUTO", 60, (20, 150), (850, 1250)),
                    ("PERSONAL", 36, (5, 50), (1100, 1900)),
                ])
                principal = loans.randint(*units) * 10_000
                elapsed = loans.randint(1, min(24, months - 1))
                start = date(AS_OF.year - elapsed // 12, 12 - elapsed % 12, 1)
                status = loans.choices(["ACTIVE", "OVERDUE", "CLOSED"], [85, 10, 5])[0]
                paid = elapsed - 1 if status == "OVERDUE" else elapsed
                due = 0 if status == "CLOSED" else principal - principal * paid // term
                loan.writerow([f"L{loan_count:07d}", account, kind, start, f"{principal}.00",
                               f"{loans.randint(*rate) / 100:.2f}", term, f"{due}.00", status])
            if cards.random() < 0.45:
                card_count += 1
                issued = AS_OF - timedelta(days=cards.randrange(min(730, (AS_OF - opened).days)))
                limit = cards.choice([25_000, 50_000, 100_000, 200_000, 500_000])
                status = cards.choices(["ACTIVE", "BLOCKED", "CLOSED"], [90, 6, 4])[0]
                balance = 0 if status == "CLOSED" else cards.randint(0, limit)
                card.writerow([f"CC{card_count:07d}", account, cards.choice(["VISA", "RUPAY", "MASTERCARD"]),
                               issued, issued + timedelta(days=1825), f"{limit}.00", f"{balance}.00", status])
    return loan_count, card_count
