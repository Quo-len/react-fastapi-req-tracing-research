"""
Модуль синтаксичного та функціонального структурування вимог (AOC та RAE).

Забезпечує три взаємодоповнюючі варіанти подання специфікацій:
1. Неструктурований вихідний текст (повне речення).
2. Нотація AOC (Action, Object, Condition) - псевдодинамічна функціональна трійка:
   - Action (A): дія, функція або операційний перехід системи;
   - Object (O): цільовий інформаційний об'єкт або бізнес-сутність;
   - Condition (C): темпоральна guard-умова, перед- або постумова виконання.
3. Нотація RAE (Role, Action, Entity) - рольова специфікація (User Story style):
   - Role (R): актор або ініціатор операції;
   - Action (A): операція системи або дія актора;
   - Entity (E): цільовий ресурс або сутність системи.

Підтримувана граматика та правила екстракції:
- Модальні конструкції:
  * UA: [Суб'єкт] (повинен / повинна / повинно / повинні / має / можуть / слід / необхідно) [бути / мати можливість]? <Дія> <Об'єкт> [<Умова>]
  * EN: [Subject] (shall / must / should / can / will / may) [be / be able to]? <Action> <Object> [<Condition>]
- Межі слів (\\b) запобігають помилковому входженню підрядків.
- Невідомі або відсутні поля повертаються як порожній рядок "", без підміни словами 'the', 'система', 'повинна' або фіктивними значеннями.
"""

import re
import json
from typing import Dict, Optional, Tuple, Any

