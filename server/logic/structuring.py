import re
import json
from typing import Dict, List, Optional

class AOCExtractor:
    """Variant 1: Action-Object-Condition"""
    VERBS = {
        'en': ['create', 'read', 'update', 'delete', 'show', 'display', 'validate', 'send', 'receive', 'process', 'calculate'],
        'ua': ['створити', 'редагувати', 'видалити', 'відобразити', 'перевірити', 'надіслати', 'отримати', 'обробити', 'розрахувати'],
        'ru': ['создать', 'редактировать', 'удалить', 'отобразить', 'проверить', 'отправить', 'получить', 'обработать', 'рассчитать']
    }

    def extract(self, text: str) -> Dict:
        text_lower = text.lower()
        action = self._find_action(text_lower)
        obj = self._find_object(text_lower, action)
        condition = self._find_condition(text_lower)
        return {"action": action, "object": obj, "condition": condition, "variant": "AOC"}

    def _find_action(self, text: str) -> Optional[str]:
        for lang in self.VERBS:
            for v in self.VERBS[lang]:
                if v in text: return v
        return None

    def _find_object(self, text: str, action: Optional[str]) -> Optional[str]:
        if action and action in text:
            parts = text.split(action)
            if len(parts) > 1:
                words = parts[1].strip().split()
                if words: return words[0].strip(',.')
        return text.split()[0] if text.split() else None

    def _find_condition(self, text: str) -> Optional[str]:
        markers = ['if', 'when', 'якщо', 'коли', 'если', 'когда']
        for m in markers:
            if m in text:
                parts = text.split(m)
                if len(parts) > 1: return parts[1].strip()
        return None

class RAEExtractor:
    """Variant 2: Role-Action-Entity (User Story style)"""
    ROLES = ['user', 'admin', 'system', 'customer', 'користувач', 'адмін', 'система', 'клієнт']
    
    def extract(self, text: str) -> Dict:
        text_lower = text.lower()
        role = "system"
        for r in self.ROLES:
            if r in text_lower:
                role = r
                break
        
        words = text_lower.split()
        action = words[1] if len(words) > 1 else "unknown"
        entity = " ".join(words[2:4]) if len(words) > 3 else "unknown"
        
        return {"role": role, "action": action, "entity": entity, "variant": "RAE"}

def structure_requirement(text: str, variant: str = "AOC") -> str:
    extractor = RAEExtractor() if variant == "RAE" else AOCExtractor()
    structure = extractor.extract(text)
    return json.dumps(structure, ensure_ascii=False)

def calculate_field_similarity(val1: Optional[str], val2: Optional[str]) -> float:
    """
    [ЗАСТАРІЛИЙ ЕВРИСТИЧНИЙ ПРОТОТИП / DEPRECATED]
    Обчислення подібності двох значень полів структурованої вимоги.
    Використовує комбінацію символьних n-грам (Dice coefficient),
    токен-рівневого Jaccard та стемінгового зіставлення для евристичної
    обробки морфологічно багатих слов'янських мов (українська).
    У робочому середовищі та бенчмарках замінено векторним SentenceTransformer косинусним аналізом.
    """
    if not val1 or not val2: 
        return 0.0
    s1, s2 = val1.strip().lower(), val2.strip().lower()
    if s1 == s2: 
        return 1.0
    if s1 in s2 or s2 in s1:
        return 0.85
    # 1. Character n-gram Dice coefficient (handles Ukrainian morphological inflections)
    def char_ngrams(text, n):
        return set(text[i:i+n] for i in range(max(len(text) - n + 1, 0)))
    bi1, bi2 = char_ngrams(s1, 2), char_ngrams(s2, 2)
    tri1, tri2 = char_ngrams(s1, 3), char_ngrams(s2, 3)
    dice_bi = (2.0 * len(bi1 & bi2)) / (len(bi1) + len(bi2)) if (bi1 and bi2) else 0.0
    dice_tri = (2.0 * len(tri1 & tri2)) / (len(tri1) + len(tri2)) if (tri1 and tri2) else 0.0
    # 2. Token-level Jaccard similarity
    t1 = set(re.findall(r'\w+', s1))
    t2 = set(re.findall(r'\w+', s2))
    jaccard = len(t1 & t2) / len(t1 | t2) if (t1 and t2) else 0.0
    # 3. Stem prefix matching (4-char stems for Slavic inflection groups)
    stems1 = {w[:4] for w in t1 if len(w) >= 3}
    stems2 = {w[:4] for w in t2 if len(w) >= 3}
    stem_dice = (2.0 * len(stems1 & stems2)) / (len(stems1) + len(stems2)) if (stems1 and stems2) else 0.0
    return max(dice_bi * 0.9, dice_tri, jaccard, stem_dice)

def calculate_structural_similarity(struct1_json: str, struct2_json: str) -> float:
    """
    [ЗАСТАРІЛИЙ ЕВРИСТИЧНИЙ ПРОТОТИП / DEPRECATED]
    Евристичний розрахунок структурної схожості з фіксованими вагами без урахування архітектурних меж.
    У робочому середовищі замінено дворівневими моделями AOC/RAE (server.logic.tracing та server.experiments.engine).
    """
    if not struct1_json or not struct2_json: 
        return 0.0
    try:
        s1 = json.loads(struct1_json) if isinstance(struct1_json, str) else struct1_json
        s2 = json.loads(struct2_json) if isinstance(struct2_json, str) else struct2_json
        
        score = 0.0
        v1 = s1.get("variant", "AOC")
        v2 = s2.get("variant", "AOC")
        
        if v1 == "AOC" or v2 == "AOC":
            weights = {"action": 0.40, "object": 0.35, "condition": 0.25}
            for k, w in weights.items():
                sim_k = calculate_field_similarity(s1.get(k), s2.get(k))
                score += w * sim_k
        else: # RAE
            weights = {"role": 0.20, "action": 0.40, "entity": 0.40}
            for k, w in weights.items():
                sim_k = calculate_field_similarity(s1.get(k), s2.get(k))
                score += w * sim_k
        return min(max(score, 0.0), 1.0)
    except: 
        return 0.0

