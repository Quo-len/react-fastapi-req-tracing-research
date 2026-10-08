"""Run the reproducible research protocol and render measured results.

Run from the repository root with server/venv/Scripts/python.exe.
Prepared and automatically extracted fields are always evaluated separately.
"""
import argparse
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