class AOCExtractor:
    """Вилучення структури Action-Object-Condition (AOC) із тексту вимог."""

    UA_VERBS = [
        'забезпечувати', 'забезпечує', 'забезпечити', 'блокувати', 'блокує', 'заблокувати',
        'надсилати', 'надсилає', 'надіслати', 'відновити', 'відновлює', 'відновлювати',
        'генерувати', 'генерує', 'згенерувати', 'подовжити', 'подовжувати', 'продовжити',
        'підтримувати', 'підтримує', 'завершити', 'завершує', 'вести', 'веде',
        'шифрувати', 'зашифрувати', 'дозволяти', 'дозволяє', 'дозволена', 'дозволено',
        'зберігати', 'зберігає', 'зберегти', 'зберігатися',
        'порівняти', 'порівнювати', 'видалити', 'видаляти', 'видалена', 'видалено',
        'створити', 'створювати', 'редагувати', 'змінити', 'змінювати',
        'класифікуватися', 'класифікувати', 'попереджати', 'попередити',
        'встановити', 'встановлювати', 'виділяти', 'вилучати',
        'розраховувати', 'розрахувати', 'обчислювати', 'обчислити', 'фіксувати', 'зафіксувати',
        'візуалізувати', 'відображати', 'відобразити', 'показувати', 'показати',
        'формувати', 'сформувати', 'виявляти', 'виявити', 'експортувати', 'імпортувати',
        'авторизувати', 'автентифікувати', 'перевіряти', 'перевірити', 'застосовувати',
        'сканувати', 'просканувати', 'знижувати', 'підвищувати', 'використовувати',
        'вимагати', 'вимагає', 'призначати', 'призначити', 'виконувати', 'виконати',
        'парситися', 'парсити', 'присвоєно', 'присвоїти', 'шукати', 'підсвічувати',
        'зв\'язати', 'зв’язати', 'підтвердити', 'підтверджувати', 'мати', 'містити',
        'перевищувати', 'додаватися', 'переглядати', 'перегляду', 'читати', 'читання'
    ]

    EN_VERBS = [
        'authenticate', 'authenticates', 'authenticated',
        'authorize', 'authorizes', 'authorized',
        'encrypt', 'encrypts', 'encrypted',
        'decrypt', 'decrypts', 'decrypted',
        'lock', 'locks', 'locked',
        'unlock', 'unlocks', 'unlocked',
        'log out', 'logged out', 'logout', 'log in', 'login',
        'create', 'creates', 'created',
        'read', 'reads',
        'update', 'updates', 'updated',
        'delete', 'deletes', 'deleted',
        'show', 'shows', 'display', 'displays',
        'validate', 'validates', 'validated', 'verify', 'verifies', 'verified',
        'send', 'sends', 'sent', 'receive', 'receives', 'received',
        'process', 'processes', 'processed',
        'calculate', 'calculates', 'calculated', 'compute', 'computes',
        'support', 'supports', 'supported',
        'generate', 'generates', 'generated',
        'extend', 'extends', 'extended',
        'terminate', 'terminates', 'terminated',
        'store', 'stores', 'stored', 'save', 'saves', 'saved',
        'export', 'exports', 'exported', 'import', 'imports', 'imported',
        'filter', 'filters', 'filtered',
        'search', 'searches', 'searched',
        'scan', 'scans', 'scanned',
        'notify', 'notifies', 'notified',
        'audit', 'audits', 'audited',
        'track', 'tracks', 'tracked',
        'transfer', 'transfers', 'transferred',
        'block', 'blocks', 'blocked',
        'allow', 'allows', 'allowed',
        'require', 'requires', 'required',
        'provide', 'provides', 'provided',
        'maintain', 'maintains', 'maintained',
        'record', 'records', 'recorded',
        'flag', 'flags', 'flagged',
        'implement', 'implements', 'implemented',
        'rotate', 'rotates', 'rotated',
        'scrub', 'scrubs', 'scrubbed',
        'reset', 'resets',
        'expire', 'expires', 'expired',
        'place', 'places', 'placed',
        'download', 'downloads', 'downloaded',
        'cancel', 'cancels', 'canceled', 'cancelled',
        'appear', 'appears',
        'format', 'formats', 'formatted',
        'fetch', 'fetches', 'fetching',
        'deliver', 'delivers', 'delivered',
        'take', 'takes', 'taken',
        'retain', 'retains', 'retained',
        'comply', 'complies',
        'accept', 'accepts', 'accepted'
    ]

    COND_MARKERS_UA = [
        'лише після', 'тільки після', 'перед тим як', 'до того як', 'у разі', 'в разі',
        'за умови', 'якщо', 'коли', 'після', 'протягом', 'перед', 'при', 'до', 'виключно для',
        'лише для', 'тільки для'
    ]

    COND_MARKERS_EN = [
        'only after', 'prior to', 'in case of', 'provided that', 'so that',
        'if', 'when', 'after', 'upon', 'while', 'before', 'during', 'where', 'unless',
        'within', 'for a minimum of', 'up to'
    ]

    MODAL_UA_RE = re.compile(
        r'\b(?:повинен|повинна|повинно|повинні|має|мають|може|можуть|слід|необхідно)\s+(?:мати\s+можливість\s+|бути\s+автоматично\s+|бути\s+)?([а-яіїєґ]+)',
        re.IGNORECASE
    )

    MODAL_EN_RE = re.compile(
        r'\b(?:shall|must|should|can|will|may)\s+(?:be\s+able\s+to\s+|be\s+automatically\s+|be\s+)?([a-z]+)',
        re.IGNORECASE
    )

    STOP_OBJECT_PREFIXES = [
        'the', 'a', 'an', 'all', 'to', 'for', 'of', 'in', 'on', 'with', 'using',
        'для', 'про', 'щодо', 'за', 'із', 'з', 'зі', 'по', 'на', 'в', 'у', 'та'
    ]

    def extract(self, text: str) -> Dict[str, str]:
        if not text or not text.strip():
            return {"action": "", "object": "", "condition": "", "variant": "AOC"}

        raw_text = text.strip()
        t_lower = raw_text.lower()

        # 1. Виділення умови (Condition)
        condition = ""
        cond_span = None
        all_markers = self.COND_MARKERS_UA + self.COND_MARKERS_EN
        for m in sorted(all_markers, key=len, reverse=True):
            match = re.search(r'\b' + re.escape(m) + r'\b', t_lower)
            if match:
                condition = raw_text[match.start():].strip().rstrip('.')
                cond_span = (match.start(), len(raw_text))
                break

        # 2. Виділення дії (Action)
        action = ""
        action_match_span = None

        # Спершу шукаємо дію після модального слова
        m_ua = self.MODAL_UA_RE.search(raw_text)
        if m_ua:
            cand = m_ua.group(1).lower()
            if cand not in ['бути', 'мати']:
                action = cand
                action_match_span = m_ua.span(1)
            else:
                action = cand
                action_match_span = m_ua.span(1)

        if not action:
            m_en = self.MODAL_EN_RE.search(raw_text)
            if m_en:
                cand = m_en.group(1).lower()
                action = cand
                action_match_span = m_en.span(1)

        # Якщо модальна конструкція не дала дії, шукаємо у словниках
        if not action:
            for v in sorted(self.UA_VERBS + self.EN_VERBS, key=len, reverse=True):
                vm = re.search(r'\b' + re.escape(v) + r'\b', t_lower)
                if vm:
                    action = v
                    action_match_span = vm.span()
                    break

        # 3. Виділення об'єкта (Object)
        obj = ""
        if action_match_span:
            # Текст після дії та до початку умови
            end_pos = cond_span[0] if cond_span else len(raw_text)
            after_act = raw_text[action_match_span[1]:end_pos].strip()

            # Очищуємо від прийменників та стоп-слів на початку
            words = after_act.split()
            while words and words[0].lower() in self.STOP_OBJECT_PREFIXES:
                words.pop(0)

            obj = " ".join(words).strip().rstrip('.,;')

        # Додаткова перевірка: об'єкт не повинен бути фіктивним стоп-словом або порожнім
        if obj.lower() in ['the', 'a', 'an', 'система', 'користувач', 'system', 'user', 'it']:
            obj = ""

        return {
            "action": action.strip(),
            "object": obj.strip(),
            "condition": condition.strip(),
            "variant": "AOC"
        }


