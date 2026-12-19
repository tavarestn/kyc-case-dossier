"""Synthetic data generator for KYC business reviews.

Everything produced here is fictional. Names, companies, addresses and
transactions are generated with Faker and a fixed random seed, so the same
dataset is reproduced on every run. Some customers are seeded with known
risk scenarios so the pipeline has something meaningful to detect.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from faker import Faker

HIGH_RISK_COUNTRIES = ["IR", "KP", "MM", "SY", "AF", "YE"]
MEDIUM_RISK_COUNTRIES = ["AE", "PA", "CY", "HK", "TR", "RU"]
LOW_RISK_COUNTRIES = ["GB", "DE", "FR", "NL", "ES", "PT", "IE", "BR", "US", "SE"]

INDUSTRIES = {
    "Software development": 120_000,
    "E-commerce (apparel)": 90_000,
    "Consulting": 60_000,
    "Import/export of electronics": 250_000,
    "Restaurant": 45_000,
    "Real estate agency": 150_000,
    "Freight forwarding": 200_000,
    "Marketing agency": 70_000,
}

SCENARIOS = [
    "clean",
    "turnover_spike",       # volumes far above declared monthly turnover
    "high_risk_corridor",   # meaningful flows to/from high-risk jurisdictions
    "structuring",          # many incoming payments just below a threshold
    "ubo_gap",              # declared ownership does not reach 100%
    "pep_ubo",              # a beneficial owner is a politically exposed person
]


@dataclass
class GeneratorConfig:
    n_customers: int = 40
    as_of: date = date(2026, 12, 1)
    seed: int = 42
    reporting_threshold: float = 10_000.0


def _country_pool(rng: random.Random, scenario: str) -> str:
    if scenario == "high_risk_corridor" and rng.random() < 0.35:
        return rng.choice(HIGH_RISK_COUNTRIES)
    if rng.random() < 0.1:
        return rng.choice(MEDIUM_RISK_COUNTRIES)
    return rng.choice(LOW_RISK_COUNTRIES)


def generate(cfg: GeneratorConfig | None = None) -> dict[str, pd.DataFrame]:
    """Return a dict of DataFrames: customers, owners, transactions, reviews."""
    cfg = cfg or GeneratorConfig()
    rng = random.Random(cfg.seed)
    fake = Faker(["en_GB", "pt_BR", "de_DE"])
    Faker.seed(cfg.seed)

    customers, owners, txns, reviews = [], [], [], []
    txn_id = 0

    for i in range(cfg.n_customers):
        cid = f"C{i + 1:04d}"
        # Keep the first few customers as a guaranteed showcase of each scenario.
        scenario = SCENARIOS[i] if i < len(SCENARIOS) else rng.choices(
            SCENARIOS, weights=[60, 8, 8, 8, 8, 8])[0]
        industry = rng.choice(list(INDUSTRIES))
        declared = round(INDUSTRIES[industry] * rng.uniform(0.6, 1.4), -3)
        onboarded = cfg.as_of - timedelta(days=rng.randint(200, 1500))

        customers.append({
            "customer_id": cid,
            "legal_name": fake.company(),
            "registration_country": rng.choice(LOW_RISK_COUNTRIES),
            "industry": industry,
            "declared_monthly_turnover_eur": declared,
            "onboarding_date": onboarded,
            "scenario": scenario,  # ground truth, used only for tests and demos
        })

        # Beneficial owners (25%+ is the usual UBO threshold).
        n_owners = rng.randint(1, 3)
        shares = [rng.uniform(20, 60) for _ in range(n_owners)]
        total = sum(shares)
        target = rng.uniform(55, 74) if scenario == "ubo_gap" else 100.0
        shares = [round(s / total * target, 1) for s in shares]
        for j, share in enumerate(shares):
            owners.append({
                "customer_id": cid,
                "owner_name": fake.name(),
                "nationality": rng.choice(LOW_RISK_COUNTRIES + MEDIUM_RISK_COUNTRIES),
                "ownership_pct": share,
                "is_director": j == 0,
                "is_pep": scenario == "pep_ubo" and j == 0,
            })

        # Prior reviews.
        for k in range(rng.randint(0, 3)):
            reviews.append({
                "customer_id": cid,
                "review_date": onboarded + timedelta(days=rng.randint(30, 180) * (k + 1)),
                "review_type": rng.choice(["Periodic review", "Event-driven review", "Onboarding EDD"]),
                "outcome": rng.choice(["Approved", "Approved", "Approved", "RFI sent", "Approved with monitoring"]),
            })

        # Counterparties for this customer.
        counterparties = [(fake.company(), _country_pool(rng, scenario)) for _ in range(rng.randint(5, 12))]
        if scenario == "high_risk_corridor":  # guarantee at least one high-risk counterparty
            counterparties[0] = (fake.company(), rng.choice(HIGH_RISK_COUNTRIES))

        # 120 days of transactions.
        spike = rng.uniform(4.0, 6.0) if scenario == "turnover_spike" else 1.0
        for day in range(120):
            d = cfg.as_of - timedelta(days=day)
            if d.weekday() >= 5 and rng.random() < 0.7:
                continue
            daily_value = declared / 21 * (spike if day < 45 else 1.0)
            for _ in range(rng.randint(0, 3)):
                cp_name, cp_country = rng.choice(counterparties)
                direction = "IN" if rng.random() < 0.55 else "OUT"
                # ~1.5 payments a day, 55% inbound: scale so inflows match the declared turnover.
                amount = round(max(50.0, rng.gauss(daily_value / 0.825, daily_value / 3)), 2)
                txn_id += 1
                txns.append({
                    "txn_id": f"T{txn_id:07d}", "customer_id": cid, "txn_date": d,
                    "direction": direction, "amount_eur": amount,
                    "counterparty_name": cp_name, "counterparty_country": cp_country,
                })
            if scenario == "structuring" and day < 40 and rng.random() < 0.5:
                for _ in range(rng.randint(2, 4)):
                    txn_id += 1
                    txns.append({
                        "txn_id": f"T{txn_id:07d}", "customer_id": cid, "txn_date": d,
                        "direction": "IN",
                        "amount_eur": round(rng.uniform(0.85, 0.99) * cfg.reporting_threshold, 2),
                        "counterparty_name": fake.name(), "counterparty_country": rng.choice(LOW_RISK_COUNTRIES),
                    })

    return {
        "customers": pd.DataFrame(customers),
        "owners": pd.DataFrame(owners),
        "transactions": pd.DataFrame(txns),
        "reviews": pd.DataFrame(reviews),
    }


def write_csv(out_dir: str | Path, cfg: GeneratorConfig | None = None) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, df in generate(cfg).items():
        df.to_csv(out / f"{name}.csv", index=False)
    return out
