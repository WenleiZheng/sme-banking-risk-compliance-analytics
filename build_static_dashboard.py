from __future__ import annotations

import csv
import html
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
DASHBOARD_PATH = OUTPUT_DIR / "dashboard.html"


def read_csv(name: str) -> list[dict[str, str]]:
    with (OUTPUT_DIR / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value))


def fmt_int(value: object) -> str:
    try:
        return f"{int(float(str(value))):,}"
    except (TypeError, ValueError):
        return "0"


def fmt_money(value: object) -> str:
    try:
        return f"EUR {float(str(value)):,.0f}"
    except (TypeError, ValueError):
        return "EUR 0"


def pct(value: float) -> str:
    return f"{value:.1%}"


def badge(value: str) -> str:
    slug = value.lower().replace(" ", "-").replace("/", "-")
    return f'<span class="badge badge-{esc(slug)}">{esc(value)}</span>'


def table(rows: list[dict[str, str]], columns: list[str], limit: int | None = None) -> str:
    selected = rows[:limit] if limit else rows
    header = "".join(f"<th>{esc(c)}</th>" for c in columns)
    body_rows = []
    for row in selected:
        cells = []
        for col in columns:
            value = row.get(col, "")
            if col in {"investigation_priority", "risk_tier", "alert_type"}:
                cells.append(f"<td>{badge(value)}</td>")
            elif col in {"total_risk_score", "risk_points", "alert_count"}:
                cells.append(f'<td class="numeric">{esc(value)}</td>')
            else:
                cells.append(f"<td>{esc(value)}</td>")
        body_rows.append(f"<tr>{''.join(cells)}</tr>")
    return f"<table><thead><tr>{header}</tr></thead><tbody>{''.join(body_rows)}</tbody></table>"


def horizontal_bars(
    values: dict[str, float],
    title: str,
    subtitle: str,
    value_prefix: str = "",
    limit: int = 8,
) -> str:
    top = sorted(values.items(), key=lambda x: x[1], reverse=True)[:limit]
    max_value = max([v for _, v in top], default=1)
    rows = []
    for label, value in top:
        width = max(5, int(value / max_value * 100))
        rows.append(
            f"""
            <div class="bar-row">
              <div class="bar-label">{esc(label)}</div>
              <div class="bar-track"><div class="bar-fill" style="width:{width}%"></div></div>
              <div class="bar-value">{esc(value_prefix)}{esc(round(value, 1))}</div>
            </div>
            """
        )
    return f"""
    <section class="panel">
      <div class="section-head">
        <div>
          <h2>{esc(title)}</h2>
          <p>{esc(subtitle)}</p>
        </div>
      </div>
      {''.join(rows)}
    </section>
    """


def timeline_chart(alerts: list[dict[str, str]]) -> str:
    counts = Counter(row["transaction_date"] for row in alerts)
    if not counts:
        return ""
    first, last = date.fromisoformat(min(counts)), date.fromisoformat(max(counts))
    # One point per calendar day, so the x-axis is time and days without alerts show as zero.
    days = [str(first + timedelta(days=i)) for i in range((last - first).days + 1)]
    points = [(day, counts[day]) for day in days]

    width = 720
    height = 220
    pad_x = 44
    pad_y = 28
    max_count = max(counts.values())
    usable_w = width - 2 * pad_x
    usable_h = height - 2 * pad_y

    coords = []
    for idx, (_, count) in enumerate(points):
        x = pad_x + (usable_w * idx / max(1, len(points) - 1))
        y = height - pad_y - (usable_h * count / max_count)
        coords.append((x, y, count))

    polyline = " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in coords)
    circles = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4"><title>{day}: {count} alerts</title></circle>'
        for (day, _), (x, y, count) in zip(points, coords)
        if count
    )
    area = f"{pad_x},{height-pad_y} {polyline} {width-pad_x},{height-pad_y}"
    start_label = points[0][0]
    end_label = points[-1][0]

    return f"""
    <section class="panel wide">
      <div class="section-head">
        <div>
          <h2>Alert Timeline</h2>
          <p>Daily volume of generated investigation alerts</p>
        </div>
        <span class="mini-label">{esc(start_label)} to {esc(end_label)}</span>
      </div>
      <svg class="line-chart" viewBox="0 0 {width} {height}" role="img" aria-label="Alert timeline">
        <line x1="{pad_x}" y1="{height-pad_y}" x2="{width-pad_x}" y2="{height-pad_y}" class="axis" />
        <line x1="{pad_x}" y1="{pad_y}" x2="{pad_x}" y2="{height-pad_y}" class="axis" />
        <polygon points="{area}" class="area"></polygon>
        <polyline points="{polyline}" class="line"></polyline>
        {circles}
      </svg>
    </section>
    """


