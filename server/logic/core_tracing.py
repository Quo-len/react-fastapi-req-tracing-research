"""
Єдине спільне обчислювальне ядро для трасування вимог (Core Tracing Engine).

Забезпечує 100% ідентичність алгоритмів між HTTP API та дослідницьким стендом:
- TF-IDF із символьними n-грамами 3-5 (char_wb).
- Семантичне векторне кодування повного тексту (SentenceTransformer).
- Дворівневе структурне зіставлення AOC з архітектурним шлюзом b_ij та перехресною взаємодією 'дія-умова'.
- Рольове зіставлення RAE з бар'єром c_ij.
- Маскування порожніх полів: відсутні поля не створюють хибної подібності (повертають 0.0).
- Спрямована модель аналізу впливу (Impact Analysis) для режимів додавання (add) та модифікації (modify)
  з обов'язковим виключенням самозв'язку (self-exclusion).
- Єдині правила розрахунку метрологічних характеристик (P, R, F1, FDR, IDA, SSR).
"""

import time
import math
from typing import List, Dict, Tuple, Set, Optional, Any
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from logic.structuring import (
    get_requirement_aoc,
    get_requirement_rae,
    get_requirement_component,
    extract_all_variants,
    AOCExtractor
)

# Кеш завантаженої моделі SentenceTransformer
_SHARED_BERT_MODEL = None

def get_shared_bert_model():
    global _SHARED_BERT_MODEL
    if _SHARED_BERT_MODEL is None:
        from sentence_transformers import SentenceTransformer
        _SHARED_BERT_MODEL = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    return _SHARED_BERT_MODEL

def normalize_pair(u: str, v: str) -> Tuple[str, str]:
    """Нормалізує ненапрямлену пару ідентифікаторів у канонічний лексикографічний порядок."""
    return (u, v) if u < v else (v, u)

def compute_masked_cosine(
    emb1: np.ndarray, 
    emb2: np.ndarray, 
    texts1: List[str], 
    texts2: List[str]
) -> np.ndarray:
    """
    Обчислює матрицю косинусної подібності з обов'язковим маскуванням порожніх значень.
    Якщо будь-який рядок у парі порожній, подібність строго дорівнює 0.0.
    """
    sim = cosine_similarity(emb1, emb2)
    n1 = len(texts1)
    n2 = len(texts2)
    
    # Створюємо булеві маски непорожніх рядків
    valid1 = np.array([bool(t and t.strip()) for t in texts1], dtype=bool)
    valid2 = np.array([bool(t and t.strip()) for t in texts2], dtype=bool)
    
    # Зовнішній добуток масок (True лише там, де обидва елементи непорожні)
    mask = np.outer(valid1, valid2)
    return np.where(mask, sim, 0.0)

# Евристичні налаштування структурної оцінки AOC, формули (2.3)-(2.4).
# Змінюються лише в абляційних серіях дослідницького стенда; вебзастосунок використовує значення за замовчуванням.
AOC_PAIRWISE_DEFAULTS = {
    "w_obj": 0.45, "w_ac": 0.35, "w_act": 0.20,
    "k_near": 0.85, "k_far": 0.15, "theta": 0.48,
    "use_ac": True, "use_k": True,
}

# Налаштування структурної оцінки впливу, формули (2.9)-(2.10).
# gate='gate' відповідає формулі (2.10); 'attenuate' та 'none' використовуються лише в абляції.
IMPACT_DEFAULTS = {
    "gate": "gate", "gate_threshold": 0.42, "cc_weight": 0.85,
    "k_near": 0.85, "k_far": 0.15, "theta": 0.48,
}


