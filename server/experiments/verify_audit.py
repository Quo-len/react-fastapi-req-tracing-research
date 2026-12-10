"""Check the frozen measurements and, when available, the manuscript.

    server/venv/Scripts/python.exe server/experiments/verify_audit.py

Fails when: result arithmetic is inconsistent; a generated table is not present verbatim in
part-4.md; a figure is missing or older than the snapshot; research inputs or core code changed
after the snapshot (SHA-256); a chapter uses a decimal point instead of a comma; a key number
from key_numbers.json is absent from the conclusions; a result number in the introduction or
conclusions (decimal, «N із M», «серед N кандидатів») does not occur in the snapshot.
"""

import json
import os
import re
import sys
from pathlib import Path

try:
    from server.experiments.render_audit import build_tables, key_numbers
    from server.experiments.snapshot_hashes import snapshot_hash_matches
except ModuleNotFoundError:
    from render_audit import build_tables, key_numbers
    from snapshot_hashes import snapshot_hash_matches

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(
    os.environ.get("AUDIT_OUT_DIR", str(ROOT / "server/experiments/results/final"))
)
THESIS = ROOT / "docs"
INPUT = THESIS / "input"  # тексти розділів у Markdown
CHAPTERS = [
    "intro.md",
    "part-1.md",
    "part-2.md",
    "part-3.md",
    "part-4.md",
    "summary.md",
]
FIGURES = ["4-1-f1-comparison.png", "4-2-factor-grid.png", "4-3-runtime.png"]
# Число результату в тексті: десяткова кома, можливий знак мінус (наприклад, 0,471, −0,164, 48,3).
RESULT_NUMBER = re.compile(r"(?<![\d,])−?\d+,\d+(?![\d,])")


def verify_manuscript(r, errors):
    part4 = (INPUT / "part-4.md").read_text(encoding="utf-8")
    for name, tbl in build_tables(r).items():
        if tbl not in part4:
            errors.append(
                f'Table "{name}" in part-4.md differs from the snapshot; copy it from tables.json'
            )
    snapshot_time = (OUT / "measurements.json").stat().st_mtime
    for fig in FIGURES:
        path = THESIS / "figures" / fig
        if not path.exists():
            errors.append(f"Missing figure {fig}")
        elif path.stat().st_mtime < snapshot_time:
            errors.append(
                f"Figure {fig} is older than the snapshot; run generate_charts.py"
            )
        if f"figures/{fig}" not in part4:
            errors.append(f"Figure {fig} is not referenced in part-4.md")

    decimal_point = re.compile(r"(?<![\w.\-/])(?:0\.\d+|\d+\.\d{3,})(?![\w.\-/])")
    for chapter in CHAPTERS:
        text = (INPUT / chapter).read_text(encoding="utf-8")
        text = re.sub(r"\$[^$]*\$", "", text)
        text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
        text = re.sub(r"`[^`]*`", "", text)
        for line_no, line in enumerate(text.splitlines(), 1):
            for m in decimal_point.finditer(line):
                errors.append(f'{chapter}:{line_no}: decimal point in "{m.group(0)}"')
        if "—" in text:
            errors.append(f"{chapter}: long dash is not allowed")

    k = key_numbers(r)
    summary = (INPUT / "summary.md").read_text(encoding="utf-8") + (
        INPUT / "intro.md"
    ).read_text(encoding="utf-8")
    for value in [
        k["F1 M-prepared"]["SBERT + AOC"],
        k["F1 M-prepared"]["SBERT"],
        k["Гібрид 300 вимог, с"],
    ]:
        if value not in summary:
            errors.append(
                f"Key number {value} is missing from the conclusions or introduction"
            )

    # Зворотна перевірка: кожне число результату у вступі й висновках має бути у знімку,
    # щоб застаріле значення (наприклад, після перевимірювання) не лишилося в тексті.
    known_text = "\n".join(build_tables(r).values()) + "\n" + json.dumps(
        k, ensure_ascii=False
    )
    known = set(RESULT_NUMBER.findall(known_text))
    known_counts = set(re.findall(r"\d+ із \d+", known_text))
    known_candidates = set(re.findall(r"кандидатів (\d+)", known_text))
    for chapter in ["intro.md", "summary.md"]:
        text = re.sub(r"\$[^$]*\$", "", (INPUT / chapter).read_text(encoding="utf-8"))
        for line_no, line in enumerate(text.splitlines(), 1):
            for value in RESULT_NUMBER.findall(line):
                if value not in known:
                    errors.append(
                        f'{chapter}:{line_no}: number "{value}" is not in the snapshot'
                    )
            # Пару «середнє ± відхилення» звіряємо цілком: окремі її числа можуть випадково
            # збігтися з іншими результатами (наприклад, 0,118 – це ще й різниця F1).
            for value in re.findall(r"\d+,\d+ ± \d+,\d+", line):
                if value not in known_text:
                    errors.append(
                        f'{chapter}:{line_no}: "{value}" is not in the snapshot'
                    )
            for value in re.findall(r"\d+ із \d+", line):
                if value not in known_counts:
                    errors.append(
                        f'{chapter}:{line_no}: "{value}" is not in the impact results'
                    )
            for value in re.findall(r"серед (\d+) кандидат", line):
                if value not in known_candidates:
                    errors.append(
                        f'{chapter}:{line_no}: "{value}" candidates is not in the impact results'
                    )


def main():
    errors = []
    r = json.loads((OUT / "measurements.json").read_text(encoding="utf-8"))
    assert r.get("completed_utc"), "Measurements are incomplete"
    assert len(r["timings"]) == 6
    for d in r["datasets"].values():
        for method in d["methods"].values():
            for x in method["thresholds"]:
                assert sum(x[k] for k in ["tp", "fp", "fn", "tn"]) == d["pairs"]
                assert x["tp"] + x["fn"] == d["positives"]
                assert x["tp"] + x["fp"] == x["candidates"]
        for x in d["grid"]:
            assert 0 <= x["f1"] <= 1
    for name, d in r["impact"].items():
        for x in d["methods"].values():
            assert x["tp"] + x["fn"] == len(d["expected_pairs"]), name
            assert x["tp"] + x["fp"] == x["predicted_count"], name
    for x in r["timings"]:
        for m in x["methods"].values():
            assert len(m["samples"]) == r.get("timing_repeats", 5)

    for rel, digest in r["hashes"].items():
        path = ROOT / rel
        if not snapshot_hash_matches(path, digest):
            errors.append(f"Changed after the final run: {rel}")

    if THESIS.is_dir():
        verify_manuscript(r, errors)

    result = dict(
        snapshot=(OUT / "measurements.json").as_posix(),
        completed_utc=r["completed_utc"],
        errors=errors,
        status="passed" if not errors else "failed",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
