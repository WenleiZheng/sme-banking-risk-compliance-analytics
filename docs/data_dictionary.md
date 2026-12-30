# Data Dictionary

## `customers`

| Column | Type | Description |
|---|---|---|
| `customer_id` | text | Unique SME customer identifier |
| `company_name` | text | Synthetic company name |
| `industry` | text | Customer industry segment |
| `country` | text | Customer country |
| `risk_tier` | text | Baseline customer risk tier: low, medium, high |
| `onboarding_date` | date | Customer onboarding date |

## `accounts`

| Column | Type | Description |
|---|---|---|
| `account_id` | text | Unique account identifier |
| `customer_id` | text | Linked SME customer |
| `account_status` | text | Account status |
| `opened_date` | date | Account opening date |

## `counterparties`

| Column | Type | Description |
|---|---|---|
| `counterparty_id` | text | Unique counterparty identifier |
| `counterparty_name` | text | Synthetic beneficiary name |
| `counterparty_country` | text | Beneficiary country |
| `counterparty_type` | text | Supplier, customer, tax authority, employee, marketplace |

## `transactions`

| Column | Type | Description |
|---|---|---|
| `transaction_id` | text | Unique transaction identifier |
| `account_id` | text | Linked account |
| `customer_id` | text | Linked SME customer |
| `counterparty_id` | text | Linked counterparty |
| `transaction_date` | date | Transaction date |
| `payment_type` | text | Bank transfer, card payment, direct debit, instant transfer |
| `channel` | text | Web, mobile app, API, batch upload |
| `amount_eur` | numeric | Transaction amount in EUR |
| `direction` | text | Inbound or outbound |
| `status` | text | Completed or failed |

## `injected_scenarios`

Ground truth written by the generator: `customer_id`, `alert_type`. Read only by `evaluate.py`.

## Output: `risk_alerts.csv`

| Column | Description |
|---|---|
| `customer_id` | Customer triggering the alert |
| `transaction_date` | Alert date |
| `alert_type` | Rule family |
| `risk_points` | Points assigned to this alert |
| `alert_reason` | Business explanation |
| `alert_details` | Rule-specific evidence |

## Output: `investigation_cases.csv`

| Column | Description |
|---|---|
| `customer_id` | Customer requiring review |
| `company_name` | Synthetic company name |
| `industry` | Customer industry |
| `country` | Customer country |
| `risk_tier` | Baseline customer risk tier |
| `alert_count` | Number of alerts linked to the customer (a rule can fire on several days) |
| `total_risk_score` | Sum of risk points, each rule counted once |
| `alert_types` | Triggered alert families |
| `first_alert_date` | First alert date |
| `last_alert_date` | Last alert date |
| `investigation_priority` | Low, medium, or high priority |

