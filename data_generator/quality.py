"""Create a separate, deliberately dirty extract and a row-level answer key."""

import argparse
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from data_generator.generate_customers import RAW
from data_generator.validate import validate

# Each selected source row gets one defect. Rotate rules within each table.
RULES = {
    "branches.csv": [("missing_city", "city", "")],
    "customers.csv": [("missing_email", "email", ""), ("unknown_kyc", "kyc_status", "UNKNOWN")],
    "accounts.csv": [("unknown_branch", "branch_id", "B999")],
    "loans.csv": [("negative_principal", "principal", "-100.00"),
                  ("unknown_account", "account_id", "A_MISSING")],
    "credit_cards.csv": [("over_limit", "outstanding_balance", "999999.00"),
                         ("expired_card", "expires_on", "2020-01-01")],
    "transactions.csv": [("duplicate_transaction", "transaction_id", None),
                         ("negative_amount", "amount", "-1.00"),
                         ("invalid_timestamp", "transaction_at", "2025-02-30 12:00:00")],
}


def inject(source, target, report):
    rules = RULES[source.name]
    with (source.open(encoding="utf-8", newline="") as src,
          target.open("w", encoding="utf-8", newline="") as dst):
        reader = csv.DictReader(src)
        writer = csv.DictWriter(dst, fieldnames=reader.fieldnames)
        writer.writeheader()
        duplicates = issues = 0
        for index, row in enumerate(reader):
            if index % 500 == 0:
                issue, field, bad = rules[issues % len(rules)]
                original = row[field]
                if bad is None:
                    writer.writerow(row)
                    duplicates += 1
                    bad = original
                row[field] = bad
                report.writerow([source.name, index + duplicates + 1, row[reader.fieldnames[0]],
                                 issue, field, original, bad])
                issues += 1
            writer.writerow(row)
    return issues


def create_quality_set(source=RAW, output=RAW.parent / "quality", per_account=10):
    if (output / "dirty").resolve() == source.resolve():
        raise ValueError("Dirty output must be separate from the clean extract")
    validate(source, per_account)
    output.mkdir(parents=True, exist_ok=True)
    dirty = output / "dirty"
    dirty.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output) as temp:
        stage = Path(temp)
        with (stage / "issues.csv").open("w", encoding="utf-8", newline="") as stream:
            report = csv.writer(stream)
            report.writerow(["file", "data_row", "record_id", "issue", "field", "original", "injected"])
            total = sum(inject(source / name, stage / name, report) for name in RULES)
        for name in RULES:
            (stage / name).replace(dirty / name)
        (stage / "issues.csv").replace(output / "issues.csv")
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=RAW)
    parser.add_argument("--output", type=Path, default=RAW.parent / "quality")
    parser.add_argument("--transactions-per-account", type=int, default=10)
    args = parser.parse_args()
    total = create_quality_set(args.source, args.output, args.transactions_per_account)
    print(f"Injected {total:,} issues. See {args.output / 'issues.csv'}")
