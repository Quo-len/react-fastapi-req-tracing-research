"""Render thesis tables from the frozen measurement snapshot, without predetermined conclusions.

Tables are produced exactly in the manuscript format (decimal comma, separate «Набір» and
«Режим» columns); verify_audit.py checks that each of them occurs verbatim in part-4.md.
Figures are produced by docs/scripts/generate_charts.py from the same file.
"""

import json
import csv
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(
    os.environ.get("AUDIT_OUT_DIR", str(ROOT / "server/experiments/results/final"))
)
NAMES = {
    "baseline_tfidf": "TF-IDF",
    "baseline_bert": "SBERT",
    "struct_aoc": "AOC",
    "struct_rae": "RAE",
    "hybrid_bert_aoc": "Гібрид SBERT+AOC",
    "hybrid_bert_rae": "Гібрид SBERT+RAE",
}
SHORT = {
    "baseline_tfidf": "TF-IDF",
    "baseline_bert": "SBERT",
    "struct_aoc": "AOC",
    "struct_rae": "RAE",
    "hybrid_bert_aoc": "SBERT + AOC",
    "hybrid_bert_rae": "SBERT + RAE",
}
SPLIT = {
    "S-prepared": ("S", "prepared"),
    "M-prepared": ("M", "prepared"),
    "M-auto": ("M", "auto"),
    "Eng-auto": ("Eng", "auto"),
    "Rent-prepared": ("Rent", "prepared"),
    "Rent-auto": ("Rent", "auto"),
    "M-mod-REQ-S-13": ("M", "prepared"),
}
IMPACT_LABELS = {
    "M-prepared": ("додавання", "REQ-NEW-01"),
    "M-auto": ("додавання", "REQ-NEW-01"),
    "Eng-auto": ("додавання", "NEW-ENG-01"),
    "M-mod-REQ-S-13": ("модифікація", "REQ-S-13"),
}


ABLATION_LABELS = {
    "base": "Базова конфігурація",
    "k_ij = 1": "Без компонентного послаблення",
    "без «дія–умова»": "Без зустрічного доданка «дія–умова»",
    "w_O = 0,35": "Вага об’єктів 0,35",
    "w_O = 0,55": "Вага об’єктів 0,55",
    "w_AC = 0,25": "Вага «дія–умова» 0,25",
    "w_AC = 0,45": "Вага «дія–умова» 0,45",
    "w_A = 0,10": "Вага дій 0,10",
    "w_A = 0,30": "Вага дій 0,30",
    "k_near = 0,75": "Коефіцієнт 0,75 замість 0,85",
    "k_near = 0,95": "Коефіцієнт 0,95 замість 0,85",
    "k_far = 0,05": "Коефіцієнт 0,05 замість 0,15",
    "k_far = 0,25": "Коефіцієнт 0,25 замість 0,15",
    "θ = 0,38": "Поріг об’єктів 0,38",
    "θ = 0,58": "Поріг об’єктів 0,58",
}
IMPACT_ABLATION_LABELS = {
    "base": "Формула (2.10)",
    "без шлюзу (k = 1)": "Без компонентного шлюзу",
    "послаблення за (2.4)": "Послаблення за зразком (2.5)",
    "без GuardLink": "Без оцінки GuardLink",
    "поріг шлюзу 0,32": "Поріг шлюзу 0,32",
    "поріг шлюзу 0,52": "Поріг шлюзу 0,52",
}


def num(x, digits=3):
    return f"{x:.{digits}f}".replace(".", ",").replace("-", "−")


def pct(x):
    return num(x, 1)


def table(headers, rows):
    return "\n".join(
        [
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join(["---"] * len(headers)) + " |",
        ]
        + ["| " + " | ".join(str(v) for v in row) + " |" for row in rows]
    )


def method_rows(d, methods):
    rows = []
    for m in methods:
        b = d["methods"][m]["best"]
        rows.append(
            [
                SHORT[m],
                num(b["tau"], 2),
                b["tp"],
                b["fp"],
                b["fn"],
                num(b["precision"]),
                num(b["recall"]),
                num(b["f1"]),
                pct(100 * b["fdr"]) if b["fdr"] is not None else "—",
            ]
        )
    return rows


