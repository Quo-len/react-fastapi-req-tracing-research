"""
Експериментальні набори даних для дослідження методів трасування вимог.

Підтримує два режими завантаження:
1. Калібрований науковий бенчмарк (за замовчуванням):
   - dataset_s.json (20 вимог)
   - dataset_m.json (60 вимог, 4 модулі, 110 еталонних зв'язків)
   - new_requirement.json (REQ-NEW-01, 5 точок впливу)
   - dataset_l.json (300 вимог для стрес-тесту)
   Забезпечує 100% повторюваність наукових експериментів та верифікацію гіпотез.

2. Повністю сирі дані з окремої папки (from_raw=True):
   - server/experiments/data/raw/ (текстові файли .txt без штучних полів)
   - server/experiments/data/ground_truth/ (JSON-файли з еталонними парами)
   Виконує автоматичну екстракцію AOC/RAE структури на льоту з сирого тексту.
"""

import os
import json
import re
from typing import List, Dict, Tuple, Optional

BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
GT_DIR = os.path.join(DATA_DIR, "ground_truth")

class RequirementItem:
    def __init__(
        self, 
        req_id: str, 
        text: str, 
        component: str = "Загальні", 
        aoc: Optional[Dict[str, str]] = None, 
        rae: Optional[Dict[str, str]] = None
    ):
        self.id = req_id
        self.text = text
        self.component = component
        
        # Якщо структурні поля не передані заздалегідь, система вилучає їх з сирого тексту на льоту
        if aoc is None:
            from logic.structuring import AOCExtractor
            self.aoc = AOCExtractor().extract(text)
        else:
            self.aoc = aoc
            
        if rae is None:
            from logic.structuring import RAEExtractor
            self.rae = RAEExtractor().extract(text)
        else:
            self.rae = rae
            
        self.structured_data = json.dumps(self.aoc, ensure_ascii=False)

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "text": self.text,
            "component": self.component,
            "aoc": self.aoc,
            "rae": self.rae
        }

def load_raw_requirements_file(filepath: str) -> List[RequirementItem]:
    """
    Зчитує повністю сирий текстовий файл вимог.
    Розбирає структуру за секційними заголовками (# Модуль) та рядками (ID: Текст).
    Для кожної вимоги система на льоту автоматично вилучає структуру AOC/RAE.
    """
    reqs = []
    current_component = "Загальні"
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith("#"):
                current_component = line.lstrip("#").strip()
                continue
            
            match = re.match(r"^([A-Za-z0-9\-_]+)\s*[:.]\s*(.+)$", line)
            if match:
                req_id = match.group(1).strip()
                text = match.group(2).strip()
                reqs.append(RequirementItem(req_id=req_id, text=text, component=current_component))
            else:
                req_count = len(reqs) + 1
                reqs.append(RequirementItem(req_id=f"REQ-{req_count:03d}", text=line, component=current_component))
    return reqs

def load_ground_truth(filepath: str) -> Tuple[List[Tuple[str, str]], List[str]]:
    """Зчитує експертну еталонну розмітку для перевірки точності."""
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    pairs = [tuple(p) for p in data.get("ground_truth_pairs", [])]
    cross = data.get("cross_cutting_ids", [])
    return pairs, cross