class RAEExtractor:
    """Вилучення структури Role-Action-Entity (RAE) із тексту вимог."""

    ROLES_UA = [
        'адміністратор', 'адмін', 'аналітик', 'користувач', 'менеджер',
        'оператор', 'клієнт', 'працівник', 'система', 'аудитор', 'інженер'
    ]

    ROLES_EN = [
        'admin', 'administrator', 'analyst', 'user', 'users', 'manager',
        'operator', 'customer', 'client', 'worker', 'employee', 'system',
        'auditor', 'viewer', 'mobile app', 'engine'
    ]

    def __init__(self):
        self.aoc_extractor = AOCExtractor()

    def extract(self, text: str) -> Dict[str, str]:
        if not text or not text.strip():
            return {"role": "", "action": "", "entity": "", "variant": "RAE"}

        raw_text = text.strip()
        t_lower = raw_text.lower()

        # 1. Визначення ролі (Role)
        role = ""
        all_roles = self.ROLES_UA + self.ROLES_EN
        for r in sorted(all_roles, key=len, reverse=True):
            if re.search(r'\b' + re.escape(r) + r'\b', t_lower):
                role = r
                break

        # 2. Дія (Action)
        aoc = self.aoc_extractor.extract(raw_text)
        action = aoc["action"]

        # 3. Сутність (Entity)
        # Сутність в RAE відповідає цільовому бізнес-ресурсу (Object в AOC)
        entity = aoc["object"]

        # Якщо сутність не визначилась через об'єкт, шукаємо іменникову групу
        if not entity and aoc["condition"]:
            entity = aoc["condition"]

        return {
            "role": role.strip(),
            "action": action.strip(),
            "entity": entity.strip(),
            "variant": "RAE"
        }


def extract_all_variants(text: str) -> Dict[str, Any]:
    """Генерує повний контейнер структурування з роздільними AOC та RAE поданнями."""
    aoc = AOCExtractor().extract(text)
    rae = RAEExtractor().extract(text)
    return {
        "raw": text,
        "aoc": aoc,
        "rae": rae,
        "confirmed": False
    }