def build_tables(r):
    ds = r["datasets"]
    methods = list(NAMES)
    t = {}
    t["datasets"] = table(
        [
            "Набір",
            "Режим",
            "Кількість вимог",
            "Компонентів",
            "Можливих пар",
            "Еталонних зв’язків",
        ],
        [
            [*SPLIT[name], d["n"], len(d["components"]), d["pairs"], d["positives"]]
            for name, d in ds.items()
        ],
    )
    t["transfer"] = table(
        [
            "Метод",
            "τ з M-auto",
            "F1, Eng-auto",
            "F1, Rent-auto",
            "τ з M-prepared",
            "F1, Rent-prepared",
        ],
        [
            [
                NAMES[m],
                num(ds["M-auto"]["methods"][m]["best"]["tau"], 2),
                num(ds["Eng-auto"]["transfer"]["methods"][m]["f1"]),
                num(ds["Rent-auto"]["transfer"]["methods"][m]["f1"]),
                num(ds["M-prepared"]["methods"][m]["best"]["tau"], 2),
                num(ds["Rent-prepared"]["transfer"]["methods"][m]["f1"]),
            ]
            for m in methods
        ],
    )
    header = [
        "Метод",
        "Поріг τ*",
        "TP",
        "FP",
        "FN",
        "Точність P",
        "Повнота R",
        "F1-міра",
        "FDR, %",
    ]
    t["M-prepared"] = table(header, method_rows(ds["M-prepared"], methods))
    t["M-auto"] = table(header, method_rows(ds["M-auto"], methods))
    rows = []
    for name in ["Eng-auto", "Rent-prepared"]:
        for m in ["baseline_bert", "hybrid_bert_aoc", "hybrid_bert_rae"]:
            b = ds[name]["methods"][m]["best"]
            rows.append(
                [
                    *SPLIT[name],
                    SHORT[m],
                    num(b["tau"], 2),
                    num(b["precision"]),
                    num(b["recall"]),
                    num(b["f1"]),
                    pct(100 * b["fdr"]) if b["fdr"] is not None else "—",
                ]
            )
    t["other"] = table(
        [
            "Набір",
            "Режим",
            "Метод",
            "Поріг τ*",
            "Точність P",
            "Повнота R",
            "F1-міра",
            "FDR, %",
        ],
        rows,
    )
    t["cross_dataset"] = table(
        ["Набір", "Режим"] + [SHORT[m] for m in methods],
        [
            [*SPLIT[name]] + [num(d["methods"][m]["best"]["f1"]) for m in methods]
            for name, d in ds.items()
        ],
    )

    def ci(x):
        return f"{num(x['lo'])}–{num(x['hi'])}"

    t["bootstrap"] = table(
        [
            "Набір",
            "Режим",
            "SBERT",
            "SBERT + AOC",
            "SBERT + RAE",
            "Різниця SBERT + AOC і SBERT",
        ],
        [
            [
                *SPLIT[name],
                ci(d["bootstrap"]["methods"]["baseline_bert"]),
                ci(d["bootstrap"]["methods"]["hybrid_bert_aoc"]),
                ci(d["bootstrap"]["methods"]["hybrid_bert_rae"]),
                f"{num(d['bootstrap']['diff']['hybrid_bert_aoc-baseline_bert']['lo'])}…{num(d['bootstrap']['diff']['hybrid_bert_aoc-baseline_bert']['hi'])}",
            ]
            for name, d in ds.items()
        ],
    )
    ab = r["ablation"]
    groups = [
        ("Базова конфігурація", ["base"]),
        ("Без компонентного послаблення", ["k_ij = 1"]),
        ("Без зустрічного доданка «дія–умова»", ["без «дія–умова»"]),
        (
            "Ваги полів змінено на 0,10",
            [
                "w_O = 0,35",
                "w_O = 0,55",
                "w_AC = 0,25",
                "w_AC = 0,45",
                "w_A = 0,10",
                "w_A = 0,30",
            ],
        ),
        (
            "Коефіцієнти 0,85 і 0,15 змінено на 0,10",
            ["k_near = 0,75", "k_near = 0,95", "k_far = 0,05", "k_far = 0,25"],
        ),
        ("Поріг об’єктів 0,38", ["θ = 0,38"]),
        ("Поріг об’єктів 0,58", ["θ = 0,58"]),
    ]

    def span(values, digits):
        lo, hi = min(values), max(values)
        return (
            num(lo, digits)
            if abs(hi - lo) < 1e-9
            else f"{num(lo, digits)}–{num(hi, digits)}"
        )

    rows = []
    for label, keys in groups:
        row = [label]
        for name in ["M-prepared", "M-auto"]:
            sel = [a["best"] for a in ab[name] if a["variant"] in keys]
            row += [span([b["tau"] for b in sel], 2), span([b["f1"] for b in sel], 3)]
        rows.append(row)
    t["ablation"] = table(
        [
            "Варіант гібрида SBERT + AOC",
            "τ*, M-prepared",
            "F1, M-prepared",
            "τ*, M-auto",
            "F1, M-auto",
        ],
        rows,
    )
    t["impact"] = table(
        [
            "Набір",
            "Режим",
            "Сценарій",
            "Метод",
            "Кандидатів",
            "TP",
            "FP",
            "FN",
            "IR, %",
            "SSR, %",
        ],
        [
            [
                *SPLIT[name],
                IMPACT_LABELS[name][0],
                SHORT[m],
                x["predicted_count"],
                x["tp"],
                x["fp"],
                x["fn"],
                pct(x["ida"] * 100),
                pct(x["search_reduction_percent"]),
            ]
            for name, d in r["impact"].items()
            for m, x in d["methods"].items()
        ],
    )
    order = ["M-prepared", "M-mod-REQ-S-13", "M-auto", "Eng-auto"]
    cols = {
        "M-prepared": "M-prepared, додавання",
        "M-mod-REQ-S-13": "M-prepared, модифікація",
        "M-auto": "M-auto, додавання",
        "Eng-auto": "Eng-auto, додавання",
    }
    variants = [
        v["variant"]
        for v in r["impact_ablation"]["M-prepared"]
        if v["method"] == "hybrid_bert_aoc"
    ]
    rows = []
    for v in variants:
        row = [IMPACT_ABLATION_LABELS[v]]
        for name in order:
            x = next(
                y
                for y in r["impact_ablation"][name]
                if y["variant"] == v and y["method"] == "hybrid_bert_aoc"
            )
            row.append(f"{x['tp']} із {x['tp'] + x['fn']}, {x['predicted_count']}")
        rows.append(row)
    t["impact_ablation"] = table(
        ["Варіант оцінки впливу"] + [cols[n] for n in order], rows
    )
    rows = []
    for x in r["timings"]:
        m = x["methods"]
        rows.append(
            [x["n"], x["pairs"]]
            + [
                f"{num(m[k]['mean'])} ± {num(m[k]['sd'])}"
                for k in ["baseline_tfidf", "baseline_bert", "hybrid_bert_aoc"]
            ]
            + [num(m["hybrid_bert_aoc"]["max"])]
        )
    t["timings"] = table(
        [
            "N",
            "Пар",
            "TF-IDF, с",
            "SBERT, с",
            "Гібрид SBERT + AOC, с",
            "Найдовший повтор гібрида, с",
        ],
        rows,
    )
    return t


