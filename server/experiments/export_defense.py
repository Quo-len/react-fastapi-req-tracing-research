"""Publish only local research fixtures and measured results to the defense UI.

No database access, private project data or new model inference.
"""

import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from experiments.datasets import (
    build_dataset_small,
    build_dataset_medium,
    build_dataset_english,
    build_dataset_rent,
)
from experiments.snapshot_hashes import snapshot_hash_matches


def main():
    out_dir = Path(
        os.environ.get("AUDIT_OUT_DIR", str(ROOT / "server/experiments/results/final"))
    )
    path = out_dir / "measurements.json"
    measured = json.loads(path.read_text(encoding="utf-8"))
    if not measured.get("completed_utc") or len(measured["timings"]) != 6:
        raise ValueError("Complete the research run before exporting")
    for name, digest in measured["hashes"].items():
        if (
            name.startswith("server/experiments/data/")
            or name == "server/logic/structuring.py"
        ):
            if not snapshot_hash_matches(ROOT / name, digest):
                raise ValueError(f"Research input changed since measurement: {name}")
    cases = {
        "S-prepared": build_dataset_small(),
        "M-prepared": build_dataset_medium(),
        "M-auto": build_dataset_medium(True),
        "Eng-auto": build_dataset_english(),
        "Rent-prepared": build_dataset_rent()[:2],
        "Rent-auto": build_dataset_rent(True)[:2],
    }
    snapshot = {
        key: measured[key]
        for key in [
            "completed_utc",
            "environment",
            "tau_grid",
            "alpha_grid",
            "datasets",
            "impact",
            "ablation",
            "impact_ablation",
            "timings",
        ]
    }
    snapshot["schema_version"] = 1
    snapshot["source_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    snapshot["source_kind"] = "saved_research_measurements"
    for name, (reqs, gt) in cases.items():
        snapshot["datasets"][name]["requirements"] = [r.to_dict() for r in reqs]
        snapshot["datasets"][name]["ground_truth"] = sorted(
            {tuple(sorted(pair)) for pair in gt}
        )
        assert len(reqs) == snapshot["datasets"][name]["n"]
        assert (
            len(snapshot["datasets"][name]["ground_truth"])
            == snapshot["datasets"][name]["positives"]
        )
    out = ROOT / "client/public/research"
    out.mkdir(parents=True, exist_ok=True)
    (out / "evidence.json").write_text(
        json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    (out / "EXPERIMENT_RESULTS.md").write_bytes(
        (out_dir / "EXPERIMENT_RESULTS.md").read_bytes()
    )
    print("Exported verified read-only research fixtures to client/public/research")


if __name__ == "__main__":
    main()
