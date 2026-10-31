"""Measure when the snapshot is unfrozen, render tables, and export the research snapshot.
Build figures and verify the manuscript when the thesis sources are available.

    server/venv/Scripts/python.exe server/experiments/run_all.py           # render + verify from the frozen snapshot
    server/venv/Scripts/python.exe server/experiments/run_all.py --force   # deliberately re-measure and replace it

After a deliberate re-measurement create results/final/FROZEN again, then reconcile the thesis.
"""

import argparse
import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
THESIS = ROOT / "docs/masters-thesis"
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from research_audit import main as measure, OUT
from render_audit import main as render
from export_defense import main as export_defense


def charts():
    path = THESIS / "scripts/generate_charts.py"
    if not path.is_file():
        return
    spec = importlib.util.spec_from_file_location("generate_charts", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.main()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="Re-measure even if the snapshot is frozen"
    )
    parser.add_argument(
        "--no-verify",
        action="store_true",
        help="Skip snapshot and manuscript verification",
    )
    args = parser.parse_args()
    if args.force or not (OUT / "FROZEN").exists():
        measure()
    else:
        print(
            f"{OUT} is frozen; using the stored measurements without re-running experiments"
        )
    render()
    charts()
    export_defense()
    if not args.no_verify:
        from verify_audit import main as verify

        verify()
