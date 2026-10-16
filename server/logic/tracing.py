"""
Модуль трасування вимог (Tracing Service).

Адаптер до спільного обчислювального ядра logic.core_tracing, що забезпечує:
- Лексичне трасування TF-IDF.
- Нейромережеве семантичне трасування (BERT / SentenceTransformer).
- Дворівневе структурне трасування AOC та RAE з маскуванням порожніх полів.
- Гібридне трасування (BERT + AOC) з динамічним балансуванням alpha.
"""

import time
from typing import List, Dict, Tuple, Any

from logic.core_tracing import get_shared_bert_model, compute_pairwise_matrix


def get_bert_model():
    """Повертає спільний екземпляр моделі SentenceTransformer."""
    return get_shared_bert_model()

def tfidf_trace(reqs: List[Any], threshold: float = 0.2) -> Tuple[List[Dict[str, Any]], float]:
    """Трасування за допомогою TF-IDF (char_wb n-грами 3-5)."""
    start_time = time.time()
    n = len(reqs)
    if n < 2:
        return [], 0.0

    scores = compute_pairwise_matrix(reqs, method="baseline_tfidf")
    links = []
    for i in range(n):
        for j in range(i + 1, n):
            score = float(scores[i, j])
            if score >= threshold:
                links.append({
                    "source_id": str(getattr(reqs[i], 'id', i)),
                    "target_id": str(getattr(reqs[j], 'id', j)),
                    "similarity_score": round(score, 4),
                    "method": "TF-IDF"
                })

    execution_time = time.time() - start_time
    return links, execution_time

def bert_trace(reqs: List[Any], threshold: float = 0.5) -> Tuple[List[Dict[str, Any]], float]:
    """Семантичне трасування повного тексту за моделлю SentenceTransformer."""
    start_time = time.time()
    n = len(reqs)
    if n < 2:
        return [], 0.0

    scores = compute_pairwise_matrix(reqs, method="baseline_bert")
    links = []
    for i in range(n):
        for j in range(i + 1, n):
            score = float(scores[i, j])
            if score >= threshold:
                links.append({
                    "source_id": str(getattr(reqs[i], 'id', i)),
                    "target_id": str(getattr(reqs[j], 'id', j)),
                    "similarity_score": round(score, 4),
                    "method": "BERT (Semantic)"
                })

    execution_time = time.time() - start_time
    return links, execution_time

def structural_trace(reqs: List[Any], threshold: float = 0.45) -> Tuple[List[Dict[str, Any]], float]:
    """Дворівневе структурне трасування за нотацією AOC з архітектурним шлюзом b_ij."""
    start_time = time.time()
    n = len(reqs)
    if n < 2:
        return [], 0.0

    scores = compute_pairwise_matrix(reqs, method="struct_aoc")
    links = []
    for i in range(n):
        for j in range(i + 1, n):
            score = float(scores[i, j])
            if score >= threshold:
                links.append({
                    "source_id": str(getattr(reqs[i], 'id', i)),
                    "target_id": str(getattr(reqs[j], 'id', j)),
                    "similarity_score": round(score, 4),
                    "method": "Structural (AOC)"
                })

    execution_time = time.time() - start_time
    return links, execution_time

def structural_rae_trace(reqs: List[Any], threshold: float = 0.35) -> Tuple[List[Dict[str, Any]], float]:
    """Рольове структурне трасування за нотацією RAE з архітектурним шлюзом c_ij."""
    start_time = time.time()
    n = len(reqs)
    if n < 2:
        return [], 0.0

    scores = compute_pairwise_matrix(reqs, method="struct_rae")
    links = []
    for i in range(n):
        for j in range(i + 1, n):
            score = float(scores[i, j])
            if score >= threshold:
                links.append({
                    "source_id": str(getattr(reqs[i], 'id', i)),
                    "target_id": str(getattr(reqs[j], 'id', j)),
                    "similarity_score": round(score, 4),
                    "method": "Structural (RAE)"
                })

    execution_time = time.time() - start_time
    return links, execution_time

def hybrid_trace(reqs: List[Any], threshold: float = 0.40, alpha: float = 0.60) -> Tuple[List[Dict[str, Any]], float]:
    """Гібридне трасування: alpha * BERT + (1 - alpha) * Structural AOC."""
    start_time = time.time()
    n = len(reqs)
    if n < 2:
        return [], 0.0

    scores = compute_pairwise_matrix(reqs, method="hybrid_bert_aoc", alpha=alpha)
    links = []
    for i in range(n):
        for j in range(i + 1, n):
            score = float(scores[i, j])
            if score >= threshold:
                links.append({
                    "source_id": str(getattr(reqs[i], 'id', i)),
                    "target_id": str(getattr(reqs[j], 'id', j)),
                    "similarity_score": round(score, 4),
                    "method": "Hybrid (BERT+AOC)"
                })

    execution_time = time.time() - start_time
    return links, execution_time
