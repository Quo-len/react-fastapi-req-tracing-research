"""Reproducible thesis measurements. No database writes or automatic hypothesis verdicts.

Run from the repository root:
    server/venv/Scripts/python.exe server/experiments/run_all.py

The final, frozen snapshot lives in server/experiments/results/final/. A directory that
contains a FROZEN file is never overwritten: quality metrics are deterministic, but timing
repeats differ between runs in the second decimal place, so the thesis is reconciled
against one fixed snapshot only. Use AUDIT_OUT_DIR=<dir> for exploratory runs, or
--force to deliberately replace the frozen snapshot. --timings-only re-measures only the
runtime series of a frozen snapshot and keeps every quality metric unchanged.
"""
import os
os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'server'))
import json
import hashlib
import platform
import statistics
import importlib.metadata
from datetime import datetime, timezone
import numpy as np
from experiments.datasets import (build_dataset_small, build_dataset_medium,
    build_dataset_english, build_dataset_rent, build_dataset_large,
    RequirementItem, NEW_REQUIREMENT, EXPECTED_IMPACT_PAIRS)
from experiments.engine import ExperimentEngine, normalize_pair

FINAL_DIR = ROOT / 'server/experiments/results/final'
OUT = Path(os.environ.get("AUDIT_OUT_DIR", str(FINAL_DIR)))
METHODS = ['baseline_tfidf', 'baseline_bert', 'struct_aoc', 'struct_rae', 'hybrid_bert_aoc', 'hybrid_bert_rae']
IMPACT_METHODS = ['baseline_tfidf', 'baseline_bert', 'struct_aoc', 'hybrid_bert_aoc']
TAUS = [round(i / 100, 2) for i in range(10, 91, 5)]
ALPHAS = [round(i / 10, 1) for i in range(0, 11, 2)]
ALPHA = 0.6
IMPACT_TAU = 0.42
BOOTSTRAP_SAMPLES = 1000
TIMING_REPEATS = 100
BOOTSTRAP_SEED = 20261126
MANIFEST = ['server/experiments/research_audit.py', 'server/experiments/engine.py',
            'server/experiments/datasets.py', 'server/logic/structuring.py',
            'server/logic/tracing.py', 'server/logic/core_tracing.py', 'server/logic/importer.py']

PAIRWISE_ABLATION = [
    ('base', {}),
    ('k_ij = 1', {'use_k': False}),
    ('без «дія–умова»', {'use_ac': False}),
    ('w_O = 0,35', {'w_obj': .35, 'w_ac': .35 + .05, 'w_act': .20 + .05}),
    ('w_O = 0,55', {'w_obj': .55, 'w_ac': .35 - .05, 'w_act': .20 - .05}),
    ('w_AC = 0,25', {'w_ac': .25, 'w_obj': .45 + .05, 'w_act': .20 + .05}),
    ('w_AC = 0,45', {'w_ac': .45, 'w_obj': .45 - .05, 'w_act': .20 - .05}),
    ('w_A = 0,10', {'w_act': .10, 'w_obj': .45 + .05, 'w_ac': .35 + .05}),
    ('w_A = 0,30', {'w_act': .30, 'w_obj': .45 - .05, 'w_ac': .35 - .05}),
    ('k_near = 0,75', {'k_near': .75}),
    ('k_near = 0,95', {'k_near': .95}),
    ('k_far = 0,05', {'k_far': .05}),
    ('k_far = 0,25', {'k_far': .25}),
    ('θ = 0,38', {'theta': .38}),
    ('θ = 0,58', {'theta': .58}),
]
IMPACT_ABLATION = [
    ('base', {}, True),
    ('без шлюзу (k = 1)', {'gate': 'none'}, True),
    ('послаблення за (2.4)', {'gate': 'attenuate'}, True),
    ('без GuardLink', {}, False),
    ('поріг шлюзу 0,32', {'gate_threshold': .32}, True),
    ('поріг шлюзу 0,52', {'gate_threshold': .52}, True),
]


