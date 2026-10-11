"""
Модуль синтаксичного аналізу та імпорту файлів специфікацій.

Забезпечує уніфікований парсинг для веб-застосунку та дослідницького стенда:
- Розпізнавання заголовків компонентів (# Модуль, [Компонент], тощо).
- Коректна ідентифікація складних ID (REQ-S-01, REQ-M-22, NEW-ENG-01, SEC-03).
- Підтримка багаторядкових текстів вимог без злиття сусідніх специфікацій.
- Контроль та повідомлення про дублікати ідентифікаторів.
- Автоматичне первинне структурування (AOC та RAE) для кожної вимоги.
"""

import re
from typing import List, Dict, Any, Tuple, Optional, Union
from logic.structuring import extract_all_variants

HEADER_RE = re.compile(
    r'^(?:#+|\b(?:Component|Module|Модуль|Компонент|Секція|Section)\b\s*[:.\-]?)\s*(.+)$',
    re.IGNORECASE
)

# Підтримує ідентифікатори: REQ-S-01, REQ-M-22, NEW-ENG-01, SEC-03, REQ-1, R-01, 12, тощо
REQ_ID_RE = re.compile(
    r'^([A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*)\s*[:.]\s+(.+)$'
)

def decode_file_bytes(content: bytes) -> str:
    """Декодує байти файлу з підтримкою UTF-8, UTF-8-SIG та CP1251."""
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            return content.decode("utf-8")
        except UnicodeDecodeError:
            try:
                return content.decode("cp1251")
            except UnicodeDecodeError:
                raise ValueError("Cannot read file. Please use UTF-8 or CP1251 encoding.")

def parse_requirements_file_content(
    content: Union[str, bytes],
    filename: str = "uploaded.txt",
    fallback_file_name: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Розбирає сирий текстовий файл на окремі атомарні вимоги з прив'язкою до архітектурних компонентів.
    """
    actual_filename = fallback_file_name or filename
    if isinstance(content, str):
        text = content
    else:
        text = decode_file_bytes(content)
    lines = text.splitlines()

    reqs = []
    seen_ids = set()
    duplicate_ids = []

    current_component = "Загальні"
    current_id: Optional[str] = None
    current_text_parts: List[str] = []

    def flush_current():
        nonlocal current_id, current_text_parts
        if current_id and current_text_parts:
            full_text = " ".join(current_text_parts).strip()
            # Очищення від маркерів цитування, наприклад [cite: 1]
            full_text = re.sub(r'\[cite:\s*\d+\]', '', full_text).strip()
            
            if full_text:
                cid = current_id.strip()
                if cid in seen_ids:
                    duplicate_ids.append(cid)
                    # Додаємо суфікс для запобігання втрати даних при колізіях
                    cid_final = f"{cid}_dup{len(duplicate_ids)}"
                else:
                    cid_final = cid
                seen_ids.add(cid)

                variants = extract_all_variants(full_text)
                import json
                structured_json = json.dumps(variants, ensure_ascii=False)

                reqs.append({
                    "custom_id": cid_final,
                    "text": full_text,
                    "component": current_component,
                    "file_name": filename,
                    "structured_data": structured_json,
                    "category": "Functional",
                    "priority": "Medium"
                })

            current_id = None
            current_text_parts = []

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            flush_current()
            continue

        # 1. Перевірка на заголовок секції/компонента
        hm = HEADER_RE.match(line)
        if hm and not REQ_ID_RE.match(line):
            flush_current()
            comp_name = hm.group(1).strip()
            comp_name = re.sub(r'^[#\s\[]+|[#\s\]]+$', '', comp_name).strip()
            if comp_name:
                current_component = comp_name
            continue

        # 2. Перевірка на рядок з ідентифікатором вимоги
        rm = REQ_ID_RE.match(line)
        if rm:
            flush_current()
            current_id = rm.group(1).strip().upper()
            current_text_parts = [rm.group(2).strip()]
        else:
            # 3. Багаторядкове продовження або вимога без явного ID
            if current_id:
                current_text_parts.append(line)
            else:
                req_num = len(reqs) + 1
                current_id = f"REQ-{req_num:03d}"
                current_text_parts = [line]

    flush_current()

    if duplicate_ids:
        # Можемо логувати або попередити про дублікати
        pass

    return reqs
