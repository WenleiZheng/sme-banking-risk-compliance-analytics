from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "qonto_risk_demo.db"


@st.cache_data
def load_table(table_name: str) -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(f"SELECT * FROM {table_name}", conn)


st.set_page_config(page_title="SME Risk & Compliance Analytics", layout="wide")

st.title("SME Banking Risk & Compliance Analytics")
st.caption("Synthetic project for compliance investigation workflow: SQL extracts, risk indicators, and case prioritization.")

if not DB_PATH.exists():
    st.warning("Database not found. Run `python generate_data.py` and `python run_risk_pipeline.py` first.")
    st.stop()

customers = load_table("customers")
transactions = load_table("transactions")
alerts = load_table("risk_alerts")
cases = load_table("investigation_cases")

left, middle, right = st.columns(3)
left.metric("Customers", len(customers))
middle.metric("Transactions", len(transactions))
right.metric("Investigation cases", len(cases))

st.divider()

priority_filter = st.multiselect(
    "Investigation priority",
    sorted(cases["investigation_priority"].unique()),
    default=sorted(cases["investigation_priority"].unique()),
)
industry_filter = st.multiselect(
    "Industry",
    sorted(customers["industry"].unique()),
    default=sorted(customers["industry"].unique()),
)

filtered_cases = cases[
    cases["investigation_priority"].isin(priority_filter)
    & cases["industry"].isin(industry_filter)
].copy()

st.subheader("Prioritized Investigation Cases")
st.dataframe(
    filtered_cases[
        [
            "customer_id",
            "company_name",
            "industry",
            "country",
            "risk_tier",
            "alert_count",
            "total_risk_score",
            "alert_types",
            "investigation_priority",
        ]
    ],
    use_container_width=True,
)

col1, col2 = st.columns(2)

with col1:
    st.subheader("Alert Types")
    alert_counts = alerts.groupby("alert_type").size().reset_index(name="count")
    st.bar_chart(alert_counts.set_index("alert_type"))

with col2:
    st.subheader("Risk Score by Industry")
    industry_scores = filtered_cases.groupby("industry")["total_risk_score"].sum().sort_values(ascending=False)
    st.bar_chart(industry_scores)

st.subheader("Alert Details")
selected_customer = st.selectbox(
    "Select customer",
    ["All"] + filtered_cases["customer_id"].sort_values().tolist(),
)

alert_details = alerts.copy()
if selected_customer != "All":
    alert_details = alert_details[alert_details["customer_id"] == selected_customer]

st.dataframe(alert_details, use_container_width=True)

st.subheader("Indicator Definitions")
st.markdown(
    """
| Indicator | Threshold Logic |
|---|---|
| Amount outlier | Outbound transaction above customer average + 3 standard deviations and at least EUR 10,000 |
| Frequency spike | Daily transaction count at least 4x the rolling baseline and at least 12 transactions |
| Counterparty concentration | At least 55% of recent outbound amount sent to a single counterparty |
| Repeated failed payments | At least 6 failed payments in a short rolling window |
| Dormant-to-active | Meaningful activity after at least 30 inactive days |
"""
)