def evaluate(scores, reqs, gt, tau):
    ids = {r.id for r in reqs}
    assert len(ids) == len(reqs), 'Duplicate requirement IDs'
    assert all(u in ids and v in ids and u != v for u, v in gt), 'Invalid ground truth'
    truth = {normalize_pair(u, v) for u, v in gt}
    pred = {normalize_pair(reqs[i].id, reqs[j].id)
            for i in range(len(reqs)) for j in range(i + 1, len(reqs)) if scores[i, j] >= tau}
    tp, fp, fn = len(pred & truth), len(pred - truth), len(truth - pred)
    tn = len(reqs) * (len(reqs) - 1) // 2 - tp - fp - fn
    return dict(tau=tau, tp=tp, fp=fp, fn=fn, tn=tn, candidates=len(pred),
                precision=tp / len(pred) if pred else 0,
                recall=tp / len(truth) if truth else 0,
                f1=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0,
                fdr=fp / len(pred) if pred else None)


def best(rows):
    return max(rows, key=lambda r: (r['f1'], -r['tau']))


def pair_vectors(scores, reqs, gt, tau):
    """Boolean truth/prediction vectors over all unordered pairs (upper triangle)."""
    n = len(reqs)
    iu = np.triu_indices(n, 1)
    truth_set = {normalize_pair(u, v) for u, v in gt}
    truth = np.array([normalize_pair(reqs[i].id, reqs[j].id) in truth_set for i, j in zip(*iu)])
    return truth, scores[iu] >= tau


def bootstrap(name, data, matrices, reqs, gt):
    """Pair bootstrap at the calibrated τ (τ is not re-selected inside a resample)."""
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    n_pairs = data['pairs']
    idx = rng.integers(0, n_pairs, size=(BOOTSTRAP_SAMPLES, n_pairs))
    f1s = {}
    for method in METHODS:
        truth, pred = pair_vectors(matrices[method], reqs, gt, data['methods'][method]['best']['tau'])
        t, p = truth[idx], pred[idx]
        tp = (t & p).sum(1); fp = (~t & p).sum(1); fn = (t & ~p).sum(1)
        denom = 2 * tp + fp + fn
        f1s[method] = np.where(denom > 0, 2 * tp / np.maximum(denom, 1), 0.0)
    out = dict(samples=BOOTSTRAP_SAMPLES, seed=BOOTSTRAP_SEED, unit='pair', level=0.95, methods={}, diff={})
    for method, v in f1s.items():
        out['methods'][method] = dict(mean=float(v.mean()), sd=float(v.std(ddof=1)),
                                      lo=float(np.percentile(v, 2.5)), hi=float(np.percentile(v, 97.5)))
    for a, b in [('hybrid_bert_aoc', 'baseline_bert'), ('hybrid_bert_aoc', 'hybrid_bert_rae'),
                 ('hybrid_bert_aoc', 'baseline_tfidf')]:
        d = f1s[a] - f1s[b]
        out['diff'][f'{a}-{b}'] = dict(mean=float(d.mean()), lo=float(np.percentile(d, 2.5)),
                                       hi=float(np.percentile(d, 97.5)), share_positive=float((d > 0).mean()))
    return out


def measure_timings(engine, report, save):
    report['timings'] = []
    large = build_dataset_large()
    methods = ['baseline_tfidf', 'baseline_bert', 'hybrid_bert_aoc']
    for size in [20, 60, 100, 150, 200, 300]:
        reqs = large[:size]
        times = {m: [] for m in methods}
        for m in methods:
            engine.run_method(reqs, m, .45, ALPHA)
        for repeat in range(TIMING_REPEATS):
            for m in methods[repeat % 3:] + methods[:repeat % 3]:
                times[m].append(engine.run_method(reqs, m, .45, ALPHA).execution_time)
        row = dict(n=size, pairs=size * (size - 1) // 2, methods={m: dict(samples=v,
            mean=statistics.mean(v), sd=statistics.stdev(v), variance=statistics.variance(v),
            median=statistics.median(v), min=min(v), max=max(v)) for m, v in times.items()})
        report['timings'].append(row)
        print('TIMING', size, {m: round(v['mean'], 3) for m, v in row['methods'].items()}, flush=True)
        save()