def priority_donut(cases: list[dict[str, str]]) -> str:
    counts = Counter(row["investigation_priority"] for row in cases)
    high = counts.get("High priority", 0)
    medium = counts.get("Medium priority", 0)
    low = counts.get("Low priority", 0)
    total = max(1, high + medium + low)
    high_pct = high / total * 100
    medium_pct = medium / total * 100
    low_pct = low / total * 100
    gradient = (
        f"#dc2626 0 {high_pct:.2f}%, "
        f"#d97706 {high_pct:.2f}% {high_pct + medium_pct:.2f}%, "
        f"#0f766e {high_pct + medium_pct:.2f}% {high_pct + medium_pct + low_pct:.2f}%"
    )
    return f"""
    <section class="panel">
      <div class="section-head">
        <div>
          <h2>Case Priority Mix</h2>
          <p>Customer-level queue after alert aggregation</p>
        </div>
      </div>
      <div class="donut-wrap">
        <div class="donut" style="background: conic-gradient({gradient});">
          <div class="donut-hole"><strong>{len(cases)}</strong><span>cases</span></div>
        </div>
        <div class="legend">
          <div><span class="dot red"></span>High priority <strong>{high}</strong></div>
          <div><span class="dot amber"></span>Medium priority <strong>{medium}</strong></div>
          <div><span class="dot teal"></span>Low priority <strong>{low}</strong></div>
        </div>
      </div>
    </section>
    """


def case_cards(cases: list[dict[str, str]]) -> str:
    cards = []
    for case in cases[:5]:
        score = float(case["total_risk_score"])
        width = min(100, max(8, score / 60 * 100))
        cards.append(
            f"""
            <article class="case-card">
              <div class="case-top">
                <div>
                  <h3>{esc(case["company_name"])}</h3>
                  <span>{esc(case["customer_id"])} - {esc(case["industry"])} - {esc(case["country"])}</span>
                </div>
                {badge(case["investigation_priority"])}
              </div>
              <div class="risk-meter"><div style="width:{width:.0f}%"></div></div>
              <div class="case-meta">
                <span>Score <strong>{esc(case["total_risk_score"])}</strong></span>
                <span>Alerts <strong>{esc(case["alert_count"])}</strong></span>
                <span>{esc(case["alert_types"])}</span>
              </div>
            </article>
            """
        )
    return f"""
    <section class="panel">
      <div class="section-head">
        <div>
          <h2>Investigation Queue</h2>
          <p>Top customers ranked by total risk score</p>
        </div>
      </div>
      <div class="case-list">{''.join(cards)}</div>
    </section>
    """


def risk_matrix(cases: list[dict[str, str]]) -> str:
    priorities = ["High priority", "Medium priority", "Low priority"]
    tiers = ["high", "medium", "low"]
    matrix = {(p, t): 0 for p in priorities for t in tiers}
    for case in cases:
        key = (case["investigation_priority"], case["risk_tier"])
        if key in matrix:
            matrix[key] += 1

    rows = []
    for priority in priorities:
        cells = "".join(f'<td class="matrix-cell">{matrix[(priority, tier)]}</td>' for tier in tiers)
        rows.append(f"<tr><th>{esc(priority)}</th>{cells}</tr>")
    return f"""
    <section class="panel">
      <div class="section-head">
        <div>
          <h2>Priority x Risk Tier</h2>
          <p>How case severity intersects with customer risk tier</p>
        </div>
      </div>
      <table class="matrix">
        <thead><tr><th></th><th>High tier</th><th>Medium tier</th><th>Low tier</th></tr></thead>
        <tbody>{''.join(rows)}</tbody>
      </table>
    </section>
    """


