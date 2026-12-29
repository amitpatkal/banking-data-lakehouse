# Banking data lakehouse

## Project map

The [shared design](https://chatgpt.com/s/t_6b339f3821b48191b7d2b53a0e15b9d7)
describes a proposed migration. The local source uses synthetic files and PostgreSQL.

| Stage | Purpose | Status |
| --- | --- | --- |
| Phase 1 · environment | [Installed versions](PHASE_1_VERSIONS.md) | Python dependencies for Phase 2 checked. Service availability unverified. |
| Phase 2 · source data | Generate linked synthetic banking CSVs in place of live source exports | Local generator and checks available |
| Phase 3 · source database | Load clean CSVs into local PostgreSQL and reconcile the ledger | Implemented |
| Phase 4 · ingestion and Phase 5 · Bronze | Land source files and eventual Oracle/Hadoop extracts in S3 using Glue, preserving the original data | Planned |
| Silver | Validate, deduplicate and standardize in Databricks with PySpark | Planned |
| Gold | Build Delta Lake aggregates such as daily successful debit volume and failed attempt rates | Planned |
| Serving | Use Snowflake, Redshift and dbt for reporting | Planned |

The design also proposes Step Functions for orchestration and Jenkins with Git for CI/CD.
PostgreSQL stands in for the proposed Oracle source. No cloud resources or live banking connections
are used. Before AWS ingestion, check access to the intended AWS account, region, S3
destination and Glue role.

## Phase 2 walkthrough

Use the project root. The existing virtual environment includes the required packages.
On a fresh machine create a virtual environment and install the versions in
[requirements-phase2.txt](requirements-phase2.txt).

1. Generate all six CSVs together so their keys and balances agree.
2. Read them back and reconcile the ledger independently.
3. Create the separate quality exercise from the validated files.
4. Run tests for repeatability, invalid inputs and corrupted data.

```sh
venv/bin/python -m data_generator.generate_banking_data
venv/bin/python -m data_generator.validate
venv/bin/python -m data_generator.quality
venv/bin/python -m pytest tests -q
```

The first command replaces the six named files in `data/raw/`, which Git ignores.
The original customer-only script still runs but replaces just customers.csv.
Use the full command whenever changing the seed or scale. For a separate trial run use

```sh
venv/bin/python -m data_generator.generate_banking_data --customers 100 --transactions-per-account 5 --seed 7 --output data/raw/trial
venv/bin/python -m data_generator.validate --transactions-per-account 5 --output data/raw/trial
```

### Source data contract

These are simulation choices. The shared design leaves schemas and volumes open.
Use UTF-8 CSV with headers, string IDs, dates as YYYY-MM-DD and local Indian timestamps
without a timezone suffix. Treat money as decimal INR with two fractional digits.

| File | One row represents | Keys and rules |
| --- | --- | --- |
| customers.csv | A synthetic Indian customer | Unique customer_id, example.com email, KYC status, creation and update timestamps |
| accounts.csv | An account open before 2025 | Unique account_id, customer_id links to a verified customer, branch_id links to branches, opening and closing balances cover calendar 2025 |
| transactions.csv | A payment attempt in 2025 | Unique transaction_id, account_id links to accounts, ordered by time within each account |
| branches.csv | A synthetic branch | Unique branch_id, name, city and state |
| loans.csv | A home, auto or personal loan | Unique loan_id, savings account_id, principal, annual rate, term and remaining principal |
| credit_cards.csv | A synthetic credit card | Unique card_id, savings account_id, network, issue and expiry dates, limit, balance and status |

Seed 42 creates 10,000 profiles by default. About 95% are verified. Each verified
customer gets a savings account and roughly one in four also gets a current account.
Pending profiles have no accounts. Each account has ten attempts by default.
Amounts are positive. Add successful credits and subtract successful debits.
Random declines and insufficient funds produce FAILED rows with unchanged balances.
The generator uses integer paise internally. The validator replays the CSV with decimal arithmetic.

For customer-level reports, join transactions to accounts on account_id, then to
customers on customer_id. Aggregate account balances before joining to transaction
detail to avoid counting the same closing balance once per attempt.

### Branches and credit products

Each verified customer uses one randomly assigned branch from 24 branches in 12 cities.
Join loans and cards through accounts to get the customer and branch. Each savings
account independently has a 30% chance of a loan and a 45% chance of a card.
These are snapshots at 31 December 2025. Loan principal declines in equal monthly
shares rounded to whole rupees. Overdue loans miss one payment and closed loans
have zero principal remaining. Rates are descriptive. There is no interest schedule.
Card IDs are synthetic identifiers. No payment credentials are generated.
The CARD channel in transactions represents deposit account spending.
Credit card purchases, loan disbursements and repayments are outside this ledger.

### Silver data quality exercise

Run the quality command again after regenerating the clean files. It validates
the source, then replaces six practice files in `data/quality/dirty/` and an
answer key in `data/quality/issues.csv`. Git ignores both. For custom inputs use
`--source data/raw/trial --output data/quality/trial --transactions-per-account 5`.

Use only the dirty directory as input for the exercise. Keep the answer key and
`data/raw/` separate for checking your work. The strict validator stops on the
first defect, so rejection of the dirty set is expected.

| Table | Deliberate defects | Suggested Silver treatment |
| --- | --- | --- |
| Branches | Missing city | Flag for reference lookup |
| Customers | Missing email, unknown KYC | Flag incomplete profiles |
| Accounts | Unknown branch | Quarantine unmatched keys |
| Loans | Negative principal, unknown account | Check amounts and ownership |
| Credit cards | Over-limit balance, invalid expiry | Flag for review |
| Transactions | Exact duplicate, negative amount, impossible timestamp | Deduplicate and quarantine invalid rows |

The injector selects the first row and every 500th row thereafter in each table,
rotating through that table's rules. Small samples may omit some cases.
The default run produces 298 defects, including 80 extra transaction rows.
The answer key identifies the affected file, one-based data row excluding the header,
record ID, field, original value and injected value. Duplicate entries point to
the extra copy. One defect can cause several downstream validation errors.
A failed payment is valid source data and should remain available for reporting.

## Phase 3 walkthrough

The local PostgreSQL 16 database is named `banking_source`. Its `banking` schema
models the relational source for later extraction. This exercises relational
loading and SQL checks. Oracle-specific features and connectivity remain untested.

Run from the project root with the Phase 2 virtual environment and clean files.
The script uses Postgres.app on this Mac. For another installation, set
`PG_BIN` to the directory containing the PostgreSQL 16 server and client binaries.

```sh
./source_db/local.sh load
./source_db/local.sh check
TEST_SOURCE_DB=1 venv/bin/python -m pytest tests -q
```

1. The [launcher](source_db/local.sh) validates the clean files with the Phase 2
   default of ten attempts per account. It initializes a private instance in
   Git-ignored `data/postgres/` on first use. It uses a local Unix socket and
   macOS user identity. No TCP listener or cloud credentials are needed.
2. The [load](source_db/load.sql) **replaces all rows in the six source tables**
   in one transaction. Use it only for a snapshot refresh. It checks CSV headers,
   loads parents before children and enforces primary keys, foreign keys and
   value constraints. Monetary columns use exact decimals. Keep the separate
   dirty files for Silver.
3. The [SQL check](source_db/check.sql) verifies account ownership, attempt
   counts and balances before commit. It adds successful credits, subtracts
   successful debits and leaves balances unchanged for failed payments.
   Any load or reconciliation error rolls back the refresh.
4. The optional integration tests compare all six row counts to the CSVs and
   test a one-rupee discrepancy inside a transaction that never commits.

### Explore the data

Run `./source_db/local.sh sql` to open psql. Try this query to see how frequently
payment attempts failed on each channel in this simulation.

```sql
SELECT channel, count(*) AS attempts,
       count(*) FILTER (WHERE status = 'FAILED') AS failed,
       round(100.0 * count(*) FILTER (WHERE status = 'FAILED') / count(*), 2) AS failed_pct
FROM banking.transactions
GROUP BY channel
ORDER BY failed_pct DESC;
```

Type `\q` to leave psql. Use `./source_db/local.sh status` to inspect the instance
and `./source_db/local.sh stop` to shut it down. The data persists.
The commands `start`, `check` and `sql` start a stopped instance without refreshing tables.

For Phase 4, export a consistent snapshot locally and reconcile counts before
uploading to S3. A remote Glue job cannot reach this local socket.
