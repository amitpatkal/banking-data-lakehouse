SET search_path = banking;
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM accounts) OR EXISTS (
        SELECT FROM accounts a JOIN customers c USING (customer_id)
        WHERE c.kyc_status <> 'VERIFIED'
    ) THEN
        RAISE EXCEPTION 'Missing accounts or unverified owner';
    END IF;

    IF EXISTS (
        WITH ledger AS (
            SELECT account_id, balance_after,
                sum(CASE WHEN status = 'FAILED' THEN 0
                         WHEN transaction_type = 'DEBIT' THEN -amount ELSE amount END)
                    OVER history AS net,
                count(*) OVER history AS attempt
            FROM transactions
            WINDOW history AS (PARTITION BY account_id ORDER BY transaction_at, transaction_id
                               ROWS UNBOUNDED PRECEDING)
        )
        SELECT FROM accounts a LEFT JOIN ledger l USING (account_id)
        GROUP BY a.account_id
        HAVING count(l.attempt) <> 10
            OR bool_or(a.opening_balance + l.net <> l.balance_after)
            OR max(l.balance_after) FILTER (WHERE attempt = 10) <> a.closing_balance
    ) THEN
        RAISE EXCEPTION 'Transaction count, running balance or closing balance mismatch';
    END IF;
END $$;

SELECT (SELECT count(*) FROM branches) AS branches,
       (SELECT count(*) FROM customers) AS customers,
       (SELECT count(*) FROM accounts) AS accounts,
       (SELECT count(*) FROM loans) AS loans,
       (SELECT count(*) FROM credit_cards) AS cards,
       count(*) AS transactions,
       count(*) FILTER (WHERE status = 'FAILED') AS failed
FROM transactions;