def compute_pairwise_matrix(
    reqs: List[Any],
    method: str = "hybrid_bert_aoc",
    alpha: float = 0.60,
    model: Optional[Any] = None,
    params: Optional[Dict[str, Any]] = None,
) -> np.ndarray:
    """
    Обчислює симетричну NxN матрицю близькості між усіма парами вимог.
    Діагональ обнуляється (S(i, i) = 0.0), щоб виключити самозв'язки.
    """
    p = {**AOC_PAIRWISE_DEFAULTS, **(params or {})}
    n = len(reqs)
    if n == 0:
        return np.zeros((0, 0))
    if n == 1:
        return np.zeros((1, 1))

    texts = [getattr(r, 'text', '') or (r.get('text', '') if isinstance(r, dict) else '') for r in reqs]
    components = [get_requirement_component(r) for r in reqs]

    if method == "baseline_tfidf":
        vectorizer = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5))
        tfidf_mat = vectorizer.fit_transform(texts)
        scores = cosine_similarity(tfidf_mat, tfidf_mat)
        np.fill_diagonal(scores, 0.0)
        return scores

    bert = model or get_shared_bert_model()

    if method == "baseline_bert":
        embeddings = bert.encode(texts, show_progress_bar=False)
        scores = cosine_similarity(embeddings, embeddings)
        np.fill_diagonal(scores, 0.0)
        return scores

    if method in ("struct_aoc", "struct_aoc_baseline", "hybrid_bert_aoc"):
        aocs = [get_requirement_aoc(r) for r in reqs]
        actions = [a.get('action', '') or '' for a in aocs]
        objects = [a.get('object', '') or '' for a in aocs]
        conditions = [a.get('condition', '') or '' for a in aocs]

        all_fields = actions + objects + conditions
        all_emb = bert.encode(all_fields, show_progress_bar=False)
        act_emb = all_emb[:n]
        obj_emb = all_emb[n:2*n]
        cond_emb = all_emb[2*n:]

        # Масковані попарні подібності полів
        sim_act = compute_masked_cosine(act_emb, act_emb, actions, actions)
        sim_obj = compute_masked_cosine(obj_emb, obj_emb, objects, objects)
        sim_cond = compute_masked_cosine(cond_emb, cond_emb, conditions, conditions)
        
        # Перехресна дія-умова: max(Sim(A_i, C_j), Sim(C_i, A_j))
        m_ac = compute_masked_cosine(act_emb, cond_emb, actions, conditions)
        sim_a_c = np.maximum(m_ac, m_ac.T)

        if method == "struct_aoc_baseline":
            # Базова формула (2.1) без компонентного шлюзу: 0.45 obj + 0.35 cond + 0.20 act
            scores = 0.45 * sim_obj + 0.35 * sim_cond + 0.20 * sim_act
            np.fill_diagonal(scores, 0.0)
            return scores

        # Головна дворівнева модель (2.5) з компонентним коефіцієнтом k_ij (2.4)
        comp_bound = np.ones((n, n))
        if p["use_k"]:
            for i in range(n):
                for j in range(n):
                    if components[i] != components[j]:
                        comp_bound[i, j] = p["k_near"] if sim_obj[i, j] >= p["theta"] else p["k_far"]

        w_obj, w_ac, w_act = p["w_obj"], p["w_ac"], p["w_act"]
        if not p["use_ac"]:
            # Абляція без зустрічного доданка «дія–умова»: решта ваг нормується до суми 1
            w_obj, w_ac, w_act = w_obj / (w_obj + w_act), 0.0, w_act / (w_obj + w_act)
        struct_scores = comp_bound * (w_obj * sim_obj + w_ac * sim_a_c + w_act * sim_act)
        np.fill_diagonal(struct_scores, 0.0)

        if method == "struct_aoc":
            return struct_scores

        # hybrid_bert_aoc
        text_emb = bert.encode(texts, show_progress_bar=False)
        bert_sim = cosine_similarity(text_emb, text_emb)
        np.fill_diagonal(bert_sim, 0.0)

        hybrid_scores = alpha * bert_sim + (1.0 - alpha) * struct_scores
        np.fill_diagonal(hybrid_scores, 0.0)
        return hybrid_scores

    if method == "hybrid_bert_rae":
        # Симетричний контроль до гібрида SBERT + AOC: той самий баланс α, структурний канал RAE (2.7)
        rae_scores = compute_pairwise_matrix(reqs, "struct_rae", alpha, bert)
        text_emb = bert.encode(texts, show_progress_bar=False)
        bert_sim = cosine_similarity(text_emb, text_emb)
        hybrid_scores = alpha * bert_sim + (1.0 - alpha) * rae_scores
        np.fill_diagonal(hybrid_scores, 0.0)
        return hybrid_scores

    if method == "struct_rae":
        raes = [get_requirement_rae(r) for r in reqs]
        roles = [r.get('role', '') or '' for r in raes]
        actions = [r.get('action', '') or '' for r in raes]
        entities = [r.get('entity', '') or '' for r in raes]

        all_fields = roles + actions + entities
        all_emb = bert.encode(all_fields, show_progress_bar=False)
        role_emb = all_emb[:n]
        act_emb = all_emb[n:2*n]
        ent_emb = all_emb[2*n:]

        sim_role = compute_masked_cosine(role_emb, role_emb, roles, roles)
        sim_act = compute_masked_cosine(act_emb, act_emb, actions, actions)
        sim_ent = compute_masked_cosine(ent_emb, ent_emb, entities, entities)

        comp_bound = np.zeros((n, n))
        for i in range(n):
            for j in range(n):
                if components[i] == components[j]:
                    comp_bound[i, j] = 1.0
                else:
                    comp_bound[i, j] = 0.80 if sim_ent[i, j] >= 0.48 else 0.15

        scores = comp_bound * (0.50 * sim_ent + 0.35 * sim_act + 0.15 * sim_role)
        np.fill_diagonal(scores, 0.0)
        return scores

    raise ValueError(f"Unknown tracing method: {method}")

