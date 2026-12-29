"""Opt-in integration checks against the loaded local Phase 3 database."""

import csv
import os
from pathlib import Path
import subprocess

import pytest

from data_generator.generate_banking_data import FILES, RAW

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(os.getenv("TEST_SOURCE_DB") != "1", reason="requires Phase 3 load")


def sql(statement, *, check=True):
    return subprocess.run(
        ["./source_db/local.sh", "sql", "-XAtq", "-v", "ON_ERROR_STOP=1"],
        cwd=ROOT, input=statement, capture_output=True, text=True, check=check,
    )


def test_counts_match_extract():
    for name in FILES:
        with (RAW / name).open(encoding="utf-8", newline="") as stream:
            expected = sum(1 for _ in csv.reader(stream)) - 1
        result = sql(f"SELECT count(*) FROM banking.{Path(name).stem};")
        assert int(result.stdout.strip()) == expected, name


def test_bad_balance_aborts_transaction():
    result = sql("""
        BEGIN;
        UPDATE banking.accounts SET closing_balance = closing_balance + 1
        WHERE account_id = (SELECT min(account_id) FROM banking.accounts);
        \\i source_db/check.sql
        ROLLBACK;
    """, check=False)
    assert result.returncode != 0
    assert "closing balance mismatch" in result.stderr
    sql("\\i source_db/check.sql")
