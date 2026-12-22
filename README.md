# KYC Case Dossier

![tests](https://github.com/tavarestn/kyc-case-dossier/actions/workflows/ci.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.12-blue)
![duckdb](https://img.shields.io/badge/SQL-DuckDB-yellow)
![license](https://img.shields.io/badge/license-MIT-green)
[![demo](https://img.shields.io/badge/live%20demo-try%20in%20browser-ff6b4a)](https://tavarestn.github.io/kyc-case-dossier/)

**Pre-analysis dossiers for KYC business reviews, built with SQL.**
When a periodic or event-driven review is assigned, an analyst usually spends the first part of the case
collecting facts that already exist in the data warehouse: inflows and outflows by period, who the money
comes from, who owns the company and what happened in earlier reviews. This project compiles those facts
into a one-page dossier the moment a case is opened, and raises explainable red flags, so the analyst can
start from analysis instead of data collection.

| | |
|---|---|
| **Problem** | A KYC business review starts with manual data collection: volumes, counterparties, owners and past reviews spread across tools. |
| **Solution** | Four SQL models in DuckDB compile those facts and explainable red flags into a one-page dossier when the case opens. |
| **Result** | 40 synthetic customers triaged and a full dossier built in under 50 ms each; 13 rated High on turnover, structuring and ownership rules. |
| **Try it** | **[Live demo in your browser](https://tavarestn.github.io/kyc-case-dossier/)** (no install): pick a customer, read its dossier and the SQL behind it. |

[![Live demo](docs/demo.gif)](https://tavarestn.github.io/kyc-case-dossier/)

> All data in this repository is **synthetic** and generated with a fixed seed. No real customer,
> company or transaction is used. This is a personal project and is not affiliated with any employer.

## What it produces

![Sample dossier](docs/dossier_preview.png)

For each customer, a Markdown case note ([sample](docs/sample_dossier.md)) with:

| Section | Content |
|---|---|
| Red flags | Rule-based flags with severity and the evidence behind each one |
| Volumes | Inflows and outflows over 30, 60 and 90 days; average monthly inflow against declared turnover |
| Counterparties | Top five by value over 90 days, with country and share of flow |
| Ownership | Declared ownership, owners at or above the 25% UBO threshold, PEP exposure |
| History | Previous reviews and their outcomes |
| Checklist | The questions the analyst still has to answer |

Plus a portfolio-level triage view that ranks every customer by number and severity of flags.

## How it works

```mermaid
flowchart LR
    A[Synthetic generator<br/>customers, owners,<br/>transactions, reviews] --> B[(DuckDB)]
    B --> C[01 volume_windows]
    B --> D[02 top_counterparties]
    B --> E[03 ownership_summary]
    C & D & E --> F[04 risk_flags]
    F --> G[Dossier builder]
    G --> H[Markdown case note]
    G --> I[Streamlit app]
    H -.optional.-> J[LLM summary<br/>facts only, no decision]
```

The transformation layer is plain SQL in [`src/kyc_dossier/sql`](src/kyc_dossier/sql), executed in order
against an in-memory DuckDB database. The same models can be pointed at a warehouse such as Snowflake with
minor dialect changes.

### Red flag rules

| Flag | Severity | Rule (90-day window) |
|---|---|---|
| `TURNOVER_MISMATCH` | High | Average monthly inflow is at least 2x the declared monthly turnover |
| `HIGH_RISK_JURISDICTION` | High | Any flow with a counterparty in a high-risk jurisdiction |
| `PEP_OWNER` | High | A beneficial owner is a politically exposed person |
| `POSSIBLE_STRUCTURING` | Medium | 20+ inbound payments between 85% and 100% of the reporting threshold, from 15+ different senders |
| `OWNERSHIP_GAP` | Medium | Declared ownership adds up to less than 100% |

Every flag carries its evidence as text, so the analyst can verify it in seconds. The indicative rating is
deliberately simple (any high flag means High) because the point is transparency, not a black box.

## Quick start

```bash
git clone https://github.com/tavarestn/kyc-case-dossier.git
cd kyc-case-dossier
pip install -r requirements.txt

cd src
python -m kyc_dossier.cli generate --out ../data/sample      # synthetic data
python -m kyc_dossier.cli overview --data ../data/sample     # triage view
python -m kyc_dossier.cli dossier C0002 --data ../data/sample

cd .. && streamlit run app/streamlit_app.py                  # interactive app
pytest -q                                                    # tests
```

Optional LLM summary (requires `ANTHROPIC_API_KEY`): `kyc_dossier.llm.summarise(markdown)` returns a
120-word neutral summary. The prompt forbids recommending a decision, so accountability stays with the analyst.

## Testing

The generator seeds known scenarios (turnover spike, high-risk corridor, structuring, ownership gap,
PEP owner). The test suite checks that every seeded scenario is detected, that clean customers stay
unflagged, that windows are consistent and that the generator is reproducible.

## Design choices

- **SQL first.** Review logic lives in SQL so compliance and data teams can read and audit it.
- **Explainability over scoring.** Each flag says why it fired.
- **Human in the loop.** The dossier gathers facts; it never approves, rejects or offboards anyone.
- **No real data.** Synthetic data with a fixed seed makes every result reproducible.

## Roadmap

- dbt project with tests and documentation for the same models
- Network view of counterparties shared across customers
- Adverse media and sanctions screening step (see [sanctions-screening-agent](https://github.com/tavarestn/sanctions-screening-agent))

---
Built by **Antonio Tavares**: KYC, financial crime, data and AI automation.
