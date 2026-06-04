# Business Context

## Objective

The project simulates a fintech Risk & Compliance analytics workflow for an SME digital banking platform. The objective is to turn raw customer, account, counterparty, and transaction data into investigation-ready outputs.

## Target Users

| User | Need |
|---|---|
| Risk & Compliance analyst | Understand which customers require enhanced review |
| Risk analytics team | Maintain transparent rules and reusable data extracts |
| Operations team | Investigate payment behavior and account activity |
| Manager / stakeholder | Monitor case volume, alert types, and risk distribution |

## Why This Matters In SME Banking

SME banking platforms support many payment behaviors:

- outbound transfers to suppliers
- inbound payments from customers
- card payments
- direct debits
- instant transfers
- repeated failed payments
- newly active or dormant accounts

Risk teams need to detect unusual patterns while keeping the workflow explainable. A suspicious activity workflow is useful only if the analyst can understand:

1. what happened
2. why it was flagged
3. which data was used
4. what the next review step should be

## Investigation Scenarios Simulated

| Scenario | Business Interpretation |
|---|---|
| High-value transaction outlier | Potentially unusual outbound payment relative to customer baseline |
| Sudden frequency spike | Unexpected increase in account activity |
| Counterparty concentration | Unusually high share of funds sent to one beneficiary |
| Repeated failed payments | Potential operational issue or suspicious payment behavior |
| Dormant-to-active account | Previously inactive account restarts activity with meaningful volume |

## Practical Use Case

A compliance analyst can use the dashboard to:

- start from top-priority investigation cases
- inspect triggered alert types
- review threshold explanations
- segment risk by industry or country
- export alert details for further investigation

