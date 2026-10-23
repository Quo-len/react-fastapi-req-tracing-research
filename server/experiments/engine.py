"""
Експериментальний рушій (ExperimentEngine) для дослідження методів трасування вимог.
Забезпечує виконання трасування, розрахунок метрик (P, R, F1, FDR, IDA, SSR),
автоматичне групування за компонентами та фіксацію факторів.

Делегує обчислення попарних матриць та спрямованого аналізу впливу
до спільного алгоритмічного ядра logic.core_tracing, що усуває
будь-які розбіжності між веб-інтерфейсом та стендом експериментів.
"""

import time
import json
from typing import List, Dict, Tuple, Set, Optional, Any
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.metrics import adjusted_rand_score, homogeneity_score

from logic.tracing import get_bert_model
from logic.core_tracing import (
    compute_pairwise_matrix,
    evaluate_impact_directional,
    normalize_pair
)
from experiments.datasets import RequirementItem

class TraceResult:
    def __init__(self, method: str, threshold: float, execution_time: float, 
                 predicted_pairs: Set[Tuple[str, str]], tp: int, fp: int, fn: int,
                 precision: float, recall: float, f1: float, fdr: float):
        self.method = method
        self.threshold = threshold
        self.execution_time = execution_time
        self.predicted_pairs = predicted_pairs
        self.tp = tp
        self.fp = fp
        self.fn = fn
        self.precision = precision
        self.recall = recall
        self.f1 = f1
        self.fdr = fdr

