"""
Рисунки статті з замороженого прогону server/experiments/results/final/measurements.json.
Нових вимірювань не виконує: лише читає первинні дані й будує графіки.

  figures/fig1_bootstrap_diff.png – 95-відсоткові бутстреп-інтервали різниці F1-міри
                                    гібрида SBERT + AOC і SBERT (та SBERT + RAE) на шести наборах;
  figures/fig2_threshold_curves.png – залежність F1-міри гібрида SBERT + AOC від порогу τ на наборах.

Запуск:  python scripts/generate_charts.py
"""

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ARTICLE_DIR = os.path.dirname(SCRIPT_DIR)
PROJECT_ROOT = os.path.abspath(os.path.join(ARTICLE_DIR, "..", "..", ".."))
MEASUREMENTS = os.path.join(PROJECT_ROOT, "server", "experiments", "results", "final", "measurements.json")
FIG_DIR = os.path.join(ARTICLE_DIR, "figures")

DATASETS = ["S-prepared", "M-prepared", "M-auto", "Eng-auto", "Rent-prepared", "Rent-auto"]

plt.rcParams.update({
    "font.family": "Times New Roman",
    "font.size": 12,
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.8,
})


def comma(x, digits=2):
    return f"{x:.{digits}f}".replace(".", ",").replace("-", "−")


def fig_bootstrap(data):
    rows = []
    for name in DATASETS:
        diff = data["datasets"][name]["bootstrap"]["diff"]
        rows.append((name, diff["hybrid_bert_aoc-baseline_bert"], diff["hybrid_bert_aoc-hybrid_bert_rae"]))

    fig, ax = plt.subplots(figsize=(7.6, 4.0), dpi=220)
    ys = list(range(len(rows)))[::-1]
    for y, (name, d_sbert, d_rae) in zip(ys, rows):
        significant = d_sbert["lo"] > 0
        color = "#1d4ed8" if significant else "#64748b"
        ax.plot([d_sbert["lo"], d_sbert["hi"]], [y + 0.13] * 2, color=color, lw=2.6, solid_capstyle="butt")
        ax.plot(d_sbert["mean"], y + 0.13, "o", color=color, ms=6.5, zorder=3)
        ax.plot([d_rae["lo"], d_rae["hi"]], [y - 0.13] * 2, color="#d97706", lw=1.6, ls=(0, (4, 2)))
        ax.plot(d_rae["mean"], y - 0.13, "s", color="#d97706", ms=5, zorder=3)
    ax.axvline(0, color="#111111", lw=0.9)
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rows])
    ax.set_xlabel("Різниця F1-міри (бутстреп, 1000 вибірок за парами)")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: comma(v, 2)))
    ax.grid(axis="x", ls="--", alpha=0.35)
    handles = [
        plt.Line2D([], [], color="#1d4ed8", lw=2.6, marker="o", label="SBERT + AOC − SBERT"),
        plt.Line2D([], [], color="#d97706", lw=1.6, ls=(0, (4, 2)), marker="s", label="SBERT + AOC − SBERT + RAE"),
    ]
    ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=10.5, frameon=False)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    fig.tight_layout()
    path = os.path.join(FIG_DIR, "fig1_bootstrap_diff.png")
    fig.savefig(path)
    plt.close(fig)
    return path


def fig_thresholds(data):
    styles = {
        "M-prepared": ("#1d4ed8", "o", "-"),
        "M-auto": ("#0891b2", "s", "-"),
        "Rent-prepared": ("#16a34a", "^", "--"),
        "Eng-auto": ("#dc2626", "D", ":"),
    }
    fig, ax = plt.subplots(figsize=(7.6, 4.0), dpi=220)
    for name, (color, marker, ls) in styles.items():
        th = [t for t in data["datasets"][name]["methods"]["hybrid_bert_aoc"]["thresholds"] if t["tau"] <= 0.7001]
        taus = [t["tau"] for t in th]
        f1 = [t["f1"] for t in th]
        ax.plot(taus, f1, ls=ls, color=color, lw=1.6, marker=marker, ms=4, label=name)
        best = max(th, key=lambda t: t["f1"])
        ax.plot(best["tau"], best["f1"], marker="*", color=color, ms=14, mec="#111111", mew=0.6, zorder=4)
    ax.axvline(0.40, color="#555555", lw=0.9, ls="--")
    ax.text(0.405, 0.015, "τ = 0,40 (M-auto)", fontsize=10, color="#333333")
    ax.set_xlabel("Поріг τ")
    ax.set_ylabel("F1-міра гібрида SBERT + AOC")
    ax.set_xlim(0.08, 0.72)
    ax.set_ylim(0, 0.52)
    fmt = matplotlib.ticker.FuncFormatter(lambda v, _: comma(v, 2))
    ax.xaxis.set_major_formatter(fmt)
    ax.yaxis.set_major_formatter(fmt)
    ax.grid(ls="--", alpha=0.35)
    ax.legend(loc="upper left", fontsize=10.5)
    fig.tight_layout()
    path = os.path.join(FIG_DIR, "fig2_threshold_curves.png")
    fig.savefig(path)
    plt.close(fig)
    return path


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(FIG_DIR, exist_ok=True)
    with open(MEASUREMENTS, encoding="utf-8") as f:
        data = json.load(f)
    print("Збережено:", fig_bootstrap(data))
    print("Збережено:", fig_thresholds(data))


if __name__ == "__main__":
    main()
