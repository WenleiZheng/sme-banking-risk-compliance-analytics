# Interview Guide

## 30-Second Pitch

I built a synthetic SME banking risk analytics project to reproduce how a compliance analytics team could prioritize suspicious cases. The project generates customer, account, counterparty, and transaction data, stores them in SQLite, then uses SQL and Python to create risk indicators such as amount outliers, frequency spikes, counterparty concentration, repeated failed payments, and dormant-to-active account changes. The final outputs are investigation cases, alert details, and a small dashboard for non-technical risk users.

## Why This Business Case

Qonto serves SMEs, so compliance teams need to monitor transaction behavior across many customer profiles, industries, payment channels, and counterparties. A practical analytics workflow should help analysts answer:

- Which customers need enhanced review?
- What behavior triggered the case?
- Which threshold or rule was used?
- Is the output understandable enough for a risk analyst to act on?

## What I Built

1. Synthetic SME banking dataset:
   - customers, accounts, counterparties, transactions
   - industries, countries, payment channels, risk tiers
   - deliberately injected suspicious scenarios

2. SQL risk indicators:
   - joins across customer, account, transaction, and counterparty data
   - CTEs for intermediate extracts
   - window functions for rolling baselines and dormant-account detection
   - reusable views for each alert type

3. Investigation outputs:
   - transaction-level alerts
   - customer-level risk scores
   - case priority labels
   - dashboard and documentation for interpretation

## Indicator Logic

| Indicator | Why It Matters | Implementation |
|---|---|---|
| High-value outlier | Unusually large outbound payment may require review | Compare transaction amount with customer-level mean and standard deviation |
| Frequency spike | Sudden activity increase may indicate unusual behavior | Compare daily transaction count with rolling baseline |
| Counterparty concentration | High concentration to one beneficiary can indicate unusual fund flow | Calculate share of outbound funds sent to one counterparty |
| Repeated failed payments | Repeated failures may signal operational or suspicious payment behavior | Count failed payments in a short rolling window |
| Dormant-to-active | Dormant accounts becoming active can merit review | Detect meaningful activity after a long inactive period |

## SQL Points To Mention

- I used joins to combine customer, transaction, and counterparty context.
- I used CTEs to keep the logic readable and auditable.
- I used window functions to compute rolling baselines for frequency spikes and account inactivity.
- I created reusable views so each indicator can be inspected independently.

Example from the project:

```sql
AVG(tx_count) OVER (
    PARTITION BY customer_id
    ORDER BY transaction_date
    ROWS BETWEEN 30 PRECEDING AND 1 PRECEDING
) AS rolling_avg_tx_count
```

## Limitations And Improvements

Current limitations:
- Data is synthetic, so thresholds are illustrative.
- Rules are deterministic and do not estimate false positives.
- There is no analyst feedback loop yet.

How I would improve it:
- Calibrate thresholds on historical alert outcomes.
- Add analyst feedback to measure precision and false-positive rate.
- Add explainability fields for each alert.
- Rebuild the pipeline in Snowflake or Databricks and connect it to Metabase.
- Add Google Sheets / Apps Script workflow if the compliance team needs lightweight operational tools.

## Resume Version

```text
SME Banking Risk & Compliance Analytics Project
2026.01 - 2026.03

Built a Python and SQL-based analytics prototype for an SME digital banking context, supporting compliance teams in identifying unusual transaction behavior across customer accounts, payment channels, and counterparties.

Designed risk indicators for enhanced investigation workflows, including high-value transaction outliers, sudden activity spikes, counterparty concentration, repeated failed payments, and dormant-to-active account changes.

Used SQL joins, subqueries, CTEs, and window functions to create reusable data extracts at customer, account, and transaction levels, enabling segmented analysis by industry, geography, payment type, and time period.

Created dashboard views and investigation documentation covering indicator definitions, data sources, threshold logic, and interpretation guidelines, helping non-technical risk users prioritize suspicious cases for review.
```