def main() -> None:
    cases = read_csv("investigation_cases.csv")
    alerts = read_csv("risk_alerts.csv")
    summary = read_csv("customer_risk_summary.csv")

    alert_counts = Counter(row["alert_type"] for row in alerts)
    priority_counts = Counter(row["investigation_priority"] for row in cases)
    industry_scores: defaultdict[str, float] = defaultdict(float)
    country_scores: defaultdict[str, float] = defaultdict(float)
    total_outbound = 0.0
    total_transactions = 0

    for row in summary:
        total_outbound += float(row.get("outbound_amount") or 0)
        total_transactions += int(float(row.get("transaction_count") or 0))

    for row in cases:
        score = float(row["total_risk_score"])
        industry_scores[row["industry"]] += score
        country_scores[row["country"]] += score

    customers_with_alert = len({row["customer_id"] for row in alerts})
    alert_rate = customers_with_alert / max(1, len(summary))
    high_or_medium = priority_counts.get("High priority", 0) + priority_counts.get("Medium priority", 0)

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>SME Banking Risk & Compliance Analytics</title>
  <style>
    :root {{
      --bg: #f3f6fa;
      --panel: #ffffff;
      --ink: #172033;
      --muted: #64748b;
      --line: #dbe3ef;
      --navy: #111827;
      --blue: #2563eb;
      --teal: #0f766e;
      --amber: #d97706;
      --red: #dc2626;
      --shadow: 0 12px 28px rgba(15, 23, 42, 0.08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Arial, Helvetica, sans-serif;
      background: var(--bg);
      color: var(--ink);
    }}
    .hero {{
      background: linear-gradient(135deg, #111827 0%, #1e3a5f 58%, #0f766e 100%);
      color: white;
      padding: 28px 34px 26px;
    }}
    .hero-row {{
      display: flex;
      justify-content: space-between;
      gap: 24px;
      align-items: flex-start;
    }}
    .eyebrow {{
      margin: 0 0 8px;
      color: #bfdbfe;
      font-size: 12px;
      text-transform: uppercase;
      font-weight: 700;
      letter-spacing: 0.08em;
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: 30px;
      letter-spacing: 0;
    }}
    .hero p {{
      max-width: 880px;
      margin: 0;
      color: #e2e8f0;
      line-height: 1.45;
      font-size: 14px;
    }}
    .run-tag {{
      flex: 0 0 auto;
      border: 1px solid rgba(255,255,255,0.25);
      border-radius: 8px;
      padding: 10px 12px;
      color: #dbeafe;
      font-size: 12px;
      background: rgba(255,255,255,0.08);
    }}
    main {{
      padding: 22px 34px 40px;
    }}
    .metrics {{
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }}
    .metric, .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
    }}
    .metric {{
      padding: 14px;
      min-height: 108px;
    }}
    .metric-label {{
      color: var(--muted);
      font-size: 12px;
      margin-bottom: 8px;
    }}
    .metric-value {{
      font-size: 26px;
      font-weight: 800;
      line-height: 1.1;
    }}
    .metric-note {{
      color: var(--muted);
      font-size: 12px;
      margin-top: 8px;
    }}
    .layout {{
      display: grid;
      grid-template-columns: minmax(0, 1.25fr) minmax(320px, 0.75fr);
      gap: 16px;
      margin-bottom: 16px;
    }}
    .two-col {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
      margin-bottom: 16px;
    }}
    .panel {{
      padding: 16px;
      overflow: hidden;
    }}
    .wide {{
      min-height: 300px;
    }}
    .section-head {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 12px;
      margin-bottom: 14px;
    }}
    h2 {{
      margin: 0 0 4px;
      font-size: 17px;
      letter-spacing: 0;
    }}
    h3 {{
      margin: 0 0 4px;
      font-size: 14px;
    }}
    .section-head p, .case-card span, .mini-label {{
      margin: 0;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.35;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
    }}
    th, td {{
      border-bottom: 1px solid var(--line);
      padding: 8px 7px;
      text-align: left;
      vertical-align: top;
    }}
    th {{
      background: #f1f5f9;
      color: #334155;
      font-weight: 700;
    }}
    .numeric {{
      text-align: right;
      font-variant-numeric: tabular-nums;
    }}
    .bar-row {{
      display: grid;
      grid-template-columns: 180px 1fr 58px;
      gap: 9px;
      align-items: center;
      margin: 10px 0;
      font-size: 12px;
    }}
    .bar-track {{
      height: 13px;
      background: #e5eaf2;
      border-radius: 999px;
      overflow: hidden;
    }}
    .bar-fill {{
      height: 100%;
      background: linear-gradient(90deg, var(--blue), var(--teal));
      border-radius: 999px;
    }}
    .bar-value {{
      color: var(--muted);
      text-align: right;
      font-variant-numeric: tabular-nums;
    }}
    .line-chart {{
      display: block;
      width: 100%;
      height: 238px;
    }}
    .axis {{
      stroke: #cbd5e1;
      stroke-width: 1;
    }}
    .area {{
      fill: rgba(37, 99, 235, 0.12);
    }}
    .line {{
      fill: none;
      stroke: var(--blue);
      stroke-width: 3;
      stroke-linejoin: round;
      stroke-linecap: round;
    }}
    circle {{
      fill: white;
      stroke: var(--blue);
      stroke-width: 2;
    }}
    .donut-wrap {{
      display: grid;
      grid-template-columns: 150px 1fr;
      gap: 18px;
      align-items: center;
    }}
    .donut {{
      width: 140px;
      height: 140px;
      border-radius: 50%;
      display: grid;
      place-items: center;
    }}
    .donut-hole {{
      width: 82px;
      height: 82px;
      background: white;
      border-radius: 50%;
      display: grid;
      place-items: center;
      align-content: center;
      box-shadow: inset 0 0 0 1px var(--line);
    }}
    .donut-hole strong {{
      font-size: 22px;
    }}
    .donut-hole span {{
      font-size: 11px;
      color: var(--muted);
    }}
    .legend div {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin: 9px 0;
      color: #334155;
      font-size: 13px;
    }}
    .dot {{
      width: 9px;
      height: 9px;
      border-radius: 50%;
      display: inline-block;
      margin-right: 7px;
    }}
    .red {{ background: var(--red); }}
    .amber {{ background: var(--amber); }}
    .teal {{ background: var(--teal); }}
    .case-list {{
      display: grid;
      gap: 10px;
    }}
    .case-card {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
      background: #fbfdff;
    }}
    .case-top {{
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: flex-start;
    }}
    .risk-meter {{
      height: 8px;
      border-radius: 999px;
      background: #e5eaf2;
      overflow: hidden;
      margin: 10px 0;
    }}
    .risk-meter div {{
      height: 100%;
      background: linear-gradient(90deg, var(--amber), var(--red));
      border-radius: 999px;
    }}
    .case-meta {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      font-size: 12px;
      color: var(--muted);
    }}
    .badge {{
      display: inline-flex;
      align-items: center;
      border-radius: 999px;
      padding: 3px 8px;
      font-size: 11px;
      font-weight: 700;
      white-space: nowrap;
      background: #e2e8f0;
      color: #334155;
    }}
    .badge-high-priority, .badge-high {{
      background: #fee2e2;
      color: #991b1b;
    }}
    .badge-medium-priority, .badge-medium {{
      background: #fef3c7;
      color: #92400e;
    }}
    .badge-low-priority, .badge-low {{
      background: #dcfce7;
      color: #166534;
    }}
    .badge-amount_outlier {{
      background: #dbeafe;
      color: #1d4ed8;
    }}
    .badge-frequency_spike {{
      background: #ede9fe;
      color: #6d28d9;
    }}
    .badge-counterparty_concentration {{
      background: #ccfbf1;
      color: #0f766e;
    }}
    .badge-repeated_failed_payments {{
      background: #fef3c7;
      color: #92400e;
    }}
    .badge-dormant_to_active {{
      background: #fee2e2;
      color: #991b1b;
    }}
    .matrix th, .matrix td {{
      text-align: center;
    }}
    .matrix th:first-child {{
      text-align: left;
    }}
    .matrix-cell {{
      font-size: 20px;
      font-weight: 800;
      color: var(--navy);
    }}
    .full {{
      margin-top: 16px;
    }}
    @media (max-width: 1100px) {{
      .metrics {{
        grid-template-columns: repeat(3, minmax(0, 1fr));
      }}
      .layout, .two-col {{
        grid-template-columns: 1fr;
      }}
    }}
    @media (max-width: 720px) {{
      .metrics {{
        grid-template-columns: 1fr;
      }}
      main, .hero {{
        padding-left: 16px;
        padding-right: 16px;
      }}
      .hero-row, .donut-wrap {{
        display: block;
      }}
      .run-tag {{
        margin-top: 14px;
      }}
      .bar-row {{
        grid-template-columns: 1fr;
      }}
    }}
  </style>
