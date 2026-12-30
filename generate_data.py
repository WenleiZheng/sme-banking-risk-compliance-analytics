from __future__ import annotations

import csv
import random
import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "qonto_risk_demo.db"

DEFAULT_SEED = 42
START = date(2025, 1, 1)
DAYS = 120
SCENARIOS = [
    "amount_outlier",
    "frequency_spike",
    "counterparty_concentration",
    "repeated_failed_payments",
    "dormant_to_active",
]


INDUSTRIES = [
    "Retail",
    "Consulting",
    "Construction",
    "E-commerce",
    "Restaurant",
    "Logistics",
    "IT Services",
    "Real Estate",
]

COUNTRIES = ["FR", "DE", "ES", "IT", "NL", "BE", "PT", "LU"]
PAYMENT_TYPES = ["bank_transfer", "card_payment", "direct_debit", "instant_transfer"]
CHANNELS = ["web", "mobile_app", "api", "batch_upload"]
RISK_TIERS = ["low", "medium", "high"]


@dataclass
class Customer:
    customer_id: str
    company_name: str
    industry: str
    country: str
    risk_tier: str
    onboarding_date: str


def reset_database(path: Path | str = DB_PATH) -> sqlite3.Connection:
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).unlink(missing_ok=True)

    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE customers (
            customer_id TEXT PRIMARY KEY,
            company_name TEXT NOT NULL,
            industry TEXT NOT NULL,
            country TEXT NOT NULL,
            risk_tier TEXT NOT NULL,
            onboarding_date DATE NOT NULL
        );

        CREATE TABLE accounts (
            account_id TEXT PRIMARY KEY,
            customer_id TEXT NOT NULL,
            account_status TEXT NOT NULL,
            opened_date DATE NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        );

        CREATE TABLE counterparties (
            counterparty_id TEXT PRIMARY KEY,
            counterparty_name TEXT NOT NULL,
            counterparty_country TEXT NOT NULL,
            counterparty_type TEXT NOT NULL
        );

        CREATE TABLE transactions (
            transaction_id TEXT PRIMARY KEY,
            account_id TEXT NOT NULL,
            customer_id TEXT NOT NULL,
            counterparty_id TEXT NOT NULL,
            transaction_date DATE NOT NULL,
            payment_type TEXT NOT NULL,
            channel TEXT NOT NULL,
            amount_eur REAL NOT NULL,
            direction TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY (account_id) REFERENCES accounts(account_id),
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
            FOREIGN KEY (counterparty_id) REFERENCES counterparties(counterparty_id)
        );

        -- Ground truth for evaluation only; the rules never read it.
        CREATE TABLE injected_scenarios (
            customer_id TEXT NOT NULL,
            alert_type TEXT NOT NULL
        );
        """
    )
    return conn


def create_customers(n: int = 120) -> list[Customer]:
    customers: list[Customer] = []
    start = date(2023, 1, 1)
    for i in range(1, n + 1):
        risk_tier = random.choices(RISK_TIERS, weights=[0.68, 0.25, 0.07], k=1)[0]
        customers.append(
            Customer(
                customer_id=f"C{i:04d}",
                company_name=f"SME {i:04d} SAS",
                industry=random.choice(INDUSTRIES),
                country=random.choice(COUNTRIES),
                risk_tier=risk_tier,
                onboarding_date=str(start + timedelta(days=random.randint(0, 650))),
            )
        )
    return customers


def create_counterparties(n: int = 180) -> list[tuple[str, str, str, str]]:
    high_risk_countries = ["AE", "TR", "MA"]
    counterparties = []
    for i in range(1, n + 1):
        country = random.choices(COUNTRIES + high_risk_countries, weights=[10] * len(COUNTRIES) + [2, 2, 2], k=1)[0]
        cp_type = random.choice(["supplier", "customer", "tax_authority", "employee", "marketplace"])
        counterparties.append((f"CP{i:04d}", f"Counterparty {i:04d}", country, cp_type))
    return counterparties


def insert_base_data(conn: sqlite3.Connection, customers: list[Customer], counterparties: list[tuple[str, str, str, str]]) -> None:
    conn.executemany(
        "INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?)",
        [(c.customer_id, c.company_name, c.industry, c.country, c.risk_tier, c.onboarding_date) for c in customers],
    )
    conn.executemany("INSERT INTO counterparties VALUES (?, ?, ?, ?)", counterparties)

    accounts = []
    for c in customers:
        accounts.append((f"A{c.customer_id[1:]}", c.customer_id, "active", c.onboarding_date))
    conn.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?)", accounts)


def normal_transaction_amount(industry: str, risk_tier: str) -> float:
    base = {
        "Retail": 380,
        "Consulting": 850,
        "Construction": 1450,
        "E-commerce": 520,
        "Restaurant": 260,
        "Logistics": 1150,
        "IT Services": 940,
        "Real Estate": 2400,
    }[industry]
    multiplier = {"low": 1.0, "medium": 1.25, "high": 1.5}[risk_tier]
    return round(random.lognormvariate(0.0, 0.75) * base * multiplier, 2)


def create_transactions(conn: sqlite3.Connection, customers: list[Customer], counterparties: list[tuple[str, str, str, str]]) -> None:
    txs = []
    tx_id = 1
    cp_ids = [x[0] for x in counterparties]

    # Which customers get a scenario changes with the seed.
    picked = iter(random.sample([c.customer_id for c in customers], 15))
    suspicious_customers = {
        alert_type: [next(picked) for _ in range(3)] for alert_type in SCENARIOS
    }

    for c in customers:
        activity_rate = random.randint(8, 26)
        if c.customer_id in suspicious_customers["dormant_to_active"]:
            active_days = range(30)  # then silent until the injected burst
        else:
            active_days = range(DAYS)

        for d in active_days:
            if random.random() > activity_rate / 100:
                continue
            tx_count = random.choices([1, 2, 3, 4], weights=[0.62, 0.23, 0.1, 0.05], k=1)[0]
            for _ in range(tx_count):
                tx_date = START + timedelta(days=d)
                cp_id = random.choice(cp_ids)
                amount = normal_transaction_amount(c.industry, c.risk_tier)
                status = random.choices(["completed", "failed"], weights=[0.96, 0.04], k=1)[0]
                direction = random.choices(["outbound", "inbound"], weights=[0.72, 0.28], k=1)[0]
                txs.append(
                    (
                        f"T{tx_id:07d}",
                        f"A{c.customer_id[1:]}",
                        c.customer_id,
                        cp_id,
                        str(tx_date),
                        random.choice(PAYMENT_TYPES),
                        random.choice(CHANNELS),
                        amount,
                        direction,
                        status,
                    )
                )
                tx_id += 1

    inject_scenarios(txs, tx_id, START, cp_ids, suspicious_customers)
    conn.executemany(
        "INSERT INTO injected_scenarios VALUES (?, ?)",
        [(cid, kind) for kind, ids in suspicious_customers.items() for cid in ids],
    )
    conn.executemany("INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", txs)


def add_tx(txs, tx_id, customer_id, cp_id, tx_date, amount, status="completed", direction="outbound"):
    txs.append(
        (
            f"T{tx_id:07d}",
            f"A{customer_id[1:]}",
            customer_id,
            cp_id,
            str(tx_date),
            random.choice(PAYMENT_TYPES),
            random.choice(CHANNELS),
            round(amount, 2),
            direction,
            status,
        )
    )
    return tx_id + 1


def inject_scenarios(txs, tx_id, start, cp_ids, suspicious_customers):
    for cid in suspicious_customers["amount_outlier"]:
        for offset in [72, 94]:
            tx_id = add_tx(txs, tx_id, cid, random.choice(cp_ids), start + timedelta(days=offset), random.randint(25000, 70000))

    for cid in suspicious_customers["frequency_spike"]:
        spike_day = start + timedelta(days=random.randint(80, 105))
        for _ in range(random.randint(22, 35)):
            tx_id = add_tx(txs, tx_id, cid, random.choice(cp_ids), spike_day, random.randint(120, 1600))

    for cid in suspicious_customers["counterparty_concentration"]:
        cp_id = random.choice(cp_ids)
        for offset in range(88, 112):
            if random.random() < 0.65:
                tx_id = add_tx(txs, tx_id, cid, cp_id, start + timedelta(days=offset), random.randint(1800, 9000))

    for cid in suspicious_customers["repeated_failed_payments"]:
        fail_day = start + timedelta(days=random.randint(84, 110))
        for i in range(random.randint(7, 12)):
            tx_id = add_tx(txs, tx_id, cid, random.choice(cp_ids), fail_day + timedelta(days=i % 4), random.randint(200, 4500), status="failed")

    for cid in suspicious_customers["dormant_to_active"]:
        active_day = start + timedelta(days=random.randint(100, 115))
        for _ in range(random.randint(8, 16)):
            tx_id = add_tx(txs, tx_id, cid, random.choice(cp_ids), active_day, random.randint(900, 8500))

    return tx_id


def export_table(conn: sqlite3.Connection, table: str) -> None:
    out_dir = BASE_DIR / "data"
    rows = conn.execute(f"SELECT * FROM {table}").fetchall()
    cols = [d[0] for d in conn.execute(f"SELECT * FROM {table} LIMIT 1").description]
    with (out_dir / f"{table}.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(cols)
        writer.writerows(rows)


def build(path: Path | str = DB_PATH, seed: int = DEFAULT_SEED) -> sqlite3.Connection:
    """Create a fresh synthetic database. The same seed gives the same data."""
    random.seed(seed)
    conn = reset_database(path)
    customers = create_customers()
    counterparties = create_counterparties()
    insert_base_data(conn, customers, counterparties)
    create_transactions(conn, customers, counterparties)
    conn.commit()
    return conn


def main() -> None:
    conn = build()
    for table in ["customers", "accounts", "counterparties", "transactions"]:
        export_table(conn, table)

    tx_count = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    print(f"Generated 120 customers and {tx_count} transactions")
    print(f"Database: {DB_PATH}")


if __name__ == "__main__":
    main()
