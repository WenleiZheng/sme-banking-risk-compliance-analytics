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

CREATE VIEW amount_outlier_alerts AS
WITH customer_stats AS (
    SELECT
        customer_id,
        AVG(amount_eur) AS avg_amount,
        AVG(amount_eur * amount_eur) - AVG(amount_eur) * AVG(amount_eur) AS variance_amount
    FROM completed_transactions
    WHERE direction = 'outbound'
    GROUP BY customer_id
),
scored AS (
    SELECT
        t.transaction_id,
        t.customer_id,
        t.transaction_date,
        t.counterparty_id,
        t.amount_eur,
        s.avg_amount,
        sqrt(CASE WHEN s.variance_amount < 1 THEN 1 ELSE s.variance_amount END) AS std_amount
    FROM completed_transactions t
    JOIN customer_stats s ON t.customer_id = s.customer_id
    WHERE t.direction = 'outbound'
)
SELECT
    transaction_id,
    customer_id,
    transaction_date,
    counterparty_id,
    amount_eur,
    ROUND((amount_eur - avg_amount) / std_amount, 2) AS z_score,
    'amount_outlier' AS alert_type,
    25 AS risk_points
FROM scored
WHERE amount_eur >= avg_amount + 3 * std_amount
  AND amount_eur >= 10000;

CREATE VIEW frequency_spike_alerts AS
WITH daily_with_baseline AS (
    SELECT
        customer_id,
        transaction_date,
        tx_count,
        outbound_amount,
        AVG(tx_count) OVER (
            PARTITION BY customer_id
            ORDER BY transaction_date
            ROWS BETWEEN 30 PRECEDING AND 1 PRECEDING
        ) AS rolling_avg_tx_count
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
WHERE rolling_avg_tx_count IS NOT NULL
  AND tx_count >= rolling_avg_tx_count * 4
  AND tx_count >= 12;

CREATE VIEW counterparty_concentration_alerts AS
WITH outbound_by_counterparty AS (
    SELECT
        customer_id,
        counterparty_id,
        SUM(amount_eur) AS amount_to_counterparty
    FROM completed_transactions
    WHERE direction = 'outbound'
      AND transaction_date >= '2025-03-01'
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
    b.counterparty_id,
    ROUND(b.amount_to_counterparty, 2) AS amount_to_counterparty,
    ROUND(c.total_outbound, 2) AS total_outbound,
    ROUND(b.amount_to_counterparty * 1.0 / c.total_outbound, 3) AS concentration_ratio,
    'counterparty_concentration' AS alert_type,
    20 AS risk_points
FROM outbound_by_counterparty b
JOIN customer_outbound c ON b.customer_id = c.customer_id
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
        SUM(failed_count) OVER (
            PARTITION BY customer_id
            ORDER BY transaction_date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS failed_count_7d,
        SUM(failed_amount) OVER (
            PARTITION BY customer_id
            ORDER BY transaction_date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS failed_amount_7d
    FROM failed_daily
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
WHERE previous_active_date IS NOT NULL
  AND julianday(transaction_date) - julianday(previous_active_date) >= 30
  AND (tx_count >= 6 OR outbound_amount >= 12000);

