"""
Модуль трасування вимог (Tracing Service).

Адаптер до спільного обчислювального ядра logic.core_tracing, що забезпечує:
- Лексичне трасування (TF-IDF та розширене евристичне зіставлення).
- Латентно-семантичний аналіз (LSA / TruncatedSVD).
- Нейромережеве семантичне трасування (BERT / SentenceTransformer).
- Дворівневе структурне трасування AOC та RAE з маскуванням порожніх полів.
- Гібридне трасування (BERT + AOC) з динамічним балансуванням alpha.
"""

import time
import json
import re
from typing import List, Dict, Tuple, Any
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity

from logic.core_tracing import (
    get_shared_bert_model,
    compute_pairwise_matrix,
    evaluate_impact_directional,
    compute_confusion_and_metrics
)
from logic.structuring import (
    get_requirement_aoc,
    get_requirement_rae,
    get_requirement_component,
    calculate_structural_similarity,
    structure_requirement
)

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

def lsa_trace(reqs: List[Any], threshold: float = 0.2, n_components: int = 100) -> Tuple[List[Dict[str, Any]], float]:
    """Латентно-семантичний аналіз (LSA) з пониженням розмірності TruncatedSVD."""
    start_time = time.time()
    n = len(reqs)
    if n < 2:
        return [], 0.0

    corpus = [getattr(r, 'text', '') or '' for r in reqs]
    vectorizer = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5))
    tfidf_matrix = vectorizer.fit_transform(corpus)

    actual_components = min(n_components, tfidf_matrix.shape[1] - 1, n - 1)
    if actual_components > 1:
        svd = TruncatedSVD(n_components=actual_components, random_state=42)
        lsa_matrix = svd.fit_transform(tfidf_matrix)
        sim_matrix = cosine_similarity(lsa_matrix, lsa_matrix)
    else:
        sim_matrix = cosine_similarity(tfidf_matrix, tfidf_matrix)

    np.fill_diagonal(sim_matrix, 0.0)

    links = []
    for i in range(n):
        for j in range(i + 1, n):
            score = float(sim_matrix[i, j])
            if score >= threshold:
                links.append({
                    "source_id": str(getattr(reqs[i], 'id', i)),
                    "target_id": str(getattr(reqs[j], 'id', j)),
                    "similarity_score": round(score, 4),
                    "method": "LSA"
                })

    execution_time = time.time() - start_time
    return links, execution_time

# Евристичний лексичний трасувальник для порівняльних демонстрацій
STOP_WORDS = {
    'і', 'та', 'у', 'в', 'не', 'що', 'на', 'також', 'для', 'за', 'до', 'як', 'про',
    'це', 'при', 'від', 'але', 'все', 'чи', 'було', 'його', 'який', 'під', 'цього',
    'the', 'a', 'an', 'and', 'or', 'to', 'for', 'of', 'in', 'on', 'with', 'by'
}

def lexical_trace(reqs: List[Any], threshold: float = 0.1) -> Tuple[List[Dict[str, Any]], float]:
    """Базове лексичне зіставлення за токенним перетином."""
    start_time = time.time()
    n = len(reqs)
    if n < 2:
        return [], 0.0

    tokens_per_req = []
    for r in reqs:
        t = (getattr(r, 'text', '') or '').lower()
        words = {w for w in re.findall(r'\w+', t) if w not in STOP_WORDS and len(w) > 2}
        tokens_per_req.append(words)

    links = []
    for i in range(n):
        for j in range(i + 1, n):
            w1 = tokens_per_req[i]
            w2 = tokens_per_req[j]
            if not w1 or not w2:
                continue
            inter = len(w1 & w2)
            score = (2.0 * inter) / (len(w1) + len(w2))
            if score >= threshold:
                links.append({
                    "source_id": str(getattr(reqs[i], 'id', i)),
                    "target_id": str(getattr(reqs[j], 'id', j)),
                    "similarity_score": round(float(score), 4),
                    "method": "Lexical"
                })

    execution_time = time.time() - start_time
    return links, execution_time
