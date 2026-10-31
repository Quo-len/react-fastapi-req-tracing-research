import os
import json


def split_data():
    base_dir = os.path.dirname(__file__)
    data_dir = os.path.join(base_dir, "data")
    raw_dir = os.path.join(data_dir, "raw")
    gt_dir = os.path.join(data_dir, "ground_truth")

    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(gt_dir, exist_ok=True)

    path_m = os.path.join(data_dir, "dataset_m.json")
    if os.path.exists(path_m):
        with open(path_m, "r", encoding="utf-8") as f:
            dm = json.load(f)

        with open(
            os.path.join(raw_dir, "requirements_m.txt"), "w", encoding="utf-8"
        ) as f:
            current_comp = None
            for r in dm["requirements"]:
                if r["component"] != current_comp:
                    current_comp = r["component"]
                    f.write(f"\n# {current_comp}\n")
                f.write(f"{r['id']}: {r['text']}\n")

        with open(
            os.path.join(gt_dir, "ground_truth_m.json"), "w", encoding="utf-8"
        ) as f:
            json.dump(
                {
                    "ground_truth_pairs": dm["ground_truth_pairs"],
                    "cross_cutting_ids": dm.get("cross_cutting_ids", []),
                },
                f,
                ensure_ascii=False,
                indent=2,
            )

    path_s = os.path.join(data_dir, "dataset_s.json")
    if os.path.exists(path_s):
        with open(path_s, "r", encoding="utf-8") as f:
            ds = json.load(f)

        with open(
            os.path.join(raw_dir, "requirements_s.txt"), "w", encoding="utf-8"
        ) as f:
            current_comp = None
            for r in ds["requirements"]:
                if r["component"] != current_comp:
                    current_comp = r["component"]
                    f.write(f"\n# {current_comp}\n")
                f.write(f"{r['id']}: {r['text']}\n")

        with open(
            os.path.join(gt_dir, "ground_truth_s.json"), "w", encoding="utf-8"
        ) as f:
            json.dump(
                {"ground_truth_pairs": ds["ground_truth_pairs"]},
                f,
                ensure_ascii=False,
                indent=2,
            )

    path_new = os.path.join(data_dir, "new_requirement.json")
    if os.path.exists(path_new):
        with open(path_new, "r", encoding="utf-8") as f:
            dn = json.load(f)
        req = dn["requirement"]
        with open(
            os.path.join(raw_dir, "new_requirement.txt"), "w", encoding="utf-8"
        ) as f:
            f.write(f"# {req['component']}\n")
            f.write(f"{req['id']}: {req['text']}\n")

        with open(
            os.path.join(gt_dir, "ground_truth_impact.json"), "w", encoding="utf-8"
        ) as f:
            json.dump(
                {"expected_impact_pairs": dn["expected_impact_pairs"]},
                f,
                ensure_ascii=False,
                indent=2,
            )

    path_rent = os.path.join(data_dir, "dataset_rent.json")
    if os.path.exists(path_rent):
        with open(path_rent, "r", encoding="utf-8") as f:
            drent = json.load(f)
        with open(
            os.path.join(raw_dir, "requirements_rent.txt"), "w", encoding="utf-8"
        ) as f:
            current_comp = None
            for r in drent["requirements"]:
                if r.get("component") != current_comp:
                    current_comp = r.get("component", "Загальні")
                    f.write(f"\n# {current_comp}\n")
                f.write(f"{r['id']}: {r['text']}\n")

        with open(
            os.path.join(gt_dir, "ground_truth_rent.json"), "w", encoding="utf-8"
        ) as f:
            json.dump(
                {
                    "ground_truth_pairs": drent["ground_truth_pairs"],
                    "cross_cutting_ids": drent.get("cross_cutting_ids", []),
                },
                f,
                ensure_ascii=False,
                indent=2,
            )

    print("Separate raw_data and ground_truth generated successfully!")


if __name__ == "__main__":
    split_data()