def key_numbers(r):
    """Numbers quoted in running text (intro, chapter 4, conclusions)."""
    ds, imp = r["datasets"], r["impact"]
    mp = ds["M-prepared"]["methods"]
    f1 = {m: mp[m]["best"]["f1"] for m in mp}
    t300 = r["timings"][-1]["methods"]["hybrid_bert_aoc"]
    t60 = r["timings"][1]["methods"]["hybrid_bert_aoc"]
    t100 = r["timings"][2]["methods"]["hybrid_bert_aoc"]
    k = {
        "F1 M-prepared": {SHORT[m]: num(v) for m, v in f1.items()},
        "Приріст гібрида проти SBERT, %": pct(
            100 * (f1["hybrid_bert_aoc"] / f1["baseline_bert"] - 1)
        ),
        "Приріст гібрида проти TF-IDF, %": pct(
            100 * (f1["hybrid_bert_aoc"] / f1["baseline_tfidf"] - 1)
        ),
        "FDR M-prepared, %": {SHORT[m]: pct(100 * mp[m]["best"]["fdr"]) for m in mp},
        "Гібрид 300 вимог, с": f"{num(t300['mean'])} ± {num(t300['sd'])}",
        "Гібрид 300 вимог, діапазон повторів, с": f"{num(t300['min'])}–{num(t300['max'])}",
        "Гібрид 100 вимог, с": f"{num(t100['mean'])} ± {num(t100['sd'])}",
        "Гібрид 60 вимог, найдовший повтор, с": num(t60["max"]),
        "Вплив": {
            name: {
                SHORT[
                    m
                ]: f"{x['tp']} із {x['tp'] + x['fn']}, кандидатів {x['predicted_count']}, "
                f"IR {pct(100 * x['ida'])}, SSR {pct(x['search_reduction_percent'])}, P {pct(100 * x['precision'])}"
                for m, x in d["methods"].items()
            }
            for name, d in imp.items()
        },
        # Нижче – числа для слайдів презентації (docs/presentation читає їх із key_numbers.json).
        "Набори": {
            name: {
                "Вимог": d["n"],
                "Компонентів": len(d["components"]),
                "Еталонних зв’язків": d["positives"],
            }
            for name, d in ds.items()
        },
        "Різниця F1 гібрида і SBERT, M-prepared": num(
            f1["hybrid_bert_aoc"] - f1["baseline_bert"]
        ),
        "F1 за наборами": {
            name: {SHORT[m]: num(d["methods"][m]["best"]["f1"]) for m in NAMES}
            for name, d in ds.items()
        },
        "Інтервал різниці F1 гібрида і SBERT": {
            name: {
                "від": num(d["bootstrap"]["diff"]["hybrid_bert_aoc-baseline_bert"]["lo"]),
                "до": num(d["bootstrap"]["diff"]["hybrid_bert_aoc-baseline_bert"]["hi"]),
            }
            for name, d in ds.items()
        },
        "Внесок складових, F1 M-prepared": {
            ABLATION_LABELS[a["variant"]]: num(a["best"]["f1"])
            for a in r["ablation"]["M-prepared"]
            if a["variant"] in ("base", "k_ij = 1", "без «дія–умова»")
        },
        "Середній час, с": {
            "N": [x["n"] for x in r["timings"]],
            **{
                SHORT[m]: [num(x["methods"][m]["mean"]) for x in r["timings"]]
                for m in ["baseline_tfidf", "baseline_bert", "hybrid_bert_aoc"]
            },
        },
    }
    return k