def structure_requirement(text: str, variant: str = "AOC") -> str:
    """Серіалізує структуровані поля у JSON-рядок для збереження в базі даних."""
    res = extract_all_variants(text)
    return json.dumps(res, ensure_ascii=False)


def get_requirement_aoc(req: Any) -> Dict[str, str]:
    """
    Безпечно вилучає поля AOC з об'єкта або словника вимоги.
    Підтримує новий вкладений формат, спадкові JSON-структури та екстракцію на льоту.
    """
    # 1. Прямий доступ до атрибута aoc
    if hasattr(req, 'aoc') and isinstance(req.aoc, dict) and req.aoc:
        return {
            "action": req.aoc.get("action") or "",
            "object": req.aoc.get("object") or "",
            "condition": req.aoc.get("condition") or "",
            "variant": "AOC"
        }

    # 2. Розбір structured_data
    sdata = None
    if hasattr(req, 'structured_data'):
        sdata = req.structured_data
    elif isinstance(req, dict):
        sdata = req.get('structured_data') or req.get('aoc')

    if isinstance(sdata, str) and sdata.strip():
        try:
            parsed = json.loads(sdata)
            if isinstance(parsed, dict):
                if "aoc" in parsed and isinstance(parsed["aoc"], dict):
                    return {
                        "action": parsed["aoc"].get("action") or "",
                        "object": parsed["aoc"].get("object") or "",
                        "condition": parsed["aoc"].get("condition") or "",
                        "variant": "AOC"
                    }
                # Спадковий прямий словник AOC
                return {
                    "action": parsed.get("action") or "",
                    "object": parsed.get("object") or "",
                    "condition": parsed.get("condition") or "",
                    "variant": "AOC"
                }
        except Exception:
            pass
    elif isinstance(sdata, dict):
        if "aoc" in sdata and isinstance(sdata["aoc"], dict):
            return {
                "action": sdata["aoc"].get("action") or "",
                "object": sdata["aoc"].get("object") or "",
                "condition": sdata["aoc"].get("condition") or "",
                "variant": "AOC"
            }
        return {
            "action": sdata.get("action") or "",
            "object": sdata.get("object") or "",
            "condition": sdata.get("condition") or "",
            "variant": "AOC"
        }

    # 3. Екстракція на льоту з тексту
    text = getattr(req, 'text', None) or (req.get('text') if isinstance(req, dict) else "")
    return AOCExtractor().extract(text)


def get_requirement_rae(req: Any) -> Dict[str, str]:
    """
    Безпечно вилучає поля RAE з об'єкта або словника вимоги.
    Гарантує незалежність RAE від полів AOC.
    """
    # 1. Прямий доступ до атрибута rae
    if hasattr(req, 'rae') and isinstance(req.rae, dict) and req.rae:
        return {
            "role": req.rae.get("role") or "",
            "action": req.rae.get("action") or "",
            "entity": req.rae.get("entity") or "",
            "variant": "RAE"
        }

    # 2. Розбір structured_data
    sdata = None
    if hasattr(req, 'structured_data'):
        sdata = req.structured_data
    elif isinstance(req, dict):
        sdata = req.get('structured_data') or req.get('rae')

    if isinstance(sdata, str) and sdata.strip():
        try:
            parsed = json.loads(sdata)
            if isinstance(parsed, dict) and "rae" in parsed and isinstance(parsed["rae"], dict):
                return {
                    "role": parsed["rae"].get("role") or "",
                    "action": parsed["rae"].get("action") or "",
                    "entity": parsed["rae"].get("entity") or "",
                    "variant": "RAE"
                }
        except Exception:
            pass
    elif isinstance(sdata, dict) and "rae" in sdata and isinstance(sdata["rae"], dict):
        return {
            "role": sdata["rae"].get("role") or "",
            "action": sdata["rae"].get("action") or "",
            "entity": sdata["rae"].get("entity") or "",
            "variant": "RAE"
        }

    # 3. Екстракція на льоту з тексту
    text = getattr(req, 'text', None) or (req.get('text') if isinstance(req, dict) else "")
    return RAEExtractor().extract(text)


