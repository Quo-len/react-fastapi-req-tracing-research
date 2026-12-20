import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import json
from pathlib import Path

script_dir = Path(__file__).resolve().parent
article_dir = script_dir.parent
project_root = article_dir.parents[2]

out_dir = article_dir / 'figures'
out_dir.mkdir(parents=True, exist_ok=True)

# -------------------------------------------------------------------------
# Figure 1: F1-score comparison across methods
# -------------------------------------------------------------------------
fig1_path = out_dir / 'fig1_f1_comparison.png'

method_labels = ['TF-IDF', 'RAE', 'AOC', 'SBERT', 'Гібрид\n(SBERT+AOC)']
f1_scores = [0.272, 0.283, 0.339, 0.353, 0.471]

f1_tfidf = 0.272
f1_bert = 0.353
f1_hybrid = 0.471

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11})

fig, ax = plt.subplots(figsize=(7.5, 4.3), dpi=220)
colors = ['#94a3b8', '#94a3b8', '#93c5fd', '#60a5fa', '#2563eb']
bars = ax.bar(method_labels, f1_scores, color=colors, width=0.55, edgecolor='#1e293b', linewidth=0.8)

ax.set_ylabel('F1-міра', fontsize=12)
ax.set_ylim(0, 0.58)
ax.grid(axis='y', linestyle='--', alpha=0.4)

for bar, val in zip(bars, f1_scores):
    ax.text(bar.get_x() + bar.get_width() / 2.0, val + 0.012, f'{val:.3f}', ha='center', va='bottom', fontweight='bold', fontsize=11)

ax.annotate('+33,4% проти SBERT\n+73,0% проти TF-IDF',
            xy=(4, f1_hybrid), xytext=(2.2, 0.50),
            arrowprops=dict(arrowstyle="->", color='#1d4ed8', lw=1.5),
            fontsize=10.5, fontweight='bold', color='#1d4ed8',
            bbox=dict(boxstyle="round,pad=0.35", fc="#eff6ff", ec="#bfdbfe", lw=1.2))

fig.tight_layout()
fig.savefig(fig1_path)
plt.close(fig)
print(f"Chart 1 saved successfully: {fig1_path}")

# -------------------------------------------------------------------------
# Figure 2: Runtime scalability across N (measurements.json)
# -------------------------------------------------------------------------
fig2_path = out_dir / 'fig2_runtime.png'
json_path = project_root / 'server/experiments/results/audit/measurements.json'

with open(json_path, encoding='utf-8') as f:
    d = json.load(f)

ns = [row['n'] for row in d['timings']]

tfidf_means = [row['methods']['baseline_tfidf']['mean'] for row in d['timings']]
tfidf_sds   = [row['methods']['baseline_tfidf']['sd'] for row in d['timings']]

bert_means  = [row['methods']['baseline_bert']['mean'] for row in d['timings']]
bert_sds    = [row['methods']['baseline_bert']['sd'] for row in d['timings']]

hyb_means   = [row['methods']['hybrid_bert_aoc']['mean'] for row in d['timings']]
hyb_sds     = [row['methods']['hybrid_bert_aoc']['sd'] for row in d['timings']]

fig, ax = plt.subplots(figsize=(8, 4.6), dpi=220)

ax.errorbar(ns, tfidf_means, yerr=tfidf_sds, label='TF-IDF', color='#64748b', marker='s',
            capsize=4, capthick=1.2, linewidth=1.6, markersize=6)
ax.errorbar(ns, bert_means, yerr=bert_sds, label='SBERT', color='#ea580c', marker='^',
            capsize=4, capthick=1.2, linewidth=1.6, markersize=6)
ax.errorbar(ns, hyb_means, yerr=hyb_sds, label='Гібрид (SBERT + AOC)', color='#16a34a', marker='o',
            capsize=4, capthick=1.2, linewidth=1.8, markersize=6.5)

ax.set_xlabel('Кількість вимог N у специфікації', fontsize=12)
ax.set_ylabel('Середній час розрахунку ядра, с', fontsize=12)
ax.set_xticks(ns)
ax.grid(alpha=0.35, linestyle='--')
ax.legend(fontsize=10.5, loc='upper left')

ax.annotate('4,51 ± 0,53 с\n(N = 300)',
            xy=(300, hyb_means[-1]), xytext=(240, 3.6),
            arrowprops=dict(arrowstyle='->', color='#15803d', lw=1.3),
            fontsize=10, fontweight='bold', color='#15803d',
            bbox=dict(boxstyle='round,pad=0.3', fc='#f0fdf4', ec='#86efac', lw=1))

fig.tight_layout()
fig.savefig(fig2_path)
fig.savefig(project_root / 'docs/figures/4-3-runtime.png')
fig.savefig(project_root / 'docs/figures/4-3-runtime.svg')
plt.close(fig)
print(f"Chart 2 saved successfully: {fig2_path}")