def main():
    r = json.loads((OUT / "measurements.json").read_text(encoding="utf-8"))
    assert "completed_utc" in r, "Wait until measurements finish"
    t = build_tables(r)
    (OUT / "tables.json").write_text(
        json.dumps(t, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    k = key_numbers(r)
    (OUT / "key_numbers.json").write_text(
        json.dumps(k, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    report = [
        "# Фінальні результати експериментів",
        f"Джерело: `{(OUT.relative_to(ROOT) if OUT.is_relative_to(ROOT) else OUT).as_posix()}/measurements.json`, запуск завершено {r['completed_utc']}. "
        "Усі оптимуми обмежені дослідженою сіткою. Пороги порівняльних таблиць підібрано на тих самих наборах; "
        "окремо наведено перенесення порогів без налаштування на цільовій розмітці. "
        "SSR характеризує скорочення кількості кандидатів, а не виміряний час роботи людини.",
        "Середовище: " + json.dumps(r["environment"], ensure_ascii=False),
        "## Числа для тексту",
        "```json\n" + json.dumps(k, ensure_ascii=False, indent=2) + "\n```",
    ]
    for name, s in t.items():
        report.extend(["## " + name, s])
    (OUT / "EXPERIMENT_RESULTS.md").write_text(
        "\n\n".join(report) + "\n", encoding="utf-8"
    )
    with (OUT / "factor_grid.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=["dataset"] + list(r["datasets"]["M-prepared"]["grid"][0])
        )
        w.writeheader()
        for name, d in r["datasets"].items():
            w.writerows(dict(dataset=name, **x) for x in d["grid"])
    print(
        "Rendered tables.json, key_numbers.json, EXPERIMENT_RESULTS.md and factor_grid.csv in",
        OUT,
    )


if __name__ == "__main__":
    main()
