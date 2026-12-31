import re

import build_static_dashboard as dash


def test_timeline_spaces_points_by_date():
    alerts = [{"transaction_date": d} for d in ("2025-01-01", "2025-01-02", "2025-01-11")]
    xs = [float(x) for x in re.findall(r'<circle cx="([\d.]+)"', dash.timeline_chart(alerts))]
    assert len(xs) == 3
    assert abs((xs[2] - xs[1]) - 9 * (xs[1] - xs[0])) < 1


def test_dashboard_lists_every_case(tmp_path, monkeypatch):
    case = {"company_name": "SME", "industry": "Retail", "country": "FR", "risk_tier": "low", "alert_count": "1",
            "total_risk_score": "15", "alert_types": "amount_outlier", "investigation_priority": "Low priority"}
    rows = {"investigation_cases.csv": [{**case, "customer_id": f"C{i:04d}"} for i in range(25)],
            "risk_alerts.csv": [], "customer_risk_summary.csv": []}
    monkeypatch.setattr(dash, "read_csv", rows.__getitem__)
    monkeypatch.setattr(dash, "DASHBOARD_PATH", tmp_path / "dashboard.html")
    dash.main()
    assert "C0024" in (tmp_path / "dashboard.html").read_text()