</head>
<body>
  <header class="hero">
    <div class="hero-row">
      <div>
        <div class="eyebrow">Risk & Compliance Analytics Cockpit</div>
        <h1>SME Banking Investigation Dashboard</h1>
        <p>Rule alerts on synthetic SME transactions, aggregated into a review queue.</p>
      </div>
      <div class="run-tag">Synthetic data only<br>Not affiliated with any company</div>
    </div>
  </header>
  <main>
    <div class="metrics">
      <div class="metric"><div class="metric-label">SME customers</div><div class="metric-value">{fmt_int(len(summary))}</div><div class="metric-note">Synthetic portfolio</div></div>
      <div class="metric"><div class="metric-label">Transactions analyzed</div><div class="metric-value">{fmt_int(total_transactions)}</div><div class="metric-note">Customer/account/payment level</div></div>
      <div class="metric"><div class="metric-label">Outbound volume</div><div class="metric-value">{fmt_money(total_outbound)}</div><div class="metric-note">Completed outbound payments</div></div>
      <div class="metric"><div class="metric-label">Alerts generated</div><div class="metric-value">{fmt_int(len(alerts))}</div><div class="metric-note">5 rule families</div></div>
      <div class="metric"><div class="metric-label">Customers with alerts</div><div class="metric-value">{fmt_int(customers_with_alert)}</div><div class="metric-note">{pct(alert_rate)} of portfolio</div></div>
      <div class="metric"><div class="metric-label">Medium+ cases</div><div class="metric-value">{fmt_int(high_or_medium)}</div><div class="metric-note">Prioritized queue</div></div>
    </div>

    <div class="layout">
      {timeline_chart(alerts)}
      {case_cards(cases)}
    </div>

    <div class="two-col">
      {priority_donut(cases)}
      {risk_matrix(cases)}
    </div>

    <div class="two-col">
      {horizontal_bars(dict(alert_counts), "Alert Type Distribution", "Which investigation rules are firing most often")}
      {horizontal_bars(dict(industry_scores), "Risk Score by Industry", "Aggregated customer case scores by sector")}
    </div>

    <div class="two-col">
      {horizontal_bars(dict(country_scores), "Risk Score by Country", "Geographic segmentation for review planning")}
      <section class="panel">
        <div class="section-head">
          <div>
            <h2>Indicator Logic</h2>
            <p>Rules are transparent so risk users can challenge thresholds</p>
          </div>
        </div>
        <table>
          <tbody>
            <tr><th>Amount outlier</th><td>At least 3 std above earlier outbound payments and at least EUR 10k</td></tr>
            <tr><th>Frequency spike</th><td>At least 12 transactions in a day and 4x the previous 30-day average</td></tr>
            <tr><th>Counterparty concentration</th><td>At least 55% of 60-day outbound volume (min EUR 15k) to one beneficiary</td></tr>
            <tr><th>Failed payments</th><td>At least 6 failures in 7 calendar days</td></tr>
            <tr><th>Dormant-to-active</th><td>Meaningful activity after at least 30 inactive days</td></tr>
          </tbody>
        </table>
      </section>
    </div>

    <section class="panel full">
      <div class="section-head">
        <div>
          <h2>Prioritized Investigation Cases</h2>
          <p>Customer-level aggregation of alerts, scores, business profile, and review priority</p>
        </div>
      </div>
      {table(cases, ["customer_id", "company_name", "industry", "country", "risk_tier", "alert_count", "total_risk_score", "alert_types", "investigation_priority"])}
    </section>

    <section class="panel full">
      <div class="section-head">
        <div>
          <h2>Alert Details</h2>
          <p>Transaction-level or customer-level explanation that supports analyst review</p>
        </div>
      </div>
      {table(alerts, ["customer_id", "transaction_date", "alert_type", "risk_points", "alert_reason", "alert_details"], limit=45)}
    </section>
  </main>
</body>
</html>"""

    DASHBOARD_PATH.write_text(html_doc, encoding="utf-8")
    print(f"Dashboard written to: {DASHBOARD_PATH}")


if __name__ == "__main__":
    main()
