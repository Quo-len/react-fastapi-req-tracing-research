"""Reproducible thesis measurements. No database writes or automatic hypothesis verdicts.

Run from the repository root: server/venv/Scripts/python.exe server/experiments/research_audit.py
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
import time
import importlib.metadata
from datetime import datetime, timezone
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.metrics import adjusted_rand_score, homogeneity_score
from experiments.datasets import (build_dataset_small, build_dataset_medium,
    build_dataset_english, build_dataset_rent, build_dataset_large,
    RequirementItem, NEW_REQUIREMENT, EXPECTED_IMPACT_PAIRS)
from experiments.engine import ExperimentEngine, normalize_pair

OUT = Path(os.environ.get("AUDIT_OUT_DIR", str(ROOT / 'server/experiments/results/audit')))
METHODS = ['baseline_tfidf', 'baseline_bert', 'struct_aoc', 'struct_rae', 'hybrid_bert_aoc']
TAUS = [round(i / 100, 2) for i in range(10, 91, 5)]
ALPHAS = [round(i / 10, 1) for i in range(0, 11, 2)]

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

def grouping(engine, reqs):
    # Leave each evaluated requirement out of its component profile.
    names = sorted({r.component for r in reqs})
    labels = np.array([names.index(r.component) for r in reqs])
    embeddings = engine.bert_model.encode(
        [f"{r.aoc.get('object') or ''} {r.text}" for r in reqs], show_progress_bar=False)
    predictions, cross = [], []
    for i, req in enumerate(reqs):
        profiles = []
        for label in range(len(names)):
            members = [j for j in range(len(reqs)) if j != i and labels[j] == label]
            assert members, 'Leave-one-out profile needs at least two members'
            profiles.append(np.mean(embeddings[members], axis=0))
        sims = cosine_similarity(embeddings[i:i+1], profiles)[0]
        predictions.append(int(np.argmax(sims)))
        if int(np.sum(sims >= .58)) >= 2:
            cross.append(req.id)
    return dict(ari=float(adjusted_rand_score(labels, predictions)),
                homogeneity=float(homogeneity_score(labels, predictions)),
                accuracy=float(np.mean(labels == predictions)), cross_candidates=cross,
                protocol='leave-one-out labelled component profiles, no hardcoded IDs')

def measure_timings(engine, report):
    report['timings'] = []
    # One unrecorded warmup, five measured runs; rotate method order between repeats.
    large = build_dataset_large()
    methods = ['baseline_tfidf','baseline_bert','hybrid_bert_aoc']
    for size in [20,60,100,150,200,300]:
        reqs = large[:size]
        times = {m:[] for m in methods}
        for m in methods:
            engine.run_method(reqs,m,.45,.6)
        for repeat in range(5):
            for m in methods[repeat%3:]+methods[:repeat%3]:
                times[m].append(engine.run_method(reqs,m,.45,.6).execution_time)
        row = dict(n=size,pairs=size*(size-1)//2,methods={m:dict(samples=v,
            mean=statistics.mean(v),sd=statistics.stdev(v),variance=statistics.variance(v),
            median=statistics.median(v)) for m,v in times.items()})
        report['timings'].append(row)
        print('TIMING', size, {m:round(v['mean'],3) for m,v in row['methods'].items()}, flush=True)
        (OUT / 'measurements.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    engine = ExperimentEngine()
    if '--timing-only' in sys.argv:
        report = json.loads((OUT / 'measurements.json').read_text(encoding='utf-8'))
        report['previous_timing_run'] = report['timings']
        report['timing_rerun_reason'] = 'Repeat after plotting dependency installation completed; initial timing run had concurrent installation.'
        measure_timings(engine, report)
        report['completed_utc'] = datetime.now(timezone.utc).isoformat()
        for path in [Path(__file__), ROOT/'server/experiments/engine.py', ROOT/'server/experiments/datasets.py', ROOT/'server/logic/structuring.py', ROOT/'server/logic/tracing.py', ROOT/'server/logic/core_tracing.py', ROOT/'server/logic/importer.py']:
            if path.exists():
                report['hashes'][str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
        (OUT / 'measurements.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        return
    existing_timings = []
    if (OUT / 'measurements.json').exists():
        try:
            existing_timings = json.loads((OUT / 'measurements.json').read_text(encoding='utf-8')).get('timings', [])
        except Exception:
            pass
    report = dict(started_utc=datetime.now(timezone.utc).isoformat(),
        environment=dict(python=sys.version, platform=platform.platform(),
            processor=platform.processor(), logical_cpus=os.cpu_count(),
            device=str(engine.bert_model.device), model='paraphrase-multilingual-MiniLM-L12-v2',
            model_revision='main',
            packages={p: importlib.metadata.version(p) for p in
                      ['numpy', 'torch', 'sentence-transformers', 'scikit-learn', 'scipy']}),
        tau_grid=TAUS, alpha_grid=ALPHAS, datasets={}, impact={},
        timings=existing_timings if '--skip-timings' in sys.argv else [], hashes={})
    for path in sorted((ROOT / 'server/experiments/data').rglob('*')):
        if path.is_file():
            report['hashes'][str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest_files = [
        Path(__file__),
        ROOT / 'server/experiments/engine.py',
        ROOT / 'server/experiments/datasets.py',
        ROOT / 'server/logic/structuring.py',
        ROOT / 'server/logic/tracing.py',
        ROOT / 'server/logic/core_tracing.py',
        ROOT / 'server/logic/importer.py'
    ]
    for path in manifest_files:
        if path.exists():
            report['hashes'][str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    def save():
        (OUT / 'measurements.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    cases = [('S-prepared', build_dataset_small()), ('M-prepared', build_dataset_medium()),
             ('M-auto', build_dataset_medium(True)), ('Eng-auto', build_dataset_english()),
             ('Rent-prepared', build_dataset_rent()[:2]), ('Rent-auto', build_dataset_rent(True)[:2])]
    matrices = {}
    for name, (reqs, gt) in cases:
        print('DATASET', name, len(reqs), len(gt), flush=True)
        data = dict(n=len(reqs), pairs=len(reqs)*(len(reqs)-1)//2,
                    positives=len({normalize_pair(u,v) for u,v in gt}),
                    components=sorted({r.component for r in reqs}), methods={}, grid=[],
                    empty_aoc={k:sum(not r.aoc.get(k) for r in reqs) for k in ['action','object','condition']})
        report['datasets'][name] = data
        matrices[name] = {}
        for method in METHODS:
            scores = engine._compute_pairwise_scores(reqs, method, .6)
            matrices[name][method] = scores
            rows = [evaluate(scores, reqs, gt, tau) for tau in TAUS]
            data['methods'][method] = dict(best=best(rows), thresholds=rows)
        for alpha in ALPHAS:
            scores = alpha * matrices[name]['baseline_bert'] + (1-alpha) * matrices[name]['struct_aoc']
            for tau in TAUS:
                data['grid'].append(dict(alpha=alpha, **evaluate(scores, reqs, gt, tau)))
        data['grouping'] = grouping(engine, reqs)
        # Пряма реалізація базової формули (2.1) без компонентного шлюзу через спільне ядро (ваги: obj 0.45, cond 0.35, act 0.20)
        reference = engine._compute_pairwise_scores(reqs, 'struct_aoc_baseline')
        for label, scores in [('equation_2_1', reference),
                              ('equation_2_3', .6 * matrices[name]['baseline_bert'] + .4 * reference)]:
            data[label] = best([evaluate(scores, reqs, gt, tau) for tau in TAUS])
        save()
    # Transfer thresholds chosen on M-auto; no tuning on target ground truth.
    for name in ['Eng-auto', 'Rent-auto']:
        reqs, gt = dict(cases)[name]
        report['datasets'][name]['transfer_from_M_auto'] = {
            method: evaluate(matrices[name][method], reqs, gt,
                report['datasets']['M-auto']['methods'][method]['best']['tau']) for method in METHODS}
    new_eng = RequirementItem('NEW-ENG-01',
        'The system shall block the transaction and require biometric scanning if an unusual IP address is detected during a transfer.', 'Security')
    eng_gt = [('NEW-ENG-01',r) for r in ['SEC-03','SEC-06','TXN-07']]
    new_auto = RequirementItem(NEW_REQUIREMENT.id, NEW_REQUIREMENT.text, NEW_REQUIREMENT.component)
    mod_path = ROOT / 'server/experiments/data/modified_requirement.json'
    mod_data = json.loads(mod_path.read_text(encoding='utf-8'))
    mod_req = RequirementItem(
        mod_data['requirement']['id'],
        mod_data['requirement']['text'],
        mod_data['requirement']['component'],
        aoc=mod_data['requirement']['aoc'],
        rae=mod_data['requirement']['rae']
    )
    mod_gt = [tuple(p) for p in mod_data['expected_impact_pairs']]
    reqs_prep_no_s13 = [r for r in dict(cases)['M-prepared'][0] if r.id != 'REQ-S-13']

    for name, new_req, gt, reqs in [
        ('M-prepared', NEW_REQUIREMENT, EXPECTED_IMPACT_PAIRS, dict(cases)['M-prepared'][0]),
        ('M-auto', new_auto, EXPECTED_IMPACT_PAIRS, dict(cases)['M-auto'][0]),
        ('Eng-auto', new_eng, eng_gt, dict(cases)['Eng-auto'][0]),
        ('M-mod-REQ-S-13', mod_req, mod_gt, reqs_prep_no_s13)
    ]:
        report['impact'][name] = dict(new_requirement=new_req.to_dict(), expected_pairs=gt, methods={})
        for method in ['baseline_tfidf','baseline_bert','struct_aoc','hybrid_bert_aoc']:
            result = engine.evaluate_new_requirement_impact(reqs,new_req,gt,method,.42,.6)
            result['search_reduction_percent'] = result.pop('time_saving_percent')
            result['precision'] = result['tp']/result['predicted_count'] if result['predicted_count'] else 0
            report['impact'][name]['methods'][method] = result
        save()
    if not report['timings']:
        measure_timings(engine, report)
    report['completed_utc'] = datetime.now(timezone.utc).isoformat()
    save()
    print('COMPLETE', OUT / 'measurements.json', flush=True)

if __name__ == '__main__':
    main()
