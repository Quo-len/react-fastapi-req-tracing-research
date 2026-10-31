import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
b_path = ROOT / "server/experiments/results/audit/measurements.json"
a_path = ROOT / "server/experiments/results/evaluation_2026_11_08/measurements.json"

b = json.loads(b_path.read_text(encoding="utf-8"))
a = json.loads(a_path.read_text(encoding="utf-8"))

print(
    "================================================================================"
)
print("             BEFORE vs AFTER EXPERIMENTAL RESULTS COMPARISON                   ")
print(
    "================================================================================"
)

for ds in ["M-prepared", "M-auto", "Eng-auto", "Rent-prepared", "Rent-auto"]:
    print(f"\n--- Dataset: {ds} ---")
    print(
        f"{'Method':<18} | {'Before F1':<10} | {'After F1':<10} | {'Before P':<10} | {'After P':<10} | {'Before R':<10} | {'After R':<10}"
    )
    print("-" * 80)
    for m in [
        "baseline_tfidf",
        "baseline_bert",
        "struct_aoc",
        "struct_rae",
        "hybrid_bert_aoc",
    ]:
        bm = b["datasets"][ds]["methods"][m]["best"]
        am = a["datasets"][ds]["methods"][m]["best"]
        print(
            f"{m:<18} | {bm['f1']:<10.3f} | {am['f1']:<10.3f} | {bm['precision']:<10.3f} | {am['precision']:<10.3f} | {bm['recall']:<10.3f} | {am['recall']:<10.3f}"
        )

print("\n--- Equation (2.1) & (2.3) Reference ---")
for ds in ["M-prepared", "M-auto", "Eng-auto"]:
    print(f"\nDataset: {ds}")
    for eq in ["equation_2_1", "equation_2_3"]:
        beq = b["datasets"][ds].get(eq, {})
        aeq = a["datasets"][ds].get(eq, {})
        print(
            f"  {eq:<15}: Before F1={beq.get('f1', 0):.3f} | After F1={aeq.get('f1', 0):.3f}"
        )

print("\n--- Impact Analysis (Directional Simulation) ---")
for imp in b["impact"]:
    print(f"\nScenario: {imp}")
    for m in ["baseline_tfidf", "baseline_bert", "struct_aoc", "hybrid_bert_aoc"]:
        bm = b["impact"][imp]["methods"][m]
        am = a["impact"][imp]["methods"][m]
        print(
            f"  {m:<18} | Before: IDA={bm.get('ida_percent')}% SSR={bm.get('search_reduction_percent')}% Cand={bm.get('predicted_count')} | After: IDA={am.get('ida_percent')}% SSR={am.get('search_reduction_percent')}% Cand={am.get('predicted_count')}"
        )

print("\n--- Subsystem Grouping (ARI / Homogeneity) ---")
for ds in ["M-prepared", "M-auto"]:
    bg = b["datasets"][ds].get("grouping", {})
    ag = a["datasets"][ds].get("grouping", {})
    print(
        f"Dataset {ds}: Before ARI={bg.get('ari', 0):.3f} | After ARI={ag.get('ari', 0):.3f}"
    )
