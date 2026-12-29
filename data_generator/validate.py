"""Check a Phase 2 extract independently of the generator's in-memory state."""

import argparse
import csv
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from data_generator.generate_customers import RAW
from data_generator.products import AS_OF


def rows(folder, filename, key):
    seen = set()
    with (folder / filename).open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            identifier = row[key]
            if not identifier or identifier in seen:
                raise ValueError(f"{filename} contains an empty or duplicate {key} ({identifier})")
            seen.add(identifier)
            yield row


def validate_products(folder, savings):
    loans = cards = 0
    for row in rows(folder, "loans.csv", "loan_id"):
        opened = savings.get(row["account_id"])
        principal = Decimal(row["principal"])
        due = Decimal(row["outstanding_principal"])
        if (not opened or not opened <= date.fromisoformat(row["disbursed_on"]) <= AS_OF
                or row["loan_type"] not in {"HOME", "AUTO", "PERSONAL"}
                or int(row["term_months"]) <= 0 or Decimal(row["annual_rate_pct"]) <= 0
                or principal <= 0 or not 0 <= due <= principal
                or row["status"] not in {"ACTIVE", "OVERDUE", "CLOSED"}
                or (row["status"] == "CLOSED") != (due == 0)):
            raise ValueError(f"Invalid loan {row['loan_id']}")
        loans += 1
    for row in rows(folder, "credit_cards.csv", "card_id"):
        opened = savings.get(row["account_id"])
        limit = Decimal(row["credit_limit"])
        due = Decimal(row["outstanding_balance"])
        if (not opened or not opened <= date.fromisoformat(row["issued_on"]) <= AS_OF
                or date.fromisoformat(row["expires_on"]) <= AS_OF
                or limit <= 0 or not 0 <= due <= limit
                or row["status"] not in {"ACTIVE", "BLOCKED", "CLOSED"}
                or (row["status"] == "CLOSED" and due != 0)):
            raise ValueError(f"Invalid credit card {row['card_id']}")
        cards += 1
    return loans, cards


def validate(folder, per_account=10):
    branches = set()
    for row in rows(folder, "branches.csv", "branch_id"):
        if not all(row[field].strip() for field in ("branch_name", "city", "state")):
            raise ValueError(f"Missing location for {row['branch_id']}")
        branches.add(row["branch_id"])
    if not branches:
        raise ValueError("Missing branches")
    savings = {}
    verified = {}
    customer_count = 0
    for row in rows(folder, "customers.csv", "customer_id"):
        customer_count += 1
        if not row["email"].strip():
            raise ValueError(f"Missing email for {row['customer_id']}")
        if row["created_at"] > row["updated_at"] or row["kyc_status"] not in {"VERIFIED", "PENDING"}:
            raise ValueError(f"Invalid profile for {row['customer_id']}")
        if row["kyc_status"] == "VERIFIED":
            verified[row["customer_id"]] = row["updated_at"]

    balances, closing, last, counts = {}, {}, {}, {}
    owners = set()
    for row in rows(folder, "accounts.csv", "account_id"):
        account, owner = row["account_id"], row["customer_id"]
        if owner not in verified or row["opened_at"] < verified[owner]:
            raise ValueError(f"Invalid owner or opening date for {account}")
        if row["branch_id"] not in branches:
            raise ValueError(f"Unknown branch for {account}")
        if row["account_type"] == "SAVINGS":
            savings[account] = datetime.fromisoformat(row["opened_at"]).date()
        owners.add(owner)
        balances[account] = Decimal(row["opening_balance"])
        closing[account] = Decimal(row["closing_balance"])
        last[account] = datetime.fromisoformat(row["opened_at"])
        counts[account] = 0
    if not customer_count or owners != verified.keys():
        raise ValueError("Missing customers or accounts")

    loans, cards = validate_products(folder, savings)
    failed = 0
    for row in rows(folder, "transactions.csv", "transaction_id"):
        account, txn = row["account_id"], row["transaction_id"]
        when = datetime.fromisoformat(row["transaction_at"])
        if account not in last or when <= last[account] or when.year != 2025:
            raise ValueError(f"Invalid account or transaction time for {txn}")
        last[account] = when
        counts[account] += 1
        amount = Decimal(row["amount"])
        kind = row["transaction_type"]
        if amount <= 0 or kind not in {"DEBIT", "CREDIT"}:
            raise ValueError(f"Invalid amount or type for {txn}")
        if row["status"] == "SUCCESS":
            balances[account] += amount if kind == "CREDIT" else -amount
        elif row["status"] == "FAILED":
            failed += 1
        else:
            raise ValueError(f"Invalid status for {txn}")
        if balances[account] < 0 or balances[account] != Decimal(row["balance_after"]):
            raise ValueError(f"Incorrect balance after {txn}")

    for account in balances:
        if counts[account] != per_account or balances[account] != closing[account]:
            raise ValueError(f"Incorrect transaction count or closing balance for {account}")
    print(f"Validated {customer_count:,} customers ({len(verified):,} verified), "
          f"{len(branches):,} branches, {loans:,} loans, {cards:,} cards, {len(balances):,} accounts and "
          f"{sum(counts.values()):,} transactions ({failed:,} failed attempts).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RAW)
    parser.add_argument("--transactions-per-account", type=int, default=10)
    args = parser.parse_args()
    validate(args.output, args.transactions_per_account)