class ExperimentEngine:
    def __init__(self):
        self.bert_model = get_bert_model()

    # --------------------------------------------------------------------------
    # Обчислення попарних матриць подібності (спільне ядро logic.core_tracing)
    # --------------------------------------------------------------------------
    def _compute_pairwise_scores(self, reqs: List[RequirementItem], method: str, 
                                  alpha: float = 0.6, params: Optional[Dict[str, Any]] = None) -> np.ndarray:
        """
        Обчислює NxN матрицю подібності для всіх пар вимог заданим методом.
        Використовує спільне ядро compute_pairwise_matrix з маскуванням порожніх полів.
        """
        return compute_pairwise_matrix(reqs, method=method, alpha=alpha, model=self.bert_model, params=params)

    # --------------------------------------------------------------------------
    # Основний метод запуску трасування з розрахунком метрик
    # --------------------------------------------------------------------------
    def run_method(self, reqs: List[RequirementItem], method: str, threshold: float, 
                   alpha: float = 0.6, gt_pairs: Optional[List[Tuple[str, str]]] = None) -> TraceResult:
        n = len(reqs)
        start_time = time.perf_counter()

        scores = self._compute_pairwise_scores(reqs, method, alpha)

        predicted_pairs = set()
        for i in range(n):
            for j in range(i + 1, n):
                if scores[i, j] >= threshold:
                    predicted_pairs.add(normalize_pair(reqs[i].id, reqs[j].id))

        exec_time = time.perf_counter() - start_time

        tp = fp = fn = 0
        precision = recall = f1 = 0.0
        fdr = None

        if gt_pairs is not None:
            normalized_gt = {normalize_pair(u, v) for u, v in gt_pairs}
            tp = len(predicted_pairs.intersection(normalized_gt))
            fp = len(predicted_pairs.difference(normalized_gt))
            fn = len(normalized_gt.difference(predicted_pairs))
            
            p_denom = tp + fp
            r_denom = tp + fn
            if r_denom > 0:
                recall = tp / r_denom
            else:
                recall = 1.0 if fn == 0 and len(predicted_pairs) == 0 else 0.0

            if p_denom > 0:
                precision = tp / p_denom
                fdr = fp / p_denom
            else:
                precision = 1.0 if len(normalized_gt) == 0 else 0.0
                fdr = None

            f1 = (2.0 * tp / (2.0 * tp + fp + fn)) if (2.0 * tp + fp + fn) > 0 else 0.0

        return TraceResult(
            method=method, threshold=threshold, execution_time=exec_time,
            predicted_pairs=predicted_pairs,
            tp=tp, fp=fp, fn=fn,
            precision=precision, recall=recall, f1=f1, fdr=fdr if fdr is not None else 0.0
        )

    # --------------------------------------------------------------------------
    # Автоматичний пошук оптимального порогу τ* за критерієм max(F₁)
    # --------------------------------------------------------------------------
    def find_optimal_threshold(self, reqs: List[RequirementItem], method: str,
                                gt_pairs: List[Tuple[str, str]], alpha: float = 0.6,
                                tau_range: Tuple[float, float] = (0.10, 0.70),
                                step: float = 0.05) -> Tuple[float, float]:
        scores = self._compute_pairwise_scores(reqs, method, alpha)
        n = len(reqs)
        normalized_gt = {normalize_pair(u, v) for u, v in gt_pairs}

        best_tau = tau_range[0]
        best_f1 = 0.0
        tau = tau_range[0]

        while tau <= tau_range[1] + 1e-9:
            predicted = set()
            for i in range(n):
                for j in range(i + 1, n):
                    if scores[i, j] >= tau:
                        predicted.add(normalize_pair(reqs[i].id, reqs[j].id))

            tp = len(predicted & normalized_gt)
            fp = len(predicted - normalized_gt)
            fn = len(normalized_gt - predicted)

            f1 = (2.0 * tp / (2.0 * tp + fp + fn)) if (2.0 * tp + fp + fn) > 0 else 0.0

            if f1 > best_f1:
                best_f1 = f1
                best_tau = tau
            tau = round(tau + step, 4)

        return best_tau, best_f1

    # --------------------------------------------------------------------------
    # Оцінка впливу додавання нової вимоги (Impact Analysis + IDA + SSR)
    # --------------------------------------------------------------------------
    def evaluate_new_requirement_impact(self, existing_reqs: List[RequirementItem], 
                                         new_req: RequirementItem, 
                                         expected_impact_pairs: List[Tuple[str, str]],
                                         method: str = "hybrid_bert_aoc", 
                                         threshold: float = 0.42, 
                                         alpha: float = 0.6,
                                         impact_params: Optional[Dict[str, Any]] = None,
                                         guard_link_enabled: bool = True) -> Dict[str, Any]:
        """
        Моделювання додавання нової вимоги або модифікації:
        використовує спільну спрямовану модель logic.core_tracing.evaluate_impact_directional.
        """
        start_time = time.perf_counter()
        
        target_aoc = getattr(new_req, 'aoc', None)
        res = evaluate_impact_directional(
            existing_reqs=existing_reqs,
            target_text=new_req.text,
            target_component=new_req.component,
            target_aoc=target_aoc,
            mode="add",
            method=method,
            threshold=threshold,
            alpha=alpha,
            model=self.bert_model,
            impact_params=impact_params,
            guard_link_enabled=guard_link_enabled
        )
        exec_time = time.perf_counter() - start_time

        # Кандидати ідентифікаторів
        predicted_ids = set()
        for c in res["candidates"]:
            predicted_ids.add(c["requirement_id"])
            predicted_ids.add(c["custom_id"])

        expected_ids = {v for u, v in expected_impact_pairs}
        
        # Істинно позитивні: збіг по id або custom_id
        tp_ids = set()
        for r in existing_reqs:
            if (r.id in predicted_ids or getattr(r, 'custom_id', None) in predicted_ids) and (r.id in expected_ids):
                tp_ids.add(r.id)

        tp = len(tp_ids)
        fp = len(res["candidates"]) - tp
        fn = len(expected_ids) - tp
        ida = (tp / len(expected_ids)) if len(expected_ids) > 0 else 0.0

        n = len(existing_reqs)
        time_manual_sec = n * 15.0
        time_assisted_sec = len(res["candidates"]) * 15.0
        time_saving_percent = round(max(0.0, ((time_manual_sec - time_assisted_sec) / time_manual_sec) * 100.0), 1) if n > 0 else 0.0

        return {
            "method": method,
            "predicted_count": len(res["candidates"]),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "ida": ida,
            "exec_time": exec_time,
            "time_manual_min": round(time_manual_sec / 60.0, 1),
            "time_assisted_min": round(time_assisted_sec / 60.0, 1),
            "time_saving_percent": res["reduction_percentage"],
            "candidates": res["candidates"]
        }

    # --------------------------------------------------------------------------
    # Автоматичне групування вимог за компонентами (leave-one-out, без hardcoded IDs)
    # --------------------------------------------------------------------------
    def evaluate_component_grouping(self, reqs: List[RequirementItem]) -> Dict[str, Any]:
        """
        Оцінка профілювання компонентів за протоколом leave-one-out.
        Повністю виключено жорстко задані ідентифікатори.
        """
        names = sorted(list({r.component for r in reqs}))
        if len(names) <= 1:
            return {
                "ari_score": 1.0,
                "homogeneity_score": 1.0,
                "grouping_accuracy_percent": 100.0,
                "cross_cutting_detected": [],
                "cross_cutting_count": 0
            }

        labels = np.array([names.index(r.component) for r in reqs])
        comp_texts = [f"{r.aoc.get('object', '') or ''} {r.text}" for r in reqs]
        embeddings = self.bert_model.encode(comp_texts, show_progress_bar=False)

        predictions = []
        cross_cutting_detected = []

        for i, req in enumerate(reqs):
            profiles = []
            for label in range(len(names)):
                members = [j for j in range(len(reqs)) if j != i and labels[j] == label]
                if members:
                    profiles.append(np.mean(embeddings[members], axis=0))
                else:
                    profiles.append(embeddings[i])

            sims = cosine_similarity(embeddings[i:i+1], profiles)[0]
            pred_idx = int(np.argmax(sims))
            predictions.append(pred_idx)

            # Критерій наскрізної вимоги: близькість >= 0.58 до 2 або більше компонентів
            high_match_comps = [j for j, s in enumerate(sims) if s >= 0.58]
            if len(high_match_comps) >= 2:
                cross_cutting_detected.append(req.id)

        ari = float(adjusted_rand_score(labels, predictions))
        homogeneity = float(homogeneity_score(labels, predictions))
        accuracy = float(np.mean(labels == predictions))

        return {
            "ari_score": round(ari, 3),
            "homogeneity_score": round(homogeneity, 3),
            "grouping_accuracy_percent": round(accuracy * 100.0, 1),
            "cross_cutting_detected": cross_cutting_detected,
            "cross_cutting_count": len(cross_cutting_detected)
        }

    def log_experiment_to_db(self, project_id: str, name: str, method: str, 
                            threshold: float, execution_time: float, links_count: int, feedback: str = ""):
        return f"exp-{int(time.time())}"
