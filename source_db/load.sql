-- Run via local.sh load (one transaction including reconciliation).
CREATE SCHEMA IF NOT EXISTS banking;
SET search_path = banking;

CREATE TABLE IF NOT EXISTS branches (
    branch_id text PRIMARY KEY,
    branch_name text NOT NULL,
    city text NOT NULL,
    state text NOT NULL
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id text PRIMARY KEY,
    customer_name text NOT NULL,
    date_of_birth date NOT NULL,
    city text NOT NULL,
    email text NOT NULL,
    kyc_status text NOT NULL CHECK (kyc_status IN ('VERIFIED', 'PENDING')),
    created_at timestamp NOT NULL,
    updated_at timestamp NOT NULL CHECK (updated_at >= created_at)
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id text PRIMARY KEY,
    customer_id text NOT NULL REFERENCES customers,
    account_type text NOT NULL CHECK (account_type IN ('SAVINGS', 'CURRENT')),
    opened_at timestamp NOT NULL,
    currency text NOT NULL CHECK (currency = 'INR'),
    opening_balance numeric(18,2) NOT NULL CHECK (opening_balance >= 0),
    closing_balance numeric(18,2) NOT NULL CHECK (closing_balance >= 0),
    branch_id text NOT NULL REFERENCES branches
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id text PRIMARY KEY,
    account_id text NOT NULL REFERENCES accounts,
    transaction_at timestamp NOT NULL,
    transaction_type text NOT NULL CHECK (transaction_type IN ('CREDIT', 'DEBIT')),
    channel text NOT NULL CHECK (channel IN ('ATM', 'CARD', 'UPI', 'NEFT')),
    amount numeric(18,2) NOT NULL CHECK (amount > 0),
    status text NOT NULL CHECK (status IN ('SUCCESS', 'FAILED')),
    balance_after numeric(18,2) NOT NULL CHECK (balance_after >= 0)
);

CREATE TABLE IF NOT EXISTS loans (
    loan_id text PRIMARY KEY,
    account_id text NOT NULL REFERENCES accounts,
    loan_type text NOT NULL CHECK (loan_type IN ('HOME', 'AUTO', 'PERSONAL')),
    disbursed_on date NOT NULL,
    principal numeric(18,2) NOT NULL CHECK (principal > 0),
    annual_rate_pct numeric(6,2) NOT NULL CHECK (annual_rate_pct > 0),
    term_months integer NOT NULL CHECK (term_months > 0),
    outstanding_principal numeric(18,2) NOT NULL CHECK (outstanding_principal BETWEEN 0 AND principal),
    status text NOT NULL CHECK (status IN ('ACTIVE', 'OVERDUE', 'CLOSED')),
    CHECK ((status = 'CLOSED') = (outstanding_principal = 0))
);

CREATE TABLE IF NOT EXISTS credit_cards (
    card_id text PRIMARY KEY,
    account_id text NOT NULL REFERENCES accounts,
    network text NOT NULL,
    issued_on date NOT NULL,
    expires_on date NOT NULL CHECK (expires_on > issued_on),
    credit_limit numeric(18,2) NOT NULL CHECK (credit_limit > 0),
    outstanding_balance numeric(18,2) NOT NULL CHECK (outstanding_balance BETWEEN 0 AND credit_limit),
    status text NOT NULL CHECK (status IN ('ACTIVE', 'BLOCKED', 'CLOSED'))
);

TRUNCATE branches, customers, accounts, transactions, loans, credit_cards;
\copy branches FROM 'data/raw/branches.csv' WITH (FORMAT csv, HEADER MATCH)
\copy customers FROM 'data/raw/customers.csv' WITH (FORMAT csv, HEADER MATCH)
\copy accounts FROM 'data/raw/accounts.csv' WITH (FORMAT csv, HEADER MATCH)
\copy transactions FROM 'data/raw/transactions.csv' WITH (FORMAT csv, HEADER MATCH)
\copy loans FROM 'data/raw/loans.csv' WITH (FORMAT csv, HEADER MATCH)
\copy credit_cards FROM 'data/raw/credit_cards.csv' WITH (FORMAT csv, HEADER MATCH)

CREATE INDEX IF NOT EXISTS accounts_customer ON accounts(customer_id);
CREATE INDEX IF NOT EXISTS transactions_history ON transactions(account_id, transaction_at, transaction_id);
CREATE INDEX IF NOT EXISTS loans_account ON loans(account_id);
CREATE INDEX IF NOT EXISTS cards_account ON credit_cards(account_id);
\ir check.sql
