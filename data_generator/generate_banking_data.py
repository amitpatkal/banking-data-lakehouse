"""Build the six related Phase 2 CSV extracts in one run."""

import argparse
import csv
from datetime import timedelta
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from data_generator.generate_customers import RAW, START, generate_customers
from data_generator.products import write_branches, write_products

FILES = ("customers.csv", "accounts.csv", "transactions.csv",
         "branches.csv", "loans.csv", "credit_cards.csv")


def money(paise):
    return f"{paise // 100}.{paise % 100:02d}"


def write_activity(customers, output, per_account, seed):
    branches = write_branches(output)
    locations = Random(seed + 3)
    profiles = Random(seed + 1)
    events = Random(seed + 2)
    account_count = transaction_count = 0
    with (output / "transactions.csv").open("w", newline="", encoding="utf-8") as tx_file, (
        output / "accounts.csv"
    ).open("w", newline="", encoding="utf-8") as account_file:
        tx = csv.writer(tx_file)
        accounts = csv.writer(account_file)
        tx.writerow(["transaction_id", "account_id", "transaction_at", "transaction_type",
                     "channel", "amount", "status", "balance_after"])
        accounts.writerow(["account_id", "customer_id", "account_type", "opened_at",
                           "currency", "opening_balance", "closing_balance", "branch_id"])

        for customer in customers.itertuples(index=False):
            if customer.kyc_status != "VERIFIED":
                continue
            branch = locations.choice(branches)
            types = ["SAVINGS"]
            if profiles.random() < 0.25:
                types.append("CURRENT")
            for kind in types:
                account_count += 1
                account_id = f"A{account_count:07d}"
                opened = customer.updated_at + timedelta(hours=1)
                opening = balance = profiles.randint(100_000, 10_000_000)
                times = sorted(events.sample(range(365 * 86400), per_account))
                for offset in times:
                    transaction_count += 1
                    channel = events.choice(["UPI", "ATM", "CARD", "NEFT"])
                    debit = channel in ("ATM", "CARD") or events.random() < 0.5
                    amount = (events.randint(1, 100) * 10_000 if channel == "ATM"
                              else events.randint(100, 1_000_000))
                    success = events.random() >= 0.03 and (not debit or balance >= amount)
                    if success:
                        balance += -amount if debit else amount
                    tx.writerow([f"T{transaction_count:010d}", account_id,
                                 START + timedelta(seconds=offset), "DEBIT" if debit else "CREDIT",
                                 channel, money(amount), "SUCCESS" if success else "FAILED",
                                 money(balance)])
                accounts.writerow([account_id, customer.customer_id, kind, opened, "INR",
                                   money(opening), money(balance), branch])
    return account_count, transaction_count, len(branches)


def generate(output=RAW, count=10_000, per_account=10, seed=42):
    if count < 1 or not 1 <= per_account <= 365 * 86400:
        raise ValueError("Use positive counts and at most one transaction per second per account.")
    customers = generate_customers(count, seed)
    output.mkdir(parents=True, exist_ok=True)
    # Finish all files before replacing any previous extract.
    with TemporaryDirectory(dir=output) as tmp:
        stage = Path(tmp)
        customers.to_csv(stage / FILES[0], index=False)
        accounts, transactions, branches = write_activity(customers, stage, per_account, seed)
        loans, cards = write_products(stage, seed)
        for name in FILES:
            (stage / name).replace(output / name)
    return count, accounts, transactions, branches, loans, cards


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customers", type=int, default=10_000)
    parser.add_argument("--transactions-per-account", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=RAW)
    args = parser.parse_args()
    try:
        counts = generate(args.output, args.customers, args.transactions_per_account, args.seed)
    except ValueError as error:
        parser.error(str(error))
    for name, rows in zip(FILES, counts):
        print(f"{args.output / name}  {rows:,} rows")