def get_requirement_component(req: Any) -> str:
    """Визначає компонент вимоги з пріоритетом: component -> category -> file_name -> 'Загальні'."""
    comp = getattr(req, 'component', None) or (req.get('component') if isinstance(req, dict) else None)
    if comp and comp.strip():
        return comp.strip()

    cat = getattr(req, 'category', None) or (req.get('category') if isinstance(req, dict) else None)
    if cat and cat.strip() and cat.strip() not in ["Functional", "Medium", "manual"]:
        return cat.strip()

    fn = getattr(req, 'file_name', None) or (req.get('file_name') if isinstance(req, dict) else None)
    if fn and fn.strip() and fn.strip() != "manual":
        # Якщо file_name має вигляд 'requirements_m.txt', не використовуємо його як компонент
        clean = fn.replace(".txt", "").replace(".md", "").replace("requirements_", "").strip()
        if clean and clean not in ["manual", "m", "s", "eng", "rent"]:
            return clean

    return "Загальні"


def calculate_field_similarity(val1: Optional[str], val2: Optional[str]) -> float:
    """
    Обчислення подібності двох текстових значень структурних полів.
    Застосовує маскування: якщо будь-яке зі значень порожнє, подібність строго дорівнює 0.0.
    """
    if not val1 or not val2:
        return 0.0
    s1, s2 = val1.strip().lower(), val2.strip().lower()
    if not s1 or not s2:
        return 0.0
    if s1 == s2:
        return 1.0
    if s1 in s2 or s2 in s1:
        return 0.85

    def char_ngrams(text, n):
        return set(text[i:i+n] for i in range(max(len(text) - n + 1, 0)))

    bi1, bi2 = char_ngrams(s1, 2), char_ngrams(s2, 2)
    tri1, tri2 = char_ngrams(s1, 3), char_ngrams(s2, 3)
    dice_bi = (2.0 * len(bi1 & bi2)) / (len(bi1) + len(bi2)) if (bi1 and bi2) else 0.0
    dice_tri = (2.0 * len(tri1 & tri2)) / (len(tri1) + len(tri2)) if (tri1 and tri2) else 0.0

    t1 = set(re.findall(r'\w+', s1))
    t2 = set(re.findall(r'\w+', s2))
    jaccard = len(t1 & t2) / len(t1 | t2) if (t1 and t2) else 0.0

    stems1 = {w[:4] for w in t1 if len(w) >= 3}
    stems2 = {w[:4] for w in t2 if len(w) >= 3}
    stem_dice = (2.0 * len(stems1 & stems2)) / (len(stems1) + len(stems2)) if (stems1 and stems2) else 0.0
    return max(dice_bi * 0.9, dice_tri, jaccard, stem_dice)


def calculate_structural_similarity(struct1_json: str, struct2_json: str) -> float:
    """Застарілий евристичний розрахунок структурної близькості для зворотної сумісності."""
    if not struct1_json or not struct2_json:
        return 0.0
    try:
        s1 = json.loads(struct1_json) if isinstance(struct1_json, str) else struct1_json
        s2 = json.loads(struct2_json) if isinstance(struct2_json, str) else struct2_json
    except Exception:
        return 0.0

    if not isinstance(s1, dict) or not isinstance(s2, dict):
        return 0.0

    aoc1 = s1.get("aoc", s1)
    aoc2 = s2.get("aoc", s2)

    sim_act = calculate_field_similarity(aoc1.get("action"), aoc2.get("action"))
    sim_obj = calculate_field_similarity(aoc1.get("object"), aoc2.get("object"))
    sim_cond = calculate_field_similarity(aoc1.get("condition"), aoc2.get("condition"))

    # Ваги формули (2.1)
    return 0.45 * sim_obj + 0.35 * sim_act + 0.20 * sim_cond
