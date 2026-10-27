import os
import json
import time
from typing import Dict, List, Tuple, Optional, Any
import numpy as np
from fastapi import HTTPException

from logic.structuring import AOCExtractor, RAEExtractor
from logic.tracing import get_bert_model
from logic.core_tracing import compute_pairwise_matrix, normalize_pair
from experiments.datasets import RequirementItem

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "experiments", "data")

# Memory caches
_dataset_cache: Dict[Tuple[str, str], Tuple[List[RequirementItem], List[Tuple[str, str]]]] = {}
_matrix_cache: Dict[Tuple[str, str, str, float], np.ndarray] = {}
_matrix_runtime_cache: Dict[Tuple[str, str, str, float], float] = {}

DATASET_FILES = {
    "S": "dataset_s.json",
    "M": "dataset_m.json",
    "Eng": "dataset_eng.json",
    "Rent": "dataset_rent.json",
    "L": "dataset_l.json",
}

DATASET_META = {
    "S": {
        "id": "S",
        "name": "Dataset-S (Автентифікація)",
        "description": "Локалізований модуль автентифікації та контролю доступу (RBAC, JWT, 2FA, аудит).",
        "n_requirements": 20,
        "n_components": 1,
        "n_pairs": 190,
        "n_ground_truth": 19,
        "modes": ["prepared", "auto"],
        "is_benchmark_only": False,
    },
    "M": {
        "id": "M",
        "name": "Dataset-M (Науковий бенчмарк)",
        "description": "Калібрований науковий бенчмарк із 4 функціональних підсистем для порівняння методів трасування.",
        "n_requirements": 60,
        "n_components": 4,
        "n_pairs": 1770,
        "n_ground_truth": 103,
        "modes": ["prepared", "auto"],
        "is_benchmark_only": False,
    },
    "Eng": {
        "id": "Eng",
        "name": "Dataset-Eng (E-Banking)",
        "description": "Англомовний набір вимог до онлайн-банкінгу з 7 модулів для перевірки міжмовної генералізації.",
        "n_requirements": 50,
        "n_components": 7,
        "n_pairs": 1225,
        "n_ground_truth": 18,
        "modes": ["auto"],  # Prepared does NOT exist for Eng
        "is_benchmark_only": False,
    },
    "Rent": {
        "id": "Rent",
        "name": "Dataset-Rent (Прокат інструментів)",
        "description": "Специфікація вимог до веб-застосунку прокату інструментів із 4 модулів (бізнес-процеси, тарифи, фотофіксація).",
        "n_requirements": 20,
        "n_components": 4,
        "n_pairs": 190,
        "n_ground_truth": 10,
        "modes": ["prepared", "auto"],
        "is_benchmark_only": False,
    },
    "L": {
        "id": "L",
        "name": "Dataset-L (Навантажувальний)",
        "description": "Великий набір із 310 вимог для стрес-тестування обчислювальної складності O(N^2) та асимптотики затримок.",
        "n_requirements": 310,
        "n_components": 10,
        "n_pairs": 47895,
        "n_ground_truth": 0,
        "modes": ["prepared", "auto"],
        "is_benchmark_only": True,
    },
}

def get_datasets_metadata() -> List[Dict[str, Any]]:
    return list(DATASET_META.values())

