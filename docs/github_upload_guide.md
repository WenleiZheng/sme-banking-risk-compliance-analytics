# GitHub Upload Guide

## Recommended Approach

Use `qonto_risk_compliance_project` as one standalone GitHub repository.

Reason: the project has its own code, generated data, documentation, SQL, and dashboard. It is cleaner than mixing it with CV files or other projects.

## Option 1: Upload With GitHub Website

1. Create a new GitHub repository.
2. Name it for example:

```text
sme-banking-risk-compliance-analytics
```

3. Upload the whole `qonto_risk_compliance_project` folder contents.
4. Keep these folders/files:

```text
app.py
build_static_dashboard.py
generate_data.py
run_risk_pipeline.py
risk_queries.sql
requirements.txt
README.md
INTERVIEW_GUIDE.md
docs/
data/
outputs/
.gitignore
```

5. Do not upload:

```text
__pycache__/
*.pyc
```

## Option 2: Upload From Terminal

From PowerShell:

```powershell
cd "PATH_TO\qonto_risk_compliance_project"
git init
git add .
git commit -m "Add SME banking risk compliance analytics project"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/sme-banking-risk-compliance-analytics.git
git push -u origin main
```

Replace:

- `PATH_TO\qonto_risk_compliance_project` with the local project folder path
- `YOUR_USERNAME` with your GitHub username

## Should Generated Data Be Uploaded?

For this project, yes, uploading generated synthetic CSVs is acceptable because:

- the data is synthetic
- the dashboard can be opened immediately
- recruiters can inspect outputs without running code
- the project remains reproducible because generation scripts are included

The SQLite database can be regenerated. If you want a lighter repo, exclude:

```text
data/qonto_risk_demo.db
```

But keep:

```text
data/*.csv
outputs/*.csv
outputs/dashboard.html
```

## Suggested GitHub Repository Description

```text
Synthetic SME banking risk analytics project using Python, SQL, SQLite, and a static dashboard to detect suspicious transaction patterns and prioritize compliance investigation cases.
```

## Suggested README Pin Summary

```text
Built a reproducible SME banking Risk & Compliance analytics workflow: synthetic transaction data generation, SQL-based risk indicators, customer-level case prioritization, and a stakeholder-facing dashboard.
```
