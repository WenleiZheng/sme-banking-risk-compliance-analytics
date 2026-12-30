DROP VIEW IF EXISTS completed_transactions;
DROP VIEW IF EXISTS customer_daily_activity;
DROP VIEW IF EXISTS amount_outlier_alerts;
DROP VIEW IF EXISTS frequency_spike_alerts;
DROP VIEW IF EXISTS counterparty_concentration_alerts;
DROP VIEW IF EXISTS repeated_failed_payment_alerts;
DROP VIEW IF EXISTS dormant_to_active_alerts;

CREATE VIEW completed_transactions AS
SELECT
    t.*,
    c.industry,
    c.country,
    c.risk_tier,
    cp.counterparty_country,
    cp.counterparty_type
FROM transactions t
JOIN customers c ON t.customer_id = c.customer_id
JOIN counterparties cp ON t.counterparty_id = cp.counterparty_id
WHERE t.status = 'completed';

CREATE VIEW customer_daily_activity AS
SELECT
    customer_id,
    transaction_date,
    COUNT(*) AS tx_count,
    SUM(CASE WHEN direction = 'outbound' THEN amount_eur ELSE 0 END) AS outbound_amount,
    SUM(amount_eur) AS total_amount
FROM completed_transactions
GROUP BY customer_id, transaction_date;

-- Every rule is point-in-time: a row dated D only uses data dated D or earlier.

CREATE VIEW amount_outlier_alerts AS
WITH scored AS (
    SELECT
        transaction_id,
        customer_id,
        transaction_date,
        counterparty_id,
        amount_eur,
        COUNT(*) OVER prior AS prior_count,
        AVG(amount_eur) OVER prior AS avg_amount,
        AVG(amount_eur * amount_eur) OVER prior AS avg_square
    FROM completed_transactions
    WHERE direction = 'outbound'
    -- Baseline: this customer's outbound payments on earlier days only.
    WINDOW prior AS (
        PARTITION BY customer_id
        ORDER BY julianday(transaction_date)
        RANGE BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
    )
)
SELECT
    transaction_id,
    customer_id,
    transaction_date,
    counterparty_id,
    amount_eur,
    ROUND((amount_eur - avg_amount) / sqrt(max(avg_square - avg_amount * avg_amount, 1)), 2)
        AS z_score,
    'amount_outlier' AS alert_type,
    25 AS risk_points
FROM scored
WHERE prior_count >= 5
  AND amount_eur >= avg_amount + 3 * sqrt(max(avg_square - avg_amount * avg_amount, 1))
  AND amount_eur >= 10000;

CREATE VIEW frequency_spike_alerts AS
WITH daily_with_baseline AS (
    SELECT
        customer_id,
        transaction_date,
        tx_count,
        outbound_amount,
        -- Average over the previous 30 calendar days, days without activity included.
        COALESCE(SUM(tx_count) OVER (
            PARTITION BY customer_id
            ORDER BY julianday(transaction_date)
            RANGE BETWEEN 30 PRECEDING AND 1 PRECEDING
        ), 0) / 30.0 AS rolling_avg_tx_count
    FROM customer_daily_activity
)
SELECT
    customer_id,
    transaction_date,
    tx_count,
    ROUND(rolling_avg_tx_count, 2) AS rolling_avg_tx_count,
    outbound_amount,
    'frequency_spike' AS alert_type,
    20 AS risk_points
FROM daily_with_baseline
WHERE julianday(transaction_date) >=
          (SELECT julianday(MIN(transaction_date)) + 30 FROM transactions)
  AND tx_count >= rolling_avg_tx_count * 4
  AND tx_count >= 12;

CREATE VIEW counterparty_concentration_alerts AS
WITH as_of AS (
    SELECT MAX(transaction_date) AS as_of_date FROM transactions
),
outbound_by_counterparty AS (
    SELECT
        customer_id,
        counterparty_id,
        SUM(amount_eur) AS amount_to_counterparty
    FROM completed_transactions, as_of
    WHERE direction = 'outbound'
      AND julianday(transaction_date) > julianday(as_of_date) - 60
    GROUP BY customer_id, counterparty_id
),
customer_outbound AS (
    SELECT
        customer_id,
        SUM(amount_to_counterparty) AS total_outbound
    FROM outbound_by_counterparty
    GROUP BY customer_id
)
SELECT
    b.customer_id,
    as_of.as_of_date AS transaction_date,
    b.counterparty_id,
    ROUND(b.amount_to_counterparty, 2) AS amount_to_counterparty,
    ROUND(c.total_outbound, 2) AS total_outbound,
    ROUND(b.amount_to_counterparty * 1.0 / c.total_outbound, 3) AS concentration_ratio,
    'counterparty_concentration' AS alert_type,
    20 AS risk_points
FROM outbound_by_counterparty b
JOIN customer_outbound c ON b.customer_id = c.customer_id
CROSS JOIN as_of
WHERE c.total_outbound >= 15000
  AND b.amount_to_counterparty * 1.0 / c.total_outbound >= 0.55;

CREATE VIEW repeated_failed_payment_alerts AS
WITH failed_daily AS (
    SELECT
        customer_id,
        transaction_date,
        COUNT(*) AS failed_count,
        SUM(amount_eur) AS failed_amount
    FROM transactions
    WHERE status = 'failed'
    GROUP BY customer_id, transaction_date
),
rolling_failed AS (
    SELECT
        customer_id,
        transaction_date,
        SUM(failed_count) OVER last_7_days AS failed_count_7d,
        SUM(failed_amount) OVER last_7_days AS failed_amount_7d
    FROM failed_daily
    WINDOW last_7_days AS (
        PARTITION BY customer_id
        ORDER BY julianday(transaction_date)
        RANGE BETWEEN 6 PRECEDING AND CURRENT ROW
    )
)
SELECT
    customer_id,
    transaction_date,
    failed_count_7d,
    ROUND(failed_amount_7d, 2) AS failed_amount_7d,
    'repeated_failed_payments' AS alert_type,
    15 AS risk_points
FROM rolling_failed
WHERE failed_count_7d >= 6;

CREATE VIEW dormant_to_active_alerts AS
WITH daily AS (
    SELECT
        customer_id,
        transaction_date,
        tx_count,
        outbound_amount,
        LAG(transaction_date) OVER (
            PARTITION BY customer_id
            ORDER BY transaction_date
        ) AS previous_active_date
    FROM customer_daily_activity
)
SELECT
    customer_id,
    transaction_date,
    previous_active_date,
    CAST(julianday(transaction_date) - julianday(previous_active_date) AS INTEGER) AS inactive_days,
    tx_count,
    ROUND(outbound_amount, 2) AS outbound_amount,
    'dormant_to_active' AS alert_type,
    20 AS risk_points
FROM daily
WHERE julianday(transaction_date) - julianday(previous_active_date) >= 30
  AND (tx_count >= 6 OR outbound_amount >= 12000);
