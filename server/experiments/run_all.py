"""Run the reproducible research protocol and render measured results.

Run from the repository root with server/venv/Scripts/python.exe.
Prepared and automatically extracted fields are always evaluated separately.
"""
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'server'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from server.experiments.research_audit import main as measure
    from server.experiments.render_audit import main as render
    from server.experiments.export_defense import main as export_defense
except ModuleNotFoundError:
    from research_audit import main as measure
    from render_audit import main as render
    from export_defense import main as export_defense

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing-only", action="store_true",
                        help="Repeat timings using the existing measurement artifact")
    parser.parse_args()
    measure()
    render()
    export_defense()
