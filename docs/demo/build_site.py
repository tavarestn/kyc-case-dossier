"""Build the static in-browser demo into ./site (served by GitHub Pages).

The page loads Pyodide with pandas and DuckDB, then runs the package's own SQL models and dossier
renderer on the synthetic sample data. Nothing is sent to a server.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pkg = ROOT / "src" / "kyc_dossier"
    bundle: dict[str, str] = {"kyc_dossier/__init__.py": ""}
    for name in ("pipeline.py", "render.py"):
        bundle[f"kyc_dossier/{name}"] = (pkg / name).read_text(encoding="utf-8")
    for f in sorted((pkg / "sql").glob("*.sql")):
        bundle[f"kyc_dossier/sql/{f.name}"] = f.read_text(encoding="utf-8")
    for f in sorted((ROOT / "data" / "sample").glob("*.csv")):
        bundle[f"data/{f.name}"] = f.read_text(encoding="utf-8")
    (OUT / "bundle.json").write_text(json.dumps(bundle), encoding="utf-8")
    shutil.copy(ROOT / "docs" / "demo" / "index.html", OUT / "index.html")
    (OUT / ".nojekyll").write_text("")
    print(f"demo written to {OUT} ({len(bundle)} files bundled)")


if __name__ == "__main__":
    main()
