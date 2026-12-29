import csv

import pytest

from data_generator.generate_banking_data import FILES, generate
from data_generator.validate import validate


def test_repeatable_extract(tmp_path):
    customers, accounts, events, branches, loans, cards = generate(tmp_path, 100, 20)
    assert customers == 100 and accounts > 0 and events == accounts * 20
    assert branches == 24 and loans > 0 and cards > 0
    validate(tmp_path, 20)
    first = [(tmp_path / name).read_bytes() for name in FILES]
    generate(tmp_path, 100, 20)
    assert first == [(tmp_path / name).read_bytes() for name in FILES]


@pytest.mark.parametrize("file,field,value", [
    ("branches.csv", "city", ""),
    ("customers.csv", "email", ""),
    ("customers.csv", "kyc_status", "UNKNOWN"),
    ("accounts.csv", "branch_id", "B999"),
    ("loans.csv", "principal", "-100.00"),
    ("loans.csv", "disbursed_on", "2000-01-01"),
    ("loans.csv", "account_id", "A_MISSING"),
    ("credit_cards.csv", "outstanding_balance", "999999.00"),
    ("credit_cards.csv", "expires_on", "2020-01-01"),
    ("credit_cards.csv", "account_id", "A_MISSING"),
    ("transactions.csv", "amount", "-1.00"),
    ("transactions.csv", "transaction_at", "2025-02-30 12:00:00"),
    ("accounts.csv", "customer_id", "missing"),
    ("accounts.csv", "closing_balance", "-1"),
    ("transactions.csv", "account_id", "missing"),
    ("transactions.csv", "balance_after", "-1"),
    ("transactions.csv", "transaction_id", "T0000000002"),
])
def test_corruption_detected(tmp_path, file, field, value):
    generate(tmp_path, 100)
    path = tmp_path / file
    with path.open(newline="") as stream:
        rows = list(csv.reader(stream))
    rows[1][rows[0].index(field)] = value
    with path.open("w", newline="") as stream:
        csv.writer(stream).writerows(rows)
    with pytest.raises(ValueError):
        validate(tmp_path)


def test_invalid_count_leaves_files_alone(tmp_path):
    with pytest.raises(ValueError):
        generate(tmp_path, per_account=0)
    assert not list(tmp_path.iterdir())


def check_issue_log(clean, output):
    with (output / "issues.csv").open(newline="", encoding="utf-8") as stream:
        issues = list(csv.DictReader(stream))
    assert {issue["file"] for issue in issues} == set(FILES)
    for name in FILES:
        with (output / "dirty" / name).open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        for issue in reversed(issues):
            if issue["file"] != name:
                continue
            index = int(issue["data_row"]) - 1
            row = rows[index]
            assert next(iter(row.values())) == issue["record_id"]
            assert row[issue["field"]] == issue["injected"]
            if issue["issue"] == "duplicate_transaction":
                assert rows.pop(index) == rows[index - 1]
            else:
                assert issue["injected"] != issue["original"]
                row[issue["field"]] = issue["original"]
        with (clean / name).open(newline="", encoding="utf-8") as stream:
            assert rows == list(csv.DictReader(stream))


def test_issue_log_and_isolation(tmp_path):
    from data_generator.quality import create_quality_set

    clean, output = tmp_path / "clean", tmp_path / "quality"
    generate(clean, 100)
    before = [(clean / name).read_bytes() for name in FILES]
    create_quality_set(clean, output)
    assert before == [(clean / name).read_bytes() for name in FILES]
    with pytest.raises(ValueError, match="Missing location"):
        validate(output / "dirty")
    check_issue_log(clean, output)
    with pytest.raises(ValueError, match="separate"):
        create_quality_set(output / "dirty", output)