def evaluate_impact_directional(
    existing_reqs: List[Any],
    target_text: str,
    target_component: str = "Загальні",
    mode: str = "add",
    target_req_id: Optional[str] = None,
    method: str = "hybrid_bert_aoc",
    threshold: float = 0.42,
    alpha: float = 0.60,
    target_aoc: Optional[Dict[str, str]] = None,
    model: Optional[Any] = None,
    guard_link_enabled: bool = True,
    guard_link_threshold: float = 0.0,
    impact_params: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Спрямоване моделювання впливу при зміненні (modify) або додаванні (add) вимоги.
    
    Для mode='modify' цільова вимога target_req_id обов'язково виключається з кандидатів,
    щоб уникнути тривіального самозв'язку.
    Якщо передано target_aoc (сценарій prepared або надана структура), використовується вона,
    інакше виконується автоматична екстракція AOCExtractor.
    """
    bert = model or get_shared_bert_model()
    ip = {**IMPACT_DEFAULTS, **(impact_params or {})}
    n = len(existing_reqs)

    if n == 0:
        return {
            "affected_requirements": [],
            "candidates": [],
            "affected_count": 0,
            "total_requirements": 0,
            "reduction_percentage": 0.0,
            "mode": mode,
            "method": method,
            "threshold": threshold,
            "alpha": alpha
        }

    # Вилучаємо або використовуємо надані структуровані поля цільової вимоги
    if target_aoc is not None and isinstance(target_aoc, dict):
        t_act = target_aoc.get('action', '') or ''
        t_obj = target_aoc.get('object', '') or ''
        t_cond = target_aoc.get('condition', '') or ''
    else:
        extracted = AOCExtractor().extract(target_text)
        t_act = extracted.get('action', '') or ''
        t_obj = extracted.get('object', '') or ''
        t_cond = extracted.get('condition', '') or ''

    # Отримуємо поля наявних вимог
    cand_indices = []
    for idx, r in enumerate(existing_reqs):
        r_id = getattr(r, 'id', None) or (r.get('id') if isinstance(r, dict) else None) or ""
        r_cid = getattr(r, 'custom_id', None) or (r.get('custom_id') if isinstance(r, dict) else None) or r_id
        
        # Виключення власної вимоги для режиму modify
        if mode == "modify" and target_req_id and (r_id == target_req_id or r_cid == target_req_id):
            continue
        cand_indices.append(idx)

    m = len(cand_indices)
    if m == 0:
        return {
            "affected_requirements": [],
            "candidates": [],
            "affected_count": 0,
            "total_requirements": 0,
            "reduction_percentage": 0.0,
            "mode": mode,
            "method": method,
            "threshold": threshold,
            "alpha": alpha
        }

    cand_reqs = [existing_reqs[i] for i in cand_indices]
    cand_texts = [getattr(r, 'text', '') or (r.get('text', '') if isinstance(r, dict) else '') for r in cand_reqs]
    cand_comps = [get_requirement_component(r) for r in cand_reqs]
    cand_aocs = [get_requirement_aoc(r) for r in cand_reqs]
    
    c_acts = [a.get('action', '') or '' for a in cand_aocs]
    c_objs = [a.get('object', '') or '' for a in cand_aocs]
    c_conds = [a.get('condition', '') or '' for a in cand_aocs]

    # Розрахунок BERT подібності текстів
    bert_sims = np.zeros(m)
    if method in ("baseline_bert", "hybrid_bert_aoc"):
        text_embs = bert.encode([target_text] + cand_texts, show_progress_bar=False)
        bert_sims = cosine_similarity(text_embs[0:1], text_embs[1:])[0]

    # Розрахунок TF-IDF
    tfidf_sims = np.zeros(m)
    if method == "baseline_tfidf":
        for i in range(m):
            v = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5))
            try:
                tf_mat = v.fit_transform([target_text, cand_texts[i]])
                tfidf_sims[i] = float(cosine_similarity(tf_mat[0:1], tf_mat[1:2])[0][0])
            except Exception:
                tfidf_sims[i] = 0.0

    # Розрахунок спрямованих структурних подібностей
    struct_sims = np.zeros(m)
    direct_ents = np.zeros(m)
    guard_links = np.zeros(m)
    act_sims = np.zeros(m)

    if method in ("struct_aoc", "hybrid_bert_aoc"):
        all_field_texts = [t_act, t_obj, t_cond] + c_acts + c_objs + c_conds
        field_embs = bert.encode(all_field_texts, show_progress_bar=False)

        t_act_emb = field_embs[0:1]
        t_obj_emb = field_embs[1:2]
        t_cond_emb = field_embs[2:3]

        c_act_embs = field_embs[3 : 3 + m]
        c_obj_embs = field_embs[3 + m : 3 + 2*m]
        c_cond_embs = field_embs[3 + 2*m : 3 + 3*m]

        sim_obj_obj = compute_masked_cosine(t_obj_emb, c_obj_embs, [t_obj], c_objs)[0]
        sim_cond_obj = compute_masked_cosine(t_cond_emb, c_obj_embs, [t_cond], c_objs)[0]
        sim_obj_cond = compute_masked_cosine(t_obj_emb, c_cond_embs, [t_obj], c_conds)[0]

        sim_cond_act = compute_masked_cosine(t_cond_emb, c_act_embs, [t_cond], c_acts)[0]
        sim_act_cond = compute_masked_cosine(t_act_emb, c_cond_embs, [t_act], c_conds)[0]
        sim_cond_cond = compute_masked_cosine(t_cond_emb, c_cond_embs, [t_cond], c_conds)[0]
        sim_act_act = compute_masked_cosine(t_act_emb, c_act_embs, [t_act], c_acts)[0]

        for i in range(m):
            d_ent = float(max(sim_obj_obj[i], sim_cond_obj[i], sim_obj_cond[i]))
            # Покриває обидва напрями динамічного зв'язку (подія-тригер та guard-обмеження)
            # Подібність умов (з ваговим множником cc_weight) враховує спільну передумову двох вимог,
            # наприклад однакову подію-тригер, коли пряме зіставлення «дія–умова» відсутнє.
            g_link = float(max(sim_cond_act[i], sim_act_cond[i], ip["cc_weight"] * sim_cond_cond[i]))
            if not guard_link_enabled or g_link < guard_link_threshold:
                g_link = 0.0
            a_sim = float(sim_act_act[i])

            direct_ents[i] = d_ent
            guard_links[i] = g_link
            act_sims[i] = a_sim

            same_comp = (target_component == cand_comps[i])
            base = 0.50 * d_ent + 0.30 * g_link + 0.20 * a_sim
            rel = max(d_ent, g_link)
            if same_comp or ip["gate"] == "none":
                struct_sims[i] = base
            elif ip["gate"] == "attenuate":
                # Абляційний варіант: послаблення за зразком (2.4) замість шлюзу (2.10)
                struct_sims[i] = (ip["k_near"] if rel >= ip["theta"] else ip["k_far"]) * base
            elif rel >= ip["gate_threshold"]:
                # Компонентний шлюз (2.10): сильний міжкомпонентний зв'язок оцінюється за найсильнішою ознакою
                struct_sims[i] = 0.65 * rel + 0.35 * max(a_sim, d_ent)
            else:
                struct_sims[i] = 0.10 * rel

    candidates = []
    affected_ids = []

    for i in range(m):
        req_obj = cand_reqs[i]
        rid = str(getattr(req_obj, 'id', None) or (req_obj.get('id') if isinstance(req_obj, dict) else cand_indices[i]))
        rcid = str(getattr(req_obj, 'custom_id', None) or (req_obj.get('custom_id') if isinstance(req_obj, dict) else rid))

        if method == "baseline_tfidf":
            final_score = float(tfidf_sims[i])
        elif method == "baseline_bert":
            final_score = float(bert_sims[i])
        elif method == "struct_aoc":
            final_score = float(struct_sims[i])
        else: # hybrid_bert_aoc
            final_score = float(alpha * bert_sims[i] + (1.0 - alpha) * struct_sims[i])

        if final_score >= threshold:
            affected_ids.append(rid)
            candidates.append({
                "requirement_id": rid,
                "custom_id": rcid,
                "text": cand_texts[i],
                "component": cand_comps[i],
                "similarity_score": round(final_score, 4),
                "bert_score": round(float(bert_sims[i]), 4),
                "struct_score": round(float(struct_sims[i]), 4),
                "details": {
                    "direct_ent": round(float(direct_ents[i]), 4),
                    "guard_link": round(float(guard_links[i]), 4),
                    "act_sim": round(float(act_sims[i]), 4),
                    "same_component": (target_component == cand_comps[i])
                }
            })

    # Сортуємо кандидатів за спаданням бала
    candidates.sort(key=lambda c: c["similarity_score"], reverse=True)

    affected_count = len(candidates)
    reduction = ((m - affected_count) / m * 100.0) if m > 0 else 0.0

    return {
        "affected_requirements": affected_ids,
        "candidates": candidates,
        "affected_count": affected_count,
        "total_requirements": m,
        "reduction_percentage": round(reduction, 1),
        "mode": mode,
        "method": method,
        "threshold": threshold,
        "alpha": alpha
    }

def compute_confusion_and_metrics(
    predicted_pairs: Set[Tuple[str, str]], 
    ground_truth_pairs: Optional[Set[Tuple[str, str]]], 
    total_requirements: int
) -> Dict[str, Any]:
    """
    Єдиний розрахунок метрик якості (Precision, Recall, F1, FDR).
    Коректно розмежовує крайові випадки:
    - Відсутній еталон (ground_truth_pairs is None): повертає evaluated=False, метрики None ('не оцінено').
    - Порожній еталон (ground_truth_pairs is not None, len=0): еталон заданий, позитивних зв'язків 0.
      Якщо є передбачені пари, всі вони є хибними (FP=cand_count, TP=0, FN=0, P=0, FDR=1.0).
    - Якщо передбачення порожнє (cand_count=0): FDR невизначений (None).
    """
    cand_count = len(predicted_pairs)
    total_pairs = total_requirements * (total_requirements - 1) // 2

    # 1. Еталон не заданий (не розмічено)
    if ground_truth_pairs is None:
        return {
            "evaluated": False,
            "tp": 0, "fp": 0, "fn": 0, "tn": total_pairs - cand_count,
            "candidates": cand_count,
            "precision": None,
            "recall": None,
            "f1": None,
            "fdr": None
        }

    # 2. Порожній еталон (ground truth заданий, але в ньому 0 позитивних зв'язків)
    if len(ground_truth_pairs) == 0:
        return {
            "evaluated": True,
            "tp": 0,
            "fp": cand_count,
            "fn": 0,
            "tn": total_pairs - cand_count,
            "candidates": cand_count,
            "precision": 0.0 if cand_count > 0 else 1.0,
            "recall": 1.0 if cand_count == 0 else 0.0,
            "f1": 0.0,
            "fdr": 1.0 if cand_count > 0 else None
        }

    truth = {normalize_pair(u, v) for u, v in ground_truth_pairs}
    pred = {normalize_pair(u, v) for u, v in predicted_pairs}

    tp = len(pred & truth)
    fp = len(pred - truth)
    fn = len(truth - pred)
    tn = total_pairs - tp - fp - fn

    p = (tp / (tp + fp)) if (tp + fp) > 0 else 0.0
    r = (tp / (tp + fn)) if (tp + fn) > 0 else 0.0
    f1 = (2.0 * tp / (2.0 * tp + fp + fn)) if (2.0 * tp + fp + fn) > 0 else 0.0
    fdr = (fp / (tp + fp)) if (tp + fp) > 0 else None

    return {
        "evaluated": True,
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "candidates": cand_count,
        "precision": p,
        "recall": r,
        "f1": f1,
        "fdr": fdr
    }