def file_hashes():
    hashes = {}
    for path in sorted((ROOT / 'server/experiments/data').rglob('*')):
        if path.is_file():
            hashes[str(path.relative_to(ROOT)).replace('\\', '/')] = hashlib.sha256(path.read_bytes()).hexdigest()
    for rel in MANIFEST:
        path = ROOT / rel
        if path.exists():
            hashes[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def remeasure_timings():
    """Replace only the runtime series of the snapshot; quality metrics are deterministic and kept."""
    path = OUT / 'measurements.json'
    report = json.loads(path.read_text(encoding='utf-8'))
    engine = ExperimentEngine()

    def save():
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    report['timings_started_utc'] = datetime.now(timezone.utc).isoformat()
    report['timing_repeats'] = TIMING_REPEATS
    measure_timings(engine, report, save)
    report['timings_completed_utc'] = datetime.now(timezone.utc).isoformat()
    report['hashes'][Path(__file__).resolve().relative_to(ROOT).as_posix()] = \
        hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    save()
    print('TIMINGS COMPLETE', path, flush=True)


def main():
    if '--timings-only' in sys.argv:
        return remeasure_timings()
    if (OUT / 'FROZEN').exists() and '--force' not in sys.argv:
        sys.exit(f'{OUT} is frozen (see FROZEN). Final measurements are not re-run; '
                 'set AUDIT_OUT_DIR for an exploratory run or pass --force to replace them.')
    OUT.mkdir(parents=True, exist_ok=True)
    engine = ExperimentEngine()
    report = dict(started_utc=datetime.now(timezone.utc).isoformat(),
        environment=dict(python=sys.version, platform=platform.platform(),
            processor=platform.processor(), logical_cpus=os.cpu_count(),
            device=str(engine.bert_model.device), model='paraphrase-multilingual-MiniLM-L12-v2',
            model_revision='main',
            packages={p: importlib.metadata.version(p) for p in
                      ['numpy', 'torch', 'sentence-transformers', 'scikit-learn', 'scipy']}),
        tau_grid=TAUS, alpha_grid=ALPHAS, alpha=ALPHA, impact_tau=IMPACT_TAU,
        datasets={}, impact={}, ablation={}, impact_ablation={}, timings=[], hashes=file_hashes())

    def save():
        (OUT / 'measurements.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    cases = [('S-prepared', build_dataset_small()), ('M-prepared', build_dataset_medium()),
             ('M-auto', build_dataset_medium(True)), ('Eng-auto', build_dataset_english()),
             ('Rent-prepared', build_dataset_rent()[:2]), ('Rent-auto', build_dataset_rent(True)[:2])]
    case_map = dict(cases)
    matrices = {}
    for name, (reqs, gt) in cases:
        print('DATASET', name, len(reqs), len(gt), flush=True)
        data = dict(n=len(reqs), pairs=len(reqs) * (len(reqs) - 1) // 2,
                    positives=len({normalize_pair(u, v) for u, v in gt}),
                    components=sorted({r.component for r in reqs}), methods={}, grid=[],
                    empty_aoc={k: sum(not r.aoc.get(k) for r in reqs) for k in ['action', 'object', 'condition']})
        report['datasets'][name] = data
        matrices[name] = {}
        for method in METHODS:
            scores = engine._compute_pairwise_scores(reqs, method, ALPHA)
            matrices[name][method] = scores
            rows = [evaluate(scores, reqs, gt, tau) for tau in TAUS]
            data['methods'][method] = dict(best=best(rows), thresholds=rows)
        for alpha in ALPHAS:
            scores = alpha * matrices[name]['baseline_bert'] + (1 - alpha) * matrices[name]['struct_aoc']
            for tau in TAUS:
                data['grid'].append(dict(alpha=alpha, **evaluate(scores, reqs, gt, tau)))
        data['bootstrap'] = bootstrap(name, data, matrices[name], reqs, gt)
        save()

    for source, targets in [('M-auto', ['Eng-auto', 'Rent-auto']), ('M-prepared', ['Rent-prepared'])]:
        for name in targets:
            reqs, gt = case_map[name]
            report['datasets'][name]['transfer'] = dict(source=source, methods={
                method: evaluate(matrices[name][method], reqs, gt,
                                 report['datasets'][source]['methods'][method]['best']['tau'])
                for method in METHODS})

    for name in ['M-prepared', 'M-auto']:
        reqs, gt = case_map[name]
        report['ablation'][name] = []
        for label, params in PAIRWISE_ABLATION:
            scores = engine._compute_pairwise_scores(reqs, 'hybrid_bert_aoc', ALPHA, params)
            rows = [evaluate(scores, reqs, gt, tau) for tau in TAUS]
            fixed = evaluate(scores, reqs, gt, report['datasets'][name]['methods']['hybrid_bert_aoc']['best']['tau'])
            report['ablation'][name].append(dict(variant=label, params=params, best=best(rows), fixed_tau=fixed))
        save()

    new_eng = RequirementItem('NEW-ENG-01',
        'The system shall block the transaction and require biometric scanning if an unusual IP address is detected during a transfer.', 'Security')
    eng_gt = [('NEW-ENG-01', r) for r in ['SEC-03', 'SEC-06', 'TXN-07']]
    new_auto = RequirementItem(NEW_REQUIREMENT.id, NEW_REQUIREMENT.text, NEW_REQUIREMENT.component)
    mod_data = json.loads((ROOT / 'server/experiments/data/modified_requirement.json').read_text(encoding='utf-8'))
    mr = mod_data['requirement']
    mod_req = RequirementItem(mr['id'], mr['text'], mr['component'], aoc=mr['aoc'], rae=mr['rae'])
    mod_gt = [tuple(p) for p in mod_data['expected_impact_pairs']]
    reqs_prep_no_s13 = [r for r in case_map['M-prepared'][0] if r.id != 'REQ-S-13']
    scenarios = [
        ('M-prepared', NEW_REQUIREMENT, EXPECTED_IMPACT_PAIRS, case_map['M-prepared'][0]),
        ('M-auto', new_auto, EXPECTED_IMPACT_PAIRS, case_map['M-auto'][0]),
        ('Eng-auto', new_eng, eng_gt, case_map['Eng-auto'][0]),
        ('M-mod-REQ-S-13', mod_req, mod_gt, reqs_prep_no_s13),
    ]

    def impact_row(reqs, new_req, gt, method, params=None, guard=True):
        result = engine.evaluate_new_requirement_impact(reqs, new_req, gt, method, IMPACT_TAU, ALPHA,
                                                        impact_params=params, guard_link_enabled=guard)
        result['search_reduction_percent'] = result.pop('time_saving_percent')
        result['precision'] = result['tp'] / result['predicted_count'] if result['predicted_count'] else 0
        return result

    for name, new_req, gt, reqs in scenarios:
        report['impact'][name] = dict(new_requirement=new_req.to_dict(), expected_pairs=gt,
                                      available=len(reqs), methods={})
        for method in IMPACT_METHODS:
            report['impact'][name]['methods'][method] = impact_row(reqs, new_req, gt, method)
        report['impact_ablation'][name] = []
        for label, params, guard in IMPACT_ABLATION:
            for method in ['struct_aoc', 'hybrid_bert_aoc']:
                r = impact_row(reqs, new_req, gt, method, params, guard)
                report['impact_ablation'][name].append(dict(variant=label, method=method, **{
                    k: r[k] for k in ['predicted_count', 'tp', 'fp', 'fn', 'ida', 'precision', 'search_reduction_percent']}))
        save()

    measure_timings(engine, report, save)
    report['completed_utc'] = datetime.now(timezone.utc).isoformat()
    report['hashes'] = file_hashes()
    save()
    print('COMPLETE', OUT / 'measurements.json', flush=True)


if __name__ == '__main__':
    main()
