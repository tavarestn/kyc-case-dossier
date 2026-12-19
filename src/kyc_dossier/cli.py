"""Command line entry point.

    python -m kyc_dossier.cli generate --out data/sample
    python -m kyc_dossier.cli overview --data data/sample
    python -m kyc_dossier.cli dossier C0002 --data data/sample --out docs/sample_dossier.md
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from .generate import GeneratorConfig, write_csv
from .pipeline import DossierPipeline
from .render import to_markdown

DEFAULT_AS_OF = GeneratorConfig().as_of


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="kyc_dossier")
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="create synthetic CSVs")
    g.add_argument("--out", default="data/sample")
    g.add_argument("--customers", type=int, default=40)
    g.add_argument("--seed", type=int, default=42)

    for name in ("overview", "dossier"):
        s = sub.add_parser(name)
        s.add_argument("--data", default="data/sample")
        s.add_argument("--as-of", default=DEFAULT_AS_OF.isoformat())
        if name == "dossier":
            s.add_argument("customer_id")
            s.add_argument("--out")

    a = p.parse_args(argv)
    if a.cmd == "generate":
        path = write_csv(a.out, GeneratorConfig(n_customers=a.customers, seed=a.seed))
        print(f"Synthetic data written to {path}")
        return

    pipe = DossierPipeline.from_csv(a.data, date.fromisoformat(a.as_of))
    if a.cmd == "overview":
        print(pipe.portfolio_overview().to_string(index=False))
    else:
        md = to_markdown(pipe.build(a.customer_id))
        if a.out:
            Path(a.out).write_text(md)
            print(f"Dossier written to {a.out}")
        else:
            print(md)


if __name__ == "__main__":
    main()
