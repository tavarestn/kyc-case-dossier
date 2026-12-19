"""Render a Dossier as a Markdown case note that an analyst can paste and edit."""
from __future__ import annotations

from .pipeline import Dossier


def _eur(x: float) -> str:
    return f"EUR {x:,.2f}"


def to_markdown(d: Dossier) -> str:
    c, v, o = d.customer, d.volumes, d.ownership
    lines = [
        f"# Pre-analysis dossier: {c['legal_name']} ({c['customer_id']})",
        "",
        f"_As of {d.as_of}. Generated automatically from synthetic data. "
        "This dossier gathers facts; the analyst owns the decision._",
        "",
        f"**Indicative risk rating:** {d.risk_rating}  ",
        f"**Industry:** {c['industry']}  ",
        f"**Registered in:** {c['registration_country']}  ",
        f"**Customer since:** {c['onboarding_date']}  ",
        f"**Declared monthly turnover:** {_eur(c['declared_monthly_turnover_eur'])}",
        "",
        "## 1. Red flags",
    ]
    if d.flags:
        lines += ["| Severity | Flag | Evidence |", "|---|---|---|"]
        lines += [f"| {f['severity']} | {f['flag']} | {f['evidence']} |" for f in d.flags]
    else:
        lines.append("No rule-based red flags were raised.")

    lines += [
        "",
        "## 2. Transaction volumes",
        "| Window | Inflows | Outflows |",
        "|---|---|---|",
        f"| 30 days | {_eur(v['in_30d'])} | {_eur(v['out_30d'])} |",
        f"| 60 days | {_eur(v['in_60d'])} | {_eur(v['out_60d'])} |",
        f"| 90 days | {_eur(v['in_90d'])} | {_eur(v['out_90d'])} |",
        "",
        f"Average monthly inflow over 90 days: {_eur(v['avg_monthly_in_90d'])} "
        f"({v['turnover_ratio']}x declared turnover), {v['txn_count_90d']} transactions.",
        "",
        "## 3. Top counterparties (90 days)",
        "| # | Counterparty | Country | Value | Share |",
        "|---|---|---|---|---|",
    ]
    lines += [f"| {r['rnk']} | {r['counterparty_name']} | {r['counterparty_country']} | "
              f"{_eur(r['total_eur'])} | {r['share_pct']}% |" for r in d.counterparties]

    lines += [
        "",
        "## 4. Ownership",
        f"Declared ownership: {o.get('declared_ownership_pct', 0)}% across {o.get('owners_declared', 0)} owners; "
        f"{o.get('ubos_25pct', 0)} at or above the 25% UBO threshold.",
        "",
        "| Owner | Nationality | Ownership | Director | PEP |",
        "|---|---|---|---|---|",
    ]
    lines += [f"| {r['owner_name']} | {r['nationality']} | {r['ownership_pct']}% | "
              f"{'Yes' if r['is_director'] else 'No'} | {'Yes' if r['is_pep'] else 'No'} |" for r in d.owners]

    lines += ["", "## 5. Review history"]
    if d.reviews:
        lines += [f"- {r['review_date']}: {r['review_type']} ({r['outcome']})" for r in d.reviews]
    else:
        lines.append("No previous reviews on record.")

    lines += [
        "",
        "## 6. Analyst checklist",
        "- [ ] Source of funds and source of wealth explain the volumes above",
        "- [ ] Top counterparties are consistent with the declared business",
        "- [ ] Every owner at or above 25% is identified and verified",
        "- [ ] Adverse media and sanctions screening completed for the entity and its owners",
        "- [ ] Decision and rationale recorded",
    ]
    return "\n".join(lines) + "\n"
