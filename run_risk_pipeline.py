from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "qonto_risk_demo.db"
SQL_PATH = BASE_DIR / "risk_queries.sql"
OUTPUT_DIR = BASE_DIR / "outputs"


ALERT_QUERIES = {
    "amount_outlier": """
        SELECT customer_id, transaction_date, alert_type, risk_points,
               'High-value transaction outlier' AS alert_reason,
               'transaction_id=' || transaction_id || '; amount_eur=' || amount_eur || '; z_score=' || z_score AS alert_details
        FROM amount_outlier_alerts
    """,
    "frequency_spike": """
        SELECT customer_id, transaction_date, alert_type, risk_points,
               'Sudden spike in daily transaction frequency' AS alert_reason,
               'tx_count=' || tx_count || '; rolling_avg_tx_count=' || rolling_avg_tx_count || '; outbound_amount=' || outbound_amount AS alert_details
        FROM frequency_spike_alerts
    """,
    "counterparty_concentration": """
        SELECT customer_id, transaction_date, alert_type, risk_points,
               'High concentration of outbound funds to one counterparty' AS alert_reason,
               'counterparty_id=' || counterparty_id || '; concentration_ratio=' || concentration_ratio || '; amount=' || amount_to_counterparty AS alert_details
        FROM counterparty_concentration_alerts
    """,
    "repeated_failed_payments": """
        SELECT customer_id, transaction_date, alert_type, risk_points,
               'Repeated failed payments over a short period' AS alert_reason,
               'failed_count_7d=' || failed_count_7d || '; failed_amount_7d=' || failed_amount_7d AS alert_details
        FROM repeated_failed_payment_alerts
    """,
    "dormant_to_active": """
        SELECT customer_id, transaction_date, alert_type, risk_points,
               'Dormant account became active with meaningful volume' AS alert_reason,
               'inactive_days=' || inactive_days || '; tx_count=' || tx_count || '; outbound_amount=' || outbound_amount AS alert_details
        FROM dormant_to_active_alerts
    """,
}


def write_csv(path: Path, rows: list[sqlite3.Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows([dict(r) for r in rows])


def run_rules(conn: sqlite3.Connection) -> None:
    """Create the rule views, the alert table and the investigation queue."""
    conn.row_factory = sqlite3.Row
    conn.executescript(SQL_PATH.read_text(encoding="utf-8"))

    alert_rows: list[sqlite3.Row] = []
    for query in ALERT_QUERIES.values():
        alert_rows.extend(conn.execute(query).fetchall())

    conn.execute("DROP TABLE IF EXISTS risk_alerts")
    conn.execute(
        """
        CREATE TABLE risk_alerts (
            customer_id TEXT,
            transaction_date DATE,
            alert_type TEXT,
            risk_points INTEGER,
            alert_reason TEXT,
            alert_details TEXT
        )
        """
    )
    conn.executemany(
        "INSERT INTO risk_alerts VALUES (?, ?, ?, ?, ?, ?)",
        [tuple(row) for row in alert_rows],
    )

    conn.execute("DROP TABLE IF EXISTS investigation_cases")
    conn.execute(
        """
        CREATE TABLE investigation_cases AS
        WITH rules_hit AS (
            -- A rule counts once per customer, however many days it fired.
            SELECT customer_id, alert_type, MAX(risk_points) AS risk_points,
                   COUNT(*) AS alerts,
                   MIN(transaction_date) AS first_date, MAX(transaction_date) AS last_date
            FROM risk_alerts
            GROUP BY customer_id, alert_type
        )
        SELECT
            c.customer_id,
            c.company_name,
            c.industry,
            c.country,
            c.risk_tier,
            SUM(a.alerts) AS alert_count,
            SUM(a.risk_points) AS total_risk_score,
            GROUP_CONCAT(a.alert_type) AS alert_types,
            MIN(a.first_date) AS first_alert_date,
            MAX(a.last_date) AS last_alert_date,
            CASE
                WHEN SUM(a.risk_points) >= 60 THEN 'High priority'
                WHEN SUM(a.risk_points) >= 35 THEN 'Medium priority'
                ELSE 'Low priority'
            END AS investigation_priority
        FROM customers c
        JOIN rules_hit a ON c.customer_id = a.customer_id
        GROUP BY c.customer_id, c.company_name, c.industry, c.country, c.risk_tier
        ORDER BY total_risk_score DESC, alert_count DESC, c.customer_id
        """
    )

    conn.commit()


def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError("Database not found. Run generate_data.py first.")

    conn = sqlite3.connect(DB_PATH)
    run_rules(conn)

    summary_rows = conn.execute(
        """
        SELECT
            c.customer_id,
            c.company_name,
            c.industry,
            c.country,
            c.risk_tier,
            COUNT(t.transaction_id) AS transaction_count,
            ROUND(SUM(CASE WHEN t.direction = 'outbound' AND t.status = 'completed' THEN t.amount_eur ELSE 0 END), 2) AS outbound_amount,
            COALESCE(ic.alert_count, 0) AS alert_count,
            COALESCE(ic.total_risk_score, 0) AS total_risk_score,
            COALESCE(ic.investigation_priority, 'No alert') AS investigation_priority
        FROM customers c
        LEFT JOIN transactions t ON c.customer_id = t.customer_id
        LEFT JOIN investigation_cases ic ON c.customer_id = ic.customer_id
        GROUP BY c.customer_id
        ORDER BY total_risk_score DESC, outbound_amount DESC, c.customer_id
        """
    ).fetchall()

    alert_rows = conn.execute(
        "SELECT * FROM risk_alerts ORDER BY customer_id, transaction_date, alert_type, alert_details"
    ).fetchall()
    case_rows = conn.execute("SELECT * FROM investigation_cases").fetchall()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    write_csv(OUTPUT_DIR / "customer_risk_summary.csv", summary_rows)
    write_csv(OUTPUT_DIR / "risk_alerts.csv", alert_rows)
    write_csv(OUTPUT_DIR / "investigation_cases.csv", case_rows)

    print(f"Alerts generated: {len(alert_rows)}")
    print(f"Investigation cases: {len(case_rows)}")
    print(f"Outputs written to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()

