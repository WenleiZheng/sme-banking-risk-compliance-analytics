# SME Banking Risk & Compliance Analytics

Synthetic risk analytics project for an SME digital banking context. The project simulates how a Risk & Compliance analytics team can identify unusual transaction behavior, create reusable SQL extracts, prioritize enhanced investigation cases, and explain alert logic to non-technical users.

This project was built as a practical interview-ready case for a Data Analytics Intern role in fintech Risk & Compliance.

## Dashboard Preview

Open the generated static dashboard:

```text
outputs/dashboard.html
```

The dashboard includes:

- portfolio KPIs
- alert timeline
- investigation queue
- case priority mix
- risk score by industry and country
- alert type distribution
- indicator logic documentation
- investigation case table
- alert detail table

## Business Context

Qonto-like SME banking platforms process many transactions across customer accounts, payment channels, and counterparties. Risk & Compliance teams need data tools to answer practical questions:

- Which customers should be reviewed first?
- What transaction behavior triggered the alert?
- Which rule or threshold was used?
- Is the data extract clear enough for a non-technical analyst?
- Can the investigation output be reused for internal controls or enhanced review workflows?

The project uses synthetic data only. It does not use, reproduce, or infer any real customer data.

## Project Structure

```text
qonto_risk_compliance_project/
|-- app.py                         # Optional Streamlit dashboard
|-- build_static_dashboard.py      # No-dependency HTML dashboard generator
|-- generate_data.py               # Synthetic SME banking data generation
|-- run_risk_pipeline.py           # Risk alert and investigation case pipeline
|-- risk_queries.sql               # SQL views for risk indicators
|-- requirements.txt               # Optional Python dependencies
|-- INTERVIEW_GUIDE.md             # Short interview explanation
|-- data/                          # Generated synthetic source data
|-- outputs/                       # Generated alerts, cases, dashboard
`-- docs/
    |-- business_context.md
    |-- data_dictionary.md
    |-- methodology.md
    `-- github_upload_guide.md
```

## How To Run

From this folder:

```powershell
python generate_data.py
python run_risk_pipeline.py
python build_static_dashboard.py
```

Then open:

```text
outputs/dashboard.html
```

Optional Streamlit version:

```powershell
pip install -r requirements.txt
streamlit run app.py
```

## Data Model

The synthetic dataset contains:

| Table | Purpose |
|---|---|
| `customers` | SME profile, industry, country, risk tier, onboarding date |
| `accounts` | Account status and opening date |
| `counterparties` | Beneficiary profile and country |
| `transactions` | Payment records with amount, direction, status, channel, and date |

## Risk Indicators

| Indicator | Business Meaning |
|---|---|
| `amount_outlier` | Outbound transaction is unusually high compared with customer baseline |
| `frequency_spike` | Daily transaction count is much higher than recent customer activity |
| `counterparty_concentration` | Large share of funds sent to one beneficiary |
| `repeated_failed_payments` | Repeated payment failures in a short window |
| `dormant_to_active` | Previously inactive account becomes active with meaningful volume |

## Outputs

| File | Description |
|---|---|
| `outputs/risk_alerts.csv` | Alert-level output with reason and details |
| `outputs/investigation_cases.csv` | Customer-level investigation queue |
| `outputs/customer_risk_summary.csv` | Portfolio-level customer summary |
| `outputs/dashboard.html` | Static dashboard for presentation |

## Key Technical Points

- Python data generation with injected suspicious scenarios
- SQLite database for reproducible local storage
- SQL joins, CTEs, and window functions
- Customer-level risk scoring and priority assignment
- Static HTML dashboard generated without third-party dependencies
- Documentation designed for both technical and non-technical reviewers

## Limitations

The thresholds are illustrative because the dataset is synthetic. In production, thresholds should be calibrated using historical alerts, analyst feedback, false-positive rates, regulatory requirements, and model governance standards.