def _load_json(filename: str) -> Dict:
    path = os.path.join(DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# ==============================================================================
# 1. ЗАВАНТАЖЕННЯ DATASET-S (Small: 20 вимог)
# ==============================================================================
_data_s = _load_json("dataset_s.json")

def build_dataset_small(from_raw: bool = False) -> Tuple[List[RequirementItem], List[Tuple[str, str]]]:
    """Повертає Dataset-S (20 вимог) та еталонні зв'язки Ground Truth."""
    if from_raw:
        raw_path = os.path.join(RAW_DIR, "requirements_s.txt")
        gt_path = os.path.join(GT_DIR, "ground_truth_s.json")
        if os.path.exists(raw_path) and os.path.exists(gt_path):
            return load_raw_requirements_file(raw_path), load_ground_truth(gt_path)[0]
            
    reqs = [
        RequirementItem(r["id"], r["text"], r["component"], r["aoc"], r["rae"])
        for r in _data_s["requirements"]
    ]
    gt_pairs = [tuple(p) for p in _data_s["ground_truth_pairs"]]
    return reqs, gt_pairs

# ==============================================================================
# 2. ЗАВАНТАЖЕННЯ DATASET-M (Medium: 60 вимог, 4 модулі)
# ==============================================================================
_data_m = _load_json("dataset_m.json")

COMPONENTS = _data_m.get("components", [
    "Автентифікація та доступ",
    "Керування вимогами та проектами",
    "Трасування та семантичний аналіз",
    "Експорт та аналітична звітність"
])

CROSS_CUTTING_REQUIREMENT_IDS = _data_m.get("cross_cutting_ids", [
    "REQ-S-13", "REQ-M-22", "REQ-M-40", "REQ-M-57", "REQ-NEW-01"
])

_data_eng = _load_json("dataset_eng.json")

def build_dataset_english(from_raw: bool = False) -> Tuple[List[RequirementItem], List[Tuple[str, str]]]:
    """Повертає Dataset-Eng (50 вимог E-Banking)."""
    reqs = [
        RequirementItem(r["id"], r["text"], r.get("component", "Загальні"))
        for r in _data_eng["requirements"]
    ]
    gt_pairs = [tuple(p) for p in _data_eng.get("ground_truth_pairs", [])]
    return reqs, gt_pairs

def build_dataset_medium(from_raw: bool = False) -> Tuple[List[RequirementItem], List[Tuple[str, str]]]:
    """Повертає Dataset-M (60 вимог) та розмітку еталонних системних зв'язків."""
    if from_raw:
        raw_path = os.path.join(RAW_DIR, "requirements_m.txt")
        gt_path = os.path.join(GT_DIR, "ground_truth_m.json")
        if os.path.exists(raw_path) and os.path.exists(gt_path):
            return load_raw_requirements_file(raw_path), load_ground_truth(gt_path)[0]

    reqs = [
        RequirementItem(r["id"], r["text"], r["component"], r["aoc"], r["rae"])
        for r in _data_m["requirements"]
    ]
    gt_pairs = [tuple(p) for p in _data_m["ground_truth_pairs"]]
    return reqs, gt_pairs

# ==============================================================================
# 3. СЦЕНАРІЙ ДОДАВАННЯ НОВОЇ ВИМОГИ (Change Impact Analysis)
# ==============================================================================
_data_new = _load_json("new_requirement.json")
_nr = _data_new["requirement"]

NEW_REQUIREMENT = RequirementItem(
    req_id=_nr["id"],
    text=_nr["text"],
    component=_nr["component"],
    aoc=_nr["aoc"],
    rae=_nr["rae"]
)
EXPECTED_IMPACT_PAIRS = [tuple(p) for p in _data_new["expected_impact_pairs"]]

# ==============================================================================
# 4. ЗАВАНТАЖЕННЯ DATASET-L (Large: 300 вимог для стрес-тестування)
# ==============================================================================
_data_l = _load_json("dataset_l.json")

def build_dataset_large() -> List[RequirementItem]:
    """Повертає набір Dataset-L (300 вимог) для перевірки обчислювальної складності O(N^2)."""
    return [
        RequirementItem(r["id"], r["text"], r.get("component", "Загальні"), r.get("aoc"), r.get("rae"))
        for r in _data_l["requirements"]
    ]

# ==============================================================================
# 5. ЗАВАНТАЖЕННЯ DATASET-RENT (Система прокату: 20 вимог)
# ==============================================================================
def build_dataset_rent(from_raw: bool = False) -> Tuple[List[RequirementItem], List[Tuple[str, str]], List[str]]:
    """Повертає Dataset-RENT (20 вимог) та еталонні зв'язки Ground Truth."""
    if from_raw:
        raw_path = os.path.join(RAW_DIR, "requirements_rent.txt")
        gt_path = os.path.join(GT_DIR, "ground_truth_rent.json")
        if os.path.exists(raw_path) and os.path.exists(gt_path):
            pairs, cross = load_ground_truth(gt_path)
            return load_raw_requirements_file(raw_path), pairs, cross
            
    data_rent = _load_json("dataset_rent.json")
    reqs = [
        RequirementItem(r["id"], r["text"], r["component"], r["aoc"], r["rae"])
        for r in data_rent["requirements"]
    ]
    gt_pairs = [tuple(p) for p in data_rent["ground_truth_pairs"]]
    cross_cutting = data_rent.get("cross_cutting_ids", [])
    return reqs, gt_pairs, cross_cutting
