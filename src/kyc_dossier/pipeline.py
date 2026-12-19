"""Load raw tables into DuckDB, run the SQL models and assemble a case dossier."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from importlib import resources
from pathlib import Path

import duckdb
import pandas as pd

RAW_TABLES = ("customers", "owners", "transactions", "reviews")
SEVERITY_ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}


@dataclass
class Dossier:
    customer: dict
    volumes: dict
    counterparties: list[dict]
    ownership: dict
    owners: list[dict]
    reviews: list[dict]
    flags: list[dict] = field(default_factory=list)
    as_of: date | None = None

    @property
    def risk_rating(self) -> str:
        """Simple, explainable rating: any HIGH flag -> High; any flag -> Medium."""
        severities = {f["severity"] for f in self.flags}
        if "HIGH" in severities:
            return "High"
        return "Medium" if severities else "Low"


class DossierPipeline:
    def __init__(self, data: dict[str, pd.DataFrame], as_of: date, threshold: float = 10_000.0):
        self.as_of = as_of
        self.threshold = threshold
        self.con = duckdb.connect(":memory:")
        for name in RAW_TABLES:
            self.con.register(f"_{name}", data[name])
            self.con.execute(f"CREATE TABLE {name} AS SELECT * FROM _{name}")
        self._run_models()

    @classmethod
    def from_csv(cls, folder: str | Path, as_of: date, threshold: float = 10_000.0) -> "DossierPipeline":
        folder = Path(folder)
        data = {n: pd.read_csv(folder / f"{n}.csv") for n in RAW_TABLES}
        return cls(data, as_of, threshold)

    def _run_models(self) -> None:
        params = {"as_of": self.as_of.isoformat(), "threshold": self.threshold}
        sql_dir = resources.files("kyc_dossier") / "sql"
        for sql_file in sorted(p for p in sql_dir.iterdir() if p.name.endswith(".sql")):
            sql = sql_file.read_text()
            used = {k: v for k, v in params.items() if f"${k}" in sql}
            self.con.execute(sql, used)

    def table(self, name: str) -> pd.DataFrame:
        return self.con.execute(f"SELECT * FROM {name}").df()

    def _rows(self, sql: str, cid: str) -> list[dict]:
        return self.con.execute(sql, [cid]).df().to_dict("records")

    def build(self, customer_id: str) -> Dossier:
        cust = self._rows("SELECT * FROM customers WHERE customer_id = ?", customer_id)
        if not cust:
            raise KeyError(f"Unknown customer {customer_id}")
        flags = self._rows("SELECT flag, severity, evidence FROM risk_flags WHERE customer_id = ?", customer_id)
        flags.sort(key=lambda f: SEVERITY_ORDER.get(f["severity"], 9))
        return Dossier(
            customer=cust[0],
            volumes=self._rows("SELECT * FROM volume_windows WHERE customer_id = ?", customer_id)[0],
            counterparties=self._rows(
                "SELECT * FROM top_counterparties WHERE customer_id = ? ORDER BY rnk", customer_id),
            ownership=(self._rows("SELECT * FROM ownership_summary WHERE customer_id = ?", customer_id) or [{}])[0],
            owners=self._rows(
                "SELECT owner_name, nationality, ownership_pct, is_director, is_pep FROM owners "
                "WHERE customer_id = ? ORDER BY ownership_pct DESC", customer_id),
            reviews=self._rows(
                "SELECT review_date, review_type, outcome FROM reviews WHERE customer_id = ? "
                "ORDER BY review_date DESC", customer_id),
            flags=flags,
            as_of=self.as_of,
        )

    def portfolio_overview(self) -> pd.DataFrame:
        """One row per customer with flag count and rating, for triage."""
        return self.con.execute("""
            SELECT c.customer_id, c.legal_name, c.industry,
                   v.turnover_ratio, v.txn_count_90d,
                   COUNT(f.flag) AS flags,
                   CASE WHEN BOOL_OR(f.severity = 'HIGH') THEN 'High'
                        WHEN COUNT(f.flag) > 0 THEN 'Medium' ELSE 'Low' END AS risk_rating
            FROM customers c
            JOIN volume_windows v USING (customer_id)
            LEFT JOIN risk_flags f USING (customer_id)
            GROUP BY ALL
            ORDER BY flags DESC, turnover_ratio DESC
        """).df()
