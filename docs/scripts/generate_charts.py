"""Build every chapter-4 figure from the frozen snapshot server/experiments/results/final/measurements.json.

Figures and tables share one source file, so they cannot drift apart. Decimal separator is a comma.
    server/venv/Scripts/python.exe docs/scripts/generate_charts.py
"""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(os.environ.get("AUDIT_OUT_DIR", str(ROOT / 'server/experiments/results/final')))
os.environ.setdefault('MPLCONFIGDIR', str(SRC / '.matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np

FIG_DIR = ROOT / 'docs/figures'
FIGURES = ['4-1-f1-comparison.png', '4-2-factor-grid.png', '4-3-runtime.png']
METHODS = ['baseline_tfidf', 'struct_rae', 'struct_aoc', 'baseline_bert', 'hybrid_bert_rae', 'hybrid_bert_aoc']
LABELS = ['TF-IDF', 'RAE', 'AOC', 'SBERT', 'Гібрид\nSBERT + RAE', 'Гібрид\nSBERT + AOC']


def c(x, digits=3):
    return f'{x:.{digits}f}'.replace('.', ',')


def comma_axis(ax, axis='y', digits=1):
    fmt = FuncFormatter(lambda v, _: c(v, digits))
    (ax.yaxis if axis == 'y' else ax.xaxis).set_major_formatter(fmt)


def main():
    r = json.loads((SRC / 'measurements.json').read_text(encoding='utf-8'))
    assert r.get('completed_utc'), 'Measurements are incomplete'
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    for stale in FIG_DIR.iterdir():
        if stale.name not in FIGURES:
            stale.unlink()
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11})
    mp = r['datasets']['M-prepared']['methods']

    # Figure 4.1: F1 on M-prepared
    f1 = [mp[m]['best']['f1'] for m in METHODS]
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    colors = ['#94a3b8', '#94a3b8', '#93c5fd', '#60a5fa', '#a5b4fc', '#2563eb']
    bars = ax.bar(LABELS, f1, color=colors, width=0.58, edgecolor='#1e293b', linewidth=0.8)
    ax.set_ylabel('F1-міра (набір M-prepared)', fontsize=12)
    ax.set_ylim(0, max(f1) * 1.2)
    comma_axis(ax, digits=1)
    ax.grid(axis='y', linestyle='--', alpha=0.4)
    for bar, val in zip(bars, f1):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.01, c(val), ha='center', va='bottom', fontweight='bold')
    fig.tight_layout()
    fig.savefig(FIG_DIR / FIGURES[0], dpi=220)
    plt.close(fig)

    # Figure 4.2: F1(α, τ) heat map on M-prepared
    grid = r['datasets']['M-prepared']['grid']
    taus, alphas = r['tau_grid'], r['alpha_grid']
    z = np.array([[next(x['f1'] for x in grid if x['alpha'] == a and x['tau'] == t) for t in taus] for a in alphas])
    fig, ax = plt.subplots(figsize=(9, 4.2))
    im = ax.imshow(z, origin='lower', aspect='auto', cmap='viridis', vmin=0, vmax=max(0.5, z.max()))
    ax.set_xticks(range(len(taus)), [c(t, 2) for t in taus], rotation=60, fontsize=9)
    ax.set_yticks(range(len(alphas)), [c(a, 1) for a in alphas])
    ax.set_xlabel('Поріг відсікання τ')
    ax.set_ylabel('Баланс α')
    for i in range(len(alphas)):
        for j in range(len(taus)):
            ax.text(j, i, c(z[i, j], 2), ha='center', va='center', fontsize=6.5,
                    color='white' if z[i, j] < 0.3 else 'black')
    cb = fig.colorbar(im, ax=ax, label='F1-міра')
    cb.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: c(v, 1)))
    fig.tight_layout()
    fig.savefig(FIG_DIR / FIGURES[1], dpi=220)
    plt.close(fig)

    # Figure 4.3: runtime, mean ± sample SD (ddof=1) over five repeats
    ns = [row['n'] for row in r['timings']]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    for key, label, color, marker in [('baseline_tfidf', 'TF-IDF', '#64748b', 's'),
                                      ('baseline_bert', 'SBERT', '#3b82f6', '^'),
                                      ('hybrid_bert_aoc', 'Гібрид SBERT + AOC', '#1d4ed8', 'o')]:
        ax.errorbar(ns, [row['methods'][key]['mean'] for row in r['timings']],
                    yerr=[row['methods'][key]['sd'] for row in r['timings']], label=label, color=color,
                    marker=marker, capsize=4, capthick=1.2, linewidth=1.5, markersize=6)
    ax.axhline(5, color='#dc2626', linestyle='--', linewidth=1, label='Критерій 5 с')
    ax.set_xlabel('Кількість вимог N у специфікації', fontsize=12)
    ax.set_ylabel('Середній час обчислювального ядра, с', fontsize=12)
    ax.set_xticks(ns)
    comma_axis(ax, digits=1)
    ax.grid(alpha=0.3, linestyle='--')
    ax.legend(fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG_DIR / FIGURES[2], dpi=220)
    plt.close(fig)
    print('Figures regenerated from', SRC / 'measurements.json')


if __name__ == '__main__':
    main()
