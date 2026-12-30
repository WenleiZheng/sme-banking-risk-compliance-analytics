import generate_data
import run_risk_pipeline


def empty_db():
    conn = generate_data.reset_database(":memory:")
    conn.execute("INSERT INTO customers VALUES ('C1','SME','Retail','FR','low','2024-01-01')")
    conn.execute("INSERT INTO counterparties VALUES ('CP1','X','FR','supplier')")
    return conn


def add(conn, day, amount=100.0, status="completed", times=1):
    for _ in range(times):
        n = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        conn.execute(
            "INSERT INTO transactions VALUES (?,'A1','C1','CP1',?,'card_payment','web',?,"
            "'outbound',?)",
            (f"T{n}", day, amount, status),
        )


def alerts(conn, kind):
    run_risk_pipeline.run_rules(conn)
    return conn.execute(
        "SELECT transaction_date FROM risk_alerts WHERE alert_type = ?", (kind,)
    ).fetchall()


def test_failed_payments_window_is_calendar_days():
    conn = empty_db()
    for month in range(1, 7):  # six failures, a month apart
        add(conn, f"2025-0{month}-01", status="failed")
    assert alerts(conn, "repeated_failed_payments") == []


def test_amount_outlier_uses_only_earlier_payments():
    conn = empty_db()
    add(conn, "2025-01-01", 20_000)  # no history yet, so it cannot be judged
    for day in range(2, 8):
        add(conn, f"2025-01-{day:02d}", 100)
    assert alerts(conn, "amount_outlier") == []

    conn = empty_db()
    for day in range(2, 8):
        add(conn, f"2025-01-{day:02d}", 100)
    add(conn, "2025-02-01", 20_000)
    add(conn, "2025-03-01", 90_000)  # later payments must not change the earlier alert
    assert [r[0] for r in alerts(conn, "amount_outlier")] == ["2025-02-01", "2025-03-01"]


def test_dormant_needs_a_30_day_gap():
    conn = empty_db()
    add(conn, "2025-01-01")
    add(conn, "2025-01-20", times=6)
    add(conn, "2025-03-15", times=6)
    assert [r[0] for r in alerts(conn, "dormant_to_active")] == ["2025-03-15"]


def test_a_rule_scores_once_per_customer():
    conn = empty_db()
    add(conn, "2025-01-01", status="failed", times=6)
    add(conn, "2025-01-02", status="failed")
    assert len(alerts(conn, "repeated_failed_payments")) == 2
    assert conn.execute("SELECT total_risk_score FROM investigation_cases").fetchone()[0] == 15


def test_generator_is_deterministic():
    query = "SELECT COUNT(*), SUM(amount_eur) FROM transactions"
    first = tuple(generate_data.build(":memory:", 1).execute(query).fetchone())
    assert first == tuple(generate_data.build(":memory:", 1).execute(query).fetchone())