def load_dataset_bundle(dataset_id: str, mode: str = "prepared") -> Tuple[List[RequirementItem], List[Tuple[str, str]]]:
    key = (dataset_id, mode)
    if key in _dataset_cache:
        return _dataset_cache[key]

    if dataset_id not in DATASET_FILES:
        raise HTTPException(status_code=404, detail=f"Набір даних '{dataset_id}' не знайдено.")

    meta = DATASET_META[dataset_id]
    if mode not in meta["modes"]:
        raise HTTPException(
            status_code=400,
            detail=f"Не вдалося запустити: комбінація {dataset_id} + {mode} недоступна."
        )

    filepath = os.path.join(DATA_DIR, DATASET_FILES[dataset_id])
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail=f"Файл набору {DATASET_FILES[dataset_id]} не знайдено.")

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    req_raw = data.get("requirements", [])
    gt_pairs_raw = data.get("ground_truth_pairs", [])
    gt_pairs = [tuple(p) for p in gt_pairs_raw if len(p) >= 2]

    aoc_extractor = AOCExtractor() if mode == "auto" else None
    rae_extractor = RAEExtractor() if mode == "auto" else None

    reqs: List[RequirementItem] = []
    for item in req_raw:
        cid = str(item.get("id") or item.get("custom_id"))
        text = item.get("text", "")
        comp = item.get("component") or "Загальні"

        if mode == "auto":
            aoc = aoc_extractor.extract(text)
            rae = rae_extractor.extract(text)
        else:
            aoc = item.get("aoc")
            rae = item.get("rae")

        reqs.append(RequirementItem(
            req_id=cid,
            text=text,
            component=comp,
            aoc=aoc,
            rae=rae
        ))

    _dataset_cache[key] = (reqs, gt_pairs)
    return reqs, gt_pairs

METHOD_MAP = {
    "tfidf": "baseline_tfidf",
    "baseline_tfidf": "baseline_tfidf",
    "bert": "baseline_bert",
    "baseline_bert": "baseline_bert",
    "aoc": "struct_aoc",
    "struct_aoc": "struct_aoc",
    "rae": "struct_rae",
    "struct_rae": "struct_rae",
    "hybrid": "hybrid_bert_aoc",
    "hybrid_bert_aoc": "hybrid_bert_aoc",
    # Symmetric control to the AOC hybrid (chapter 4): same α, RAE structural channel
    "hybrid_rae": "hybrid_bert_rae",
    "hybrid_bert_rae": "hybrid_bert_rae",
}

HYBRID_METHODS = {"hybrid_bert_aoc", "hybrid_bert_rae"}

def get_similarity_matrix(dataset_id: str, mode: str, method: str, alpha: float = 0.60) -> Tuple[np.ndarray, float]:
    std_method = METHOD_MAP.get(method.lower(), method.lower())
    alpha_key = round(alpha, 2) if std_method in HYBRID_METHODS else 0.0
    cache_key = (dataset_id, mode, std_method, alpha_key)

    if cache_key in _matrix_cache:
        return _matrix_cache[cache_key], _matrix_runtime_cache[cache_key]

    reqs, _ = load_dataset_bundle(dataset_id, mode)
    bert_model = None if std_method == "baseline_tfidf" else get_bert_model()

    start_time = time.perf_counter()
    matrix = compute_pairwise_matrix(reqs, method=std_method, alpha=alpha, model=bert_model)
    calc_time_ms = (time.perf_counter() - start_time) * 1000.0

    _matrix_cache[cache_key] = matrix
    _matrix_runtime_cache[cache_key] = calc_time_ms
    return matrix, calc_time_ms

def is_matrix_cached(dataset_id: str, mode: str, method: str, alpha: float) -> bool:
    std_method = METHOD_MAP.get(method.lower(), method.lower())
    alpha_key = round(alpha, 2) if std_method in HYBRID_METHODS else 0.0
    return (dataset_id, mode, std_method, alpha_key) in _matrix_cache

def invalidate_dataset_cache(dataset_id: str, mode: Optional[str] = None):
    """Invalidates matrix caches when requirement fields are patched."""
    keys_to_del = [k for k in _matrix_cache if k[0] == dataset_id and (mode is None or k[1] == mode)]
    for k in keys_to_del:
        _matrix_cache.pop(k, None)
        _matrix_runtime_cache.pop(k, None)

def warm_up_cache():
    """Warms up BERT model and pre-caches Dataset-M prepared matrices."""
    try:
        get_bert_model()
        for m in ["tfidf", "bert", "aoc", "rae", "hybrid"]:
            get_similarity_matrix("M", "prepared", m, alpha=0.60)
    except Exception as e:
        print(f"Cache warm-up warning: {e}")
