"""
Скрипт для синхронізації тексту з Markdown-файлів (.md) дисертації у Word-документ (Чорновик.docx)
зі збереженням усіх стилів ДСТУ 3008:2015 (шрифти Times New Roman, відступи абзацу 1,26 см, поля 25/15/20/20 мм,
міжрядковий інтервал 1.5, таблиці з рамками, заголовки, підписи рисунків та списки).

Використання:
    python sync_to_docx.py --part 3        # Оновити лише Розділ 3
    python sync_to_docx.py --part 1        # Оновити лише Розділ 1
    python sync_to_docx.py --part 2        # Оновити лише Розділ 2
    python sync_to_docx.py --part 4        # Оновити лише Розділ 4
    python sync_to_docx.py --part intro    # Оновити лише Вступ
    python sync_to_docx.py --part summary  # Оновити лише Висновки
    python sync_to_docx.py --all           # Оновити всі розділи по черзі
"""

import json
import os
import re
import sys
import shutil
import argparse
import docx
import docx.opc.constants
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls
from lxml import etree
import latex2mathml.converter

# Корінь записки: input/ – тексти Markdown, diagrams/ і figures/ – рисунки, output/ – документ Word.
THESIS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTS_DIR = os.path.join(THESIS_DIR, "input")
OUTPUT_DIR = os.path.join(THESIS_DIR, "output")
DOCX_TEMPLATE = os.path.join(OUTPUT_DIR, "Чорновик.docx")

# Вимоги методичних вказівок кафедри: абзацний відступ 1,26 см; поля ліве 25, праве 15, верхнє й нижнє 20 мм.
INDENT_CM = 1.26
MARGINS_MM = {"left": 25, "right": 15, "top": 20, "bottom": 20}


def apply_page_setup(doc):
    """Однакові поля для всіх секцій документа; абзацний відступ задається кожному абзацу окремо."""
    from docx.shared import Mm
    for section in doc.sections:
        section.left_margin = Mm(MARGINS_MM["left"])
        section.right_margin = Mm(MARGINS_MM["right"])
        section.top_margin = Mm(MARGINS_MM["top"])
        section.bottom_margin = Mm(MARGINS_MM["bottom"])
    apply_base_style(doc)
    apply_header_font(doc)


def _all_paragraphs(doc):
    body = doc.element.body
    yield from body.iter(qn('w:p'))
    for part in _own_headers_footers(doc):
        yield from part._element.iter(qn('w:p'))


def _own_headers_footers(doc, headers_only=False):
    """Лише наявні власні колонтитули: доступ до пов'язаного колонтитула в python-docx створив би новий порожній."""
    seen = set()
    for section in doc.sections:
        parts = [section.header, section.first_page_header, section.even_page_header]
        if not headers_only:
            parts += [section.footer, section.first_page_footer, section.even_page_footer]
        for part in parts:
            if part.is_linked_to_previous:
                continue
            el = part._element
            if id(el) not in seen:
                seen.add(id(el))
                yield part


def shrink_trailing_paragraph(doc):
    """Word вимагає абзац після таблиці в кінці документа; зменшуємо його до 1 пт,
    щоб він не переносився на окрему порожню сторінку після таблиці додатка."""
    body = doc.element.body
    paras = [e for e in body.iterchildren() if e.tag in (qn('w:p'), qn('w:tbl'))]
    if len(paras) < 2 or paras[-1].tag != qn('w:p') or paras[-2].tag != qn('w:tbl'):
        return
    last = paras[-1]
    if ''.join(t.text or '' for t in last.iter(qn('w:t'))).strip():
        return
    pPr = last.find(qn('w:pPr'))
    if pPr is None:
        pPr = OxmlElement('w:pPr')
        last.insert(0, pPr)
    for tag in ('w:spacing', 'w:ind', 'w:rPr'):
        for old_el in pPr.findall(qn(tag)):
            pPr.remove(old_el)
    pPr.append(parse_xml(f'<w:spacing {nsdecls("w")} w:before="0" w:after="0" w:line="20" w:lineRule="exact"/>'))
    pPr.append(parse_xml(f'<w:ind {nsdecls("w")} w:firstLine="0"/>'))
    pPr.append(parse_xml(f'<w:rPr {nsdecls("w")}><w:sz w:val="2"/><w:szCs w:val="2"/></w:rPr>'))
    for r in last.findall(qn('w:r')):
        last.remove(r)


def apply_ukrainian_language(doc):
    """Мова перевірки правопису – українська (uk-UA) за замовчуванням, у стилях і в тексті.

    Шаблон успадкував російську мову (ru-UA, ru-RU), через що Word підкреслював увесь текст.
    Фрагменти, явно позначені англійською (en-*), залишаються англійськими.
    """
    def fix(root):
        for lang in root.iter(qn('w:lang')):
            val = lang.get(qn('w:val'))
            if val is None or not val.startswith('en'):
                lang.set(qn('w:val'), 'uk-UA')

    styles = doc.styles.element
    defaults = styles.find(qn('w:docDefaults'))
    if defaults is not None:
        rpr_default = defaults.find(qn('w:rPrDefault'))
        if rpr_default is None:
            rpr_default = OxmlElement('w:rPrDefault')
            defaults.insert(0, rpr_default)
        rpr = rpr_default.find(qn('w:rPr'))
        if rpr is None:
            rpr = OxmlElement('w:rPr')
            rpr_default.append(rpr)
        if rpr.find(qn('w:lang')) is None:
            rpr.append(OxmlElement('w:lang'))
    fix(styles)
    fix(doc.element.body)
    theme_lang = doc.settings.element.find(qn('w:themeFontLang'))
    if theme_lang is not None:
        theme_lang.set(qn('w:val'), 'uk-UA')


def apply_base_style(doc):
    """Стиль Normal за ДСТУ 3008:2015: Times New Roman 14 пт, інтервал 1,5, відступ 1,26 см, 0 пт до/після.

    Абзаци, які досі успадковували відступ першого рядка від Normal (титульна сторінка, зміст,
    колонтитули), отримують явний нульовий відступ, щоб зміна стилю не зсунула їх верстку.
    """
    from docx.oxml import OxmlElement
    # Обнуляти успадкований відступ можна лише тоді, коли Normal ще не має відступу 1,26 см. Інакше
    # під час часткової синхронізації абзаци інших розділів, яким Word прибрав явний відступ, рівний
    # відступу стилю, втратили б абзацний відступ основного тексту.
    normal_indent = doc.styles['Normal'].paragraph_format.first_line_indent
    already_applied = normal_indent is not None and abs(normal_indent - Cm(INDENT_CM)) < Cm(0.01)
    for p in ([] if already_applied else _all_paragraphs(doc)):
        pPr = p.find(qn('w:pPr'))
        if pPr is None:
            pPr = OxmlElement('w:pPr')
            p.insert(0, pPr)
        ind = pPr.find(qn('w:ind'))
        if ind is None:
            ind = OxmlElement('w:ind')
            pPr.append(ind)
        if ind.get(qn('w:firstLine')) is None and ind.get(qn('w:hanging')) is None:
            ind.set(qn('w:firstLine'), '0')
    style = doc.styles['Normal']
    style.font.name = 'Times New Roman'
    style.font.size = Pt(14)
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn('w:rFonts'))
    if fonts is None:
        fonts = OxmlElement('w:rFonts')
        rpr.insert(0, fonts)
    for attr in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        fonts.set(qn(attr), 'Times New Roman')
    pf = style.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Cm(INDENT_CM)
    # Word перебудовує зміст і колонтитули зі стилів, тому стилі на основі Normal без власного
    # відступу першого рядка не мають успадковувати абзацний відступ основного тексту.
    for st in doc.styles:
        name = (st.name or '').lower()
        if st.type == 1 and (name.startswith('toc') or name in ('header', 'footer', 'caption')):
            if st.paragraph_format.first_line_indent is None:
                st.paragraph_format.first_line_indent = Cm(0)


def apply_header_font(doc):
    """Номер сторінки у верхньому колонтитулі: Times New Roman 14 пт.

    Шрифт задається і в стилі Header (Word зберігає його під час пересохранення), і для кожного прогону поля.
    """
    from docx.oxml import OxmlElement
    if 'Header' in [st.name for st in doc.styles]:
        hstyle = doc.styles['Header']
        hstyle.font.name = 'Times New Roman'
        hstyle.font.size = Pt(14)
        hfonts = hstyle.element.get_or_add_rPr().find(qn('w:rFonts'))
        for attr in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
            hfonts.set(qn(attr), 'Times New Roman')
    for part in _own_headers_footers(doc, headers_only=True):
            for r in part._element.iter(qn('w:r')):
                rpr = r.find(qn('w:rPr'))
                if rpr is None:
                    rpr = OxmlElement('w:rPr')
                    r.insert(0, rpr)
                fonts = rpr.find(qn('w:rFonts'))
                if fonts is None:
                    fonts = OxmlElement('w:rFonts')
                    rpr.insert(0, fonts)
                for attr in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
                    fonts.set(qn(attr), 'Times New Roman')
                for tag in ('w:sz', 'w:szCs'):
                    el = rpr.find(qn(tag))
                    if el is None:
                        el = OxmlElement(tag)
                        rpr.append(el)
                    el.set(qn('w:val'), '28')

PART_MAPPING = {
    "abbreviations": {
        "file": "abbreviations.md",
        "start_pattern": r"^(СКОРОЧЕННЯ|ПЕРЕЛІК\s+УМОВНИХ\s+ПОЗНАЧЕНЬ)",
        "end_pattern": r"^ВСТУП"
    },
    "intro": {
        "file": "intro.md",
        "start_pattern": r"^ВСТУП",
        "end_pattern": r"^РОЗДІЛ\s+1"
    },
    "1": {
        "file": "part-1.md",
        "start_pattern": r"^РОЗДІЛ\s+1",
        "end_pattern": r"^РОЗДІЛ\s+2"
    },
    "2": {
        "file": "part-2.md",
        "start_pattern": r"^РОЗДІЛ\s+2",
        "end_pattern": r"^РОЗДІЛ\s+3"
    },
    "3": {
        "file": "part-3.md",
        "start_pattern": r"^РОЗДІЛ\s+3",
        "end_pattern": r"^РОЗДІЛ\s+4"
    },
    "4": {
        "file": "part-4.md",
        "start_pattern": r"^РОЗДІЛ\s+4\b",
        "end_pattern": r"^(ВИСНОВКИ|ЗАГАЛЬНІ\s+ВИСНОВКИ)\s*$"
    },
    "summary": {
        "file": "summary.md",
        "start_pattern": r"^(ВИСНОВКИ|ЗАГАЛЬНІ\s+ВИСНОВКИ)\s*$",
        "end_pattern": r"^(СПИСОК|ПЕРЕЛІК)\s+ВИКОРИСТАНИХ\s+ДЖЕРЕЛ"
    },
    "references": {
        "file": "references.md",
        "start_pattern": r"^(СПИСОК|ПЕРЕЛІК)\s+ВИКОРИСТАНИХ\s+ДЖЕРЕЛ",
        "end_pattern": r"^ДОДАТОК|^ДОДАТКИ"
    },
    "appendices": {
        "file": "appendices.md",
        "start_pattern": r"^(ДОДАТКИ|ДОДАТОК)",
        # Додатки тягнуться до кінця документа; шаблон ніколи не збігається
        # («$^» збігався з порожнім абзацом і обривав заміну посередині додатків).
        "end_pattern": r"(?!)"
    }
}


class MathConverter:
    """Конвертер математичних виразів LaTeX у формат Office Open XML Math (OMML) для MS Word."""
    def __init__(self):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        thesis_dir = os.path.dirname(script_dir)
        candidates = [
            os.path.join(script_dir, "MML2OMML.XSL"),
            os.path.join(thesis_dir, "MML2OMML.XSL"),
            r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL",
            r"C:\Program Files (x86)\Microsoft Office\root\Office16\MML2OMML.XSL",
            r"C:\Windows\System32\MML2OMML.XSL",
        ]
        self.transform = None
        for c in candidates:
            if os.path.exists(c):
                try:
                    xslt_doc = etree.parse(c)
                    self.transform = etree.XSLT(xslt_doc)
                    break
                except Exception:
                    pass

    def to_omml_element(self, latex_str, *, display=False, font_size=14):
        if self.transform is None:
            raise RuntimeError('MML2OMML.XSL is required to create editable Word equations')
        if not latex_str.strip():
            raise ValueError('Cannot create an empty Word equation')
        clean_latex = latex_str.strip()
        if clean_latex.startswith('$$') and clean_latex.endswith('$$') and len(clean_latex) > 4:
            clean_latex = clean_latex[2:-2].strip()
        elif clean_latex.startswith('$') and clean_latex.endswith('$') and len(clean_latex) > 2:
            clean_latex = clean_latex[1:-1].strip()
        try:
            mml = latex2mathml.converter.convert(clean_latex)
            mml_doc = etree.fromstring(mml)
            omml = self.transform(mml_doc)
            omml_str = etree.tostring(omml, encoding='unicode')
            element = parse_xml(omml_str)
            if element.tag != qn('m:oMath'):
                raise ValueError('Expected an Office Math equation')
            for math_run in element.iter(qn('m:r')):
                props = OxmlElement('w:rPr')
                fonts = OxmlElement('w:rFonts')
                for attr in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
                    fonts.set(qn('w:' + attr), 'Cambria Math')
                props.append(fonts)
                size = OxmlElement('w:sz')
                size.set(qn('w:val'), str(round(font_size * 2)))
                props.append(size)
                math_props = math_run.find(qn('m:rPr'))
                math_run.insert(1 if math_props is not None else 0, props)
            if display:
                wrapper = OxmlElement('m:oMathPara')
                props = OxmlElement('m:oMathParaPr')
                justify = OxmlElement('m:jc')
                justify.set(qn('m:val'), 'center')
                props.append(justify)
                wrapper.append(props)
                wrapper.append(element)
                return wrapper
            return element
        except Exception as exc:
            raise ValueError(f'Cannot convert equation to editable Office Math: {latex_str!r}') from exc

math_converter = MathConverter()


def normalize_to_latex(text):
    """Нормалізація математичного тексту у валідний LaTeX."""
    text = text.strip()
    if text.startswith('$$') and text.endswith('$$') and len(text) > 4:
        text = text[2:-2].strip()
    elif text.startswith('$') and text.endswith('$') and len(text) > 2:
        text = text[1:-1].strip()
        
    # Decimal commas in numbers: 0,45 -> 0.45
    text = re.sub(r'(\d+),(\d+)', r'\1.\2', text)
    text = text.replace(r'\left(', '(').replace(r'\right)', ')')
    text = text.replace(r'\left[', '[').replace(r'\right]', ']')
    
    # Common symbols
    text = text.replace('·', r'\cdot ')
    text = text.replace('∩', r'\cap ')
    text = text.replace('α', r'\alpha ')
    text = re.sub(r'(?<!\\)\balpha\b', r'\\alpha ', text)
    text = text.replace('τ', r'\tau ')
    text = re.sub(r'(?<!\\)\btau\b', r'\\tau ', text)
    text = text.replace('≠', r'\neq ')
    text = text.replace('!=', r'\neq ')
    text = text.replace('≥', r'\ge ')
    text = text.replace('>=', r'\ge ')
    text = text.replace('t̄', r'\bar{t}')
    text = text.replace('∑', r'\sum ')
    
    # Set minus
    text = re.sub(r'(?<=\s)\\(?=\s)', r'\\setminus ', text)
    
    # Subscripts
    text = text.replace('S_AOC^comp', r'S_{AOC}^{comp}')
    text = text.replace('S_H^comp', r'S_H^{comp}')
    text = text.replace('S_AOC', r'S_{AOC}')
    text = text.replace('S_RAE', r'S_{RAE}')
    text = text.replace('S_BERT', r'S_{BERT}')
    text = text.replace('S_impact', r'S_{impact}')
    text = text.replace('w_AC', r'w_{AC}')
    text = text.replace('b_ij', r'b_{ij}')
    text = text.replace('c_ij', r'c_{ij}')
    text = text.replace('F₁', r'F_1')
    
    # Square root
    text = re.sub(r'√\s*\(([^)]+)\)', r'\\sqrt{\1}', text)
    
    # max{ ... } -> \max( ... )
    text = re.sub(r'max\{([^}]+)\}', r'\\max(\1)', text)
    text = re.sub(r'(?<!\\)max\(', r'\\max(', text)
    
    return text.strip()


def clean_math_text(text):
    """Очищення тексту від сирих LaTeX-позначень та конвертація у зрозумілий вигляд для Word."""
    text = re.sub(r'\\frac\{([^{}]+)\}\{([^{}]+)\}', r'(\1 / \2)', text)
    text = re.sub(r'\\sqrt\{([^{}]+)\}', r'√(\1)', text)
    text = re.sub(r'\\tag\{([^{}]+)\}', r'(\1)', text)
    replacements = [
        (r'\tau', 'τ'),
        (r'\alpha', 'α'),
        (r'\cdot', ' · '),
        (r'\times', ' × '),
        (r'\cap', ' ∩ '),
        (r'\setminus', r' \ '),
        (r'\sum', '∑'),
        (r'\bar t', 't̄'),
        (r'\qquad', '   '),
        (r'\quad', '  '),
        (r'\,', ' '),
        (r'\;', ' '),
        (r'\text{', ''),
        (r'\max', 'max'),
        (r'\vec{', ''),
        ('{', ''),
        ('}', ''),
        ('$', ''),
    ]
    for k, v in replacements:
        text = text.replace(k, v)
    return re.sub(r'\s+', ' ', text).strip()


def normalize_caption_dash(text):
    """ДСТУ 3008:2015: «Рисунок 2.1 – Назва», «Таблиця 1.1 – Назва» (тире, а не дефіс)."""
    return re.sub(r'^((?:Рисунок|Таблиця)\s+(?:[А-ЯІЇЄҐ]\.)?[\d\.]+)\s*[-–—:]\s*', r'\1 – ', text)


def parse_markdown(md_text):
    """Розбір markdown тексту на структурні блоки."""
    lines = md_text.splitlines()
    blocks = []
    i = 0
    n = len(lines)

    while i < n:
        raw_line = lines[i]
        line = raw_line.strip()

        if not line:
            i += 1
            continue

        # Пропуск коментарів HTML
        if line.startswith('<!--') and '-->' in line:
            i += 1
            continue
        if line.startswith('<!--'):
            while i < n and '-->' not in lines[i]:
                i += 1
            i += 1
            continue

        # Блоки коду ``` ... ```
        if line.startswith('```'):
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith('```'):
                code_lines.append(lines[i])
                i += 1
            i += 1
            blocks.append({'type': 'code', 'text': '\n'.join(code_lines)})
            continue

        # Заголовки (#, ##, ###)
        if line.startswith('#'):
            match = re.match(r'^(#+)\s*(.+)$', line)
            if match:
                level = len(match.group(1))
                text = match.group(2).strip()
                # Прибираємо жирні зірочки якщо були в назві
                text = re.sub(r'^\*\*(.+)\*\*$', r'\1', text)
                blocks.append({'type': 'heading', 'level': level, 'text': text})
                i += 1
                continue

        # Таблиці Markdown
        if line.startswith('|') and line.endswith('|'):
            table_rows = []
            col_alignments = []
            while i < n and lines[i].strip().startswith('|') and lines[i].strip().endswith('|'):
                row_line = lines[i].strip()
                if re.match(r'^\|[\s\-:|]+\|$', row_line):
                    cols = [c.strip() for c in row_line.strip('|').split('|')]
                    col_alignments = []
                    for c in cols:
                        if c.startswith(':') and c.endswith(':'):
                            col_alignments.append('center')
                        elif c.endswith(':'):
                            col_alignments.append('right')
                        else:
                            col_alignments.append('left')
                else:
                    cells = [c.strip() for c in row_line.strip('|').split('|')]
                    table_rows.append(cells)
                i += 1
            if table_rows:
                blocks.append({'type': 'table', 'rows': table_rows, 'alignments': col_alignments})
            continue

        # Підпис до рисунка: **Рисунок X.Y - Назва**
        fig_match = re.match(r'^\*{0,2}(Рисунок\s+[\d\.]+\s*[-–—:]\s*[^\*]+)\*{0,2}$', line)
        if fig_match and ('РИСУНОК' in line.upper()):
            blocks.append({'type': 'figure_caption', 'text': normalize_caption_dash(fig_match.group(1).strip())})
            i += 1
            continue

        # «Продовження додатка А»: наступна сторінка додатка починається з цього напису, вирівняного праворуч.
        if re.fullmatch(r'Продовження додатка\s+[А-ЯІЇЄҐ]', line):
            blocks.append({'type': 'appendix_continuation', 'text': line})
            i += 1
            continue

        # Підпис до таблиці: Таблиця X.Y - Назва
        tbl_match = re.match(r'^\*{0,2}(Таблиця\s+(?:[А-ЯІЇЄҐ]\.)?[\d\.]+\s*[-–—:]\s*[^\*]+)\*{0,2}$', line)
        if tbl_match and ('ТАБЛИЦЯ' in line.upper()):
            blocks.append({'type': 'table_caption', 'text': normalize_caption_dash(tbl_match.group(1).strip())})
            i += 1
            continue

        # Плейсхолдер або markdown-зображення для рисунка
        if (line.startswith('[') and 'РИСУНК' in line.upper() and line.endswith(']')) or re.match(r'^!\[.*\]\(.*\)$', line):
            blocks.append({'type': 'picture_placeholder', 'text': line})
            i += 1
            continue

        # Окремі формули або математичні блоки ($$...$$ або вирази з (X.Y))
        if line.startswith('$$'):
            m_single = re.match(r'^\$\$(.+?)\$\$\s*(?:\(([0-9]+\.[0-9]+)\))?$', line)
            if m_single:
                raw_eq = m_single.group(1).strip()
                eq_num = f"({m_single.group(2)})" if m_single.group(2) else ""
                blocks.append({'type': 'equation', 'latex': raw_eq, 'eq_number': eq_num})
                i += 1
                continue
            elif line.endswith('$$') and len(line) > 4:
                raw_eq = line[2:-2].strip()
                eq_num = ''
                eq_match = re.search(r'\s*\(([0-9]+\.[0-9]+)\)\s*$', raw_eq)
                if eq_match:
                    eq_num = f"({eq_match.group(1)})"
                    raw_eq = raw_eq[:eq_match.start()].strip()
                blocks.append({'type': 'equation', 'latex': raw_eq, 'eq_number': eq_num})
                i += 1
                continue
            else:
                # multi-line $$
                i += 1
                eq_lines = []
                while i < n and not lines[i].strip().startswith('$$'):
                    eq_lines.append(lines[i].strip())
                    i += 1
                closing_line = lines[i].strip() if i < n else ''
                eq_num = ''
                eq_match = re.search(r'\(([0-9]+\.[0-9]+)\)', closing_line)
                if eq_match:
                    eq_num = f"({eq_match.group(1)})"
                elif i + 1 < n and re.match(r'^\s*\(([0-9]+\.[0-9]+)\)\s*$', lines[i+1].strip()):
                    eq_num = lines[i+1].strip()
                    i += 1
                i += 1
                raw_eq = ' '.join(eq_lines).strip()
                blocks.append({'type': 'equation', 'latex': raw_eq, 'eq_number': eq_num})
                continue

        # Формули без $$ з номером (X.Y)
        eq_match = re.search(r'\s*\(([0-9]+\.[0-9]+)\)\s*$', line)
        if eq_match and ('=' in line or '∩' in line or r'\cap' in line or r'\cdot' in line or '·' in line):
            eq_num = f"({eq_match.group(1)})"
            raw_eq = line[:eq_match.start()].strip()
            if raw_eq.startswith('$$') and raw_eq.endswith('$$'):
                raw_eq = raw_eq[2:-2].strip()
            blocks.append({'type': 'equation', 'latex': raw_eq, 'eq_number': eq_num})
            i += 1
            continue

        # Елементи списку
        list_match = re.match(r'^(\d+[.)]|\-|\*)\s+(.+)$', line)
        if list_match:
            blocks.append({
                'type': 'list_item',
                'marker': list_match.group(1),
                'text': list_match.group(2)
            })
            i += 1
            continue

        # Звичайний текстовий абзац
        para_lines = [line]
        i += 1
        while i < n and lines[i].strip():
            next_l = lines[i].strip()
            if (next_l.startswith('#') or 
                next_l.startswith('|') or 
                next_l.startswith('<!--') or
                re.match(r'^(\d+[.)]|\-|\*)\s+', next_l) or 
                next_l.startswith('[') or 
                re.match(r'^\*{0,2}(Таблиця|Рисунок)\s+(?:[А-ЯІЇЄҐ]\.)?[\d\.]+', next_l)):
                break
            para_lines.append(next_l)
            i += 1
        blocks.append({'type': 'paragraph', 'text': " ".join(para_lines)})

    # Ключ таблиці для table_widths.json: номер з попереднього підпису або літера додатка.
    key = None
    for b in blocks:
        if b['type'] == 'table_caption':
            m = re.search(r'Таблиця\s+((?:[А-ЯІЇЄҐ]\.)?\d+(?:\.\d+)*)', b['text'])
            key = m.group(1) if m else None
        elif b['type'] == 'heading':
            m = re.match(r'ДОДАТОК\s+([А-ЯІЇЄҐ])\b', b['text'].upper())
            key = m.group(1) if m else None
        elif b['type'] == 'table':
            b['width_key'] = key
            key = None
    return blocks


WORD_CHAR_RE = re.compile(r'[a-zA-Zа-яА-ЯіІїЇєЄґҐ0-9]')


def add_formatted_runs(paragraph, text, base_font_size=14, bold_all=False, italic_all=False):
    """Додавання форматованого тексту з підтримкою інлайн-формул $...$, **жирного** та *курсивного* накреслення."""
    tokens = re.split(r'(\$[^$]+\$|\*\*[^*]+\*\*|\*[^*]+\*)', text)
    prev_was_math = False

    for token in tokens:
        if not token:
            continue
        if token.startswith('$') and token.endswith('$') and len(token) > 2:
            latex_code = token[1:-1].strip()
            norm_latex = normalize_to_latex(latex_code)
            omml_elem = math_converter.to_omml_element(norm_latex, font_size=base_font_size)

            # Якщо попередній текстовий пробіг закінчувався буквою/цифрою, додаємо пробіл перед формулою
            if paragraph.runs:
                last_run = paragraph.runs[-1]
                if last_run.text and WORD_CHAR_RE.match(last_run.text[-1]):
                    last_run.text += ' '
                    for t in last_run._r.xpath('./w:t'):
                        t.set(qn('xml:space'), 'preserve')

            if omml_elem is not None:
                paragraph._p.append(omml_elem)
            else:
                run = paragraph.add_run(clean_math_text(latex_code))
                run.font.name = 'Times New Roman'
                run.font.size = Pt(base_font_size)
                run.font.color.rgb = RGBColor(0, 0, 0)
                run.italic = True
            prev_was_math = True
            continue

        is_bold = bold_all
        is_italic = italic_all
        clean_text = token

        if token.startswith('**') and token.endswith('**') and len(token) > 4:
            is_bold = True
            clean_text = token[2:-2]
        elif token.startswith('*') and token.endswith('*') and len(token) > 2:
            is_italic = True
            clean_text = token[1:-1]

        clean_text = clean_text.replace('`', '')
        has_leading_space = bool(re.match(r'^\s', clean_text))
        has_trailing_space = bool(re.search(r'\s$', clean_text))
        clean_text = re.sub(r'\s+', ' ', clean_text)

        if not clean_text or clean_text == ' ':
            if has_leading_space or has_trailing_space:
                clean_text = ' '
            else:
                continue
        else:
            if has_leading_space and not clean_text.startswith(' '):
                clean_text = ' ' + clean_text
            if has_trailing_space and not clean_text.endswith(' '):
                clean_text = clean_text + ' '

        # Якщо перед цим була формула, а поточний текст починається з букви/цифри без пробілу, додаємо пробіл
        if prev_was_math and clean_text and WORD_CHAR_RE.match(clean_text[0]) and not clean_text.startswith(' '):
            clean_text = ' ' + clean_text

        # URL-адреси (у переліку джерел і додатку) стають клікабельними гіперпосиланнями.
        for piece in URL_RE.split(clean_text):
            if not piece:
                continue
            if re.fullmatch(r'https?://\S+|10\.\d{4,9}/\S+', piece):
                # DOI показується як є («10.1109/…»), а веде на https://doi.org/….
                target = piece if piece.startswith('http') else 'https://doi.org/' + piece
                add_hyperlink(paragraph, piece, base_font_size, is_bold, is_italic, target=target)
                continue
            # Номери джерел у [n], [n, m], [a–b] ведуть на закладки переліку, але виглядають як звичайний текст.
            for chunk in CITE_RE.split(piece) if CURRENT_PART != 'references' else [piece]:
                if not chunk:
                    continue
                if CURRENT_PART != 'references' and CITE_RE.fullmatch(chunk):
                    for part in re.split(r'(\d+)', chunk):
                        if part.isdigit():
                            add_internal_link(paragraph, part, f'_src{part}', base_font_size, is_bold, is_italic)
                        elif part:
                            add_plain_run(paragraph, part, base_font_size, is_bold, is_italic)
                    continue
                add_plain_run(paragraph, chunk, base_font_size, is_bold, is_italic)

        prev_was_math = False


def add_plain_run(paragraph, text, font_size, bold=False, italic=False):
    if CURRENT_PART == 'references':
        # «816 p.», «P. 12», «Vol. 5»: число не відривається від скорочення на інший рядок.
        text = REF_NBSP_BEFORE_RE.sub(' ', text)
        text = REF_NBSP_AFTER_RE.sub(' ', text)
    run = paragraph.add_run(text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(font_size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    run.bold = bold
    run.italic = italic
    # Обов'язкове збереження пробілів у Word OpenXML
    if text.startswith(' ') or text.endswith(' ') or text == ' ':
        for t in run._r.xpath('./w:t'):
            t.set(qn('xml:space'), 'preserve')
    # Назви наборів (M-prepared, Eng-auto) не розриваються між рядками: дефіс стає нерозривним.
    if DATASET_HYPHEN_RE.search(text):
        r = run._r
        for t in r.xpath('./w:t'):
            r.remove(t)
        for i, piece in enumerate(DATASET_HYPHEN_RE.split(text)):
            if i:
                r.append(OxmlElement('w:noBreakHyphen'))
            if piece:
                t = OxmlElement('w:t')
                t.text = piece
                t.set(qn('xml:space'), 'preserve')
                r.append(t)
    return run


REF_NBSP_BEFORE_RE = re.compile(r'(?<=\d) (?=(?:p|pp|с)\.)')
REF_NBSP_AFTER_RE = re.compile('(?:' + '|'.join(rf'(?<=\b{a}\.)' for a in ('P', 'С', 'Vol', 'No', 'Iss', 'Т', 'Вип', 'pp', 'Ч'))
                               + r'|(?<=№)) (?=\d)')
DATASET_HYPHEN_RE = re.compile(r'(?<=\b[SM])-(?=(?:prepared|auto)\b)|(?<=\bRent)-(?=(?:prepared|auto)\b)|(?<=\bEng)-(?=(?:prepared|auto)\b)')


# Частина, що синхронізується зараз: у переліку джерел ставляться закладки, в іншому тексті — посилання на них.
CURRENT_PART = None
# Посилання на джерела: [7], [5, 6], [6, 21, 22], [10–12]. Інтервали на кшталт [0; 1] сюди не потрапляють.
CITE_RE = re.compile(r'(\[\d+(?:\s*[,–]\s*\d+)*\])')


def add_internal_link(paragraph, text, anchor, font_size, bold=False, italic=False):
    """Внутрішнє гіперпосилання на закладку без зміни вигляду тексту (чорний, без підкреслення)."""
    link = OxmlElement('w:hyperlink')
    link.set(qn('w:anchor'), anchor)
    link.set(qn('w:history'), '1')
    run = add_plain_run(paragraph, text, font_size, bold, italic)
    run._r.addprevious(link)
    link.append(run._r)


def add_source_bookmark(paragraph, number):
    """Прихована закладка _srcN на весь пункт переліку джерел."""
    start = OxmlElement('w:bookmarkStart')
    start.set(qn('w:id'), str(70000 + number))
    start.set(qn('w:name'), f'_src{number}')
    end = OxmlElement('w:bookmarkEnd')
    end.set(qn('w:id'), str(70000 + number))
    ppr = paragraph._p.pPr
    if ppr is not None:
        ppr.addnext(start)
    else:
        paragraph._p.insert(0, start)
    paragraph._p.append(end)


# Адреса без завершального розділового знака: «…/reference/ (дата…» або «…-research.» дають чисту URL.
# Ідентифікатор після «DOI: » теж стає посиланням.
URL_RE = re.compile(r'(https?://[^\s]+?|(?<=DOI: )10\.\d{4,9}/[^\s]+?)(?=[.,;)]?(?:\s|$))')


def add_hyperlink(paragraph, url, font_size, bold=False, italic=False, target=None):
    """Додає зовнішнє гіперпосилання зі стилем Word за замовчуванням (синій, підкреслений)."""
    r_id = paragraph.part.relate_to(target or url, docx.opc.constants.RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    link = OxmlElement('w:hyperlink')
    link.set(qn('r:id'), r_id)
    run = OxmlElement('w:r')
    rpr = OxmlElement('w:rPr')
    fonts = OxmlElement('w:rFonts')
    for attr in ('w:ascii', 'w:hAnsi', 'w:cs'):
        fonts.set(qn(attr), 'Times New Roman')
    rpr.append(fonts)
    if bold:
        rpr.append(OxmlElement('w:b'))
    if italic:
        rpr.append(OxmlElement('w:i'))
    color = OxmlElement('w:color')
    color.set(qn('w:val'), '0563C1')
    rpr.append(color)
    size = OxmlElement('w:sz')
    size.set(qn('w:val'), str(int(font_size * 2)))
    rpr.append(size)
    underline = OxmlElement('w:u')
    underline.set(qn('w:val'), 'single')
    rpr.append(underline)
    run.append(rpr)
    text = OxmlElement('w:t')
    text.text = url
    text.set(qn('xml:space'), 'preserve')
    run.append(text)
    link.append(run)
    paragraph._p.append(link)


def format_paragraph_dstu(paragraph, alignment=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_indent_cm=INDENT_CM, line_spacing=1.5, space_before=0, space_after=0):
    """Налаштування відступів та вирівнювання за стандартом ДСТУ 3008:2015."""
    pf = paragraph.paragraph_format
    pf.alignment = alignment
    # Нульовий відступ задається явно: інакше абзац успадкує відступ 1,26 см стилю Normal, а
    # apply_base_style вже не обнуляє успадковані відступи після першого застосування стилю.
    pf.first_line_indent = Cm(first_line_indent_cm) if first_line_indent_cm > 0 else Cm(0)
    pf.line_spacing = line_spacing
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)


def is_numeric_or_center(cell_value):
    """Визначає, чи є вміст комірки числовим, вимірюванням з похибкою, кодом або коротким статусом для центрування."""
    val = cell_value.strip().replace('$', '').replace('*', '').strip()
    if not val:
        return False
    # Вимірювання з похибкою (наприклад, 0,326 ± 0,012)
    if '±' in val:
        return True
    # Короткі статуси та позначення
    if val.lower() in ('пройдено', 'відхилено', 'успішно', 'так', 'ні', 'tp', 'fp', 'fn', 'tn'):
        return True
    # Числа, відсотки, час, одиниці без пробілів усередині (1 770 -> 1770)
    v_nospace = re.sub(r'(\d)\s+(\d)', r'\1\2', val)
    if re.match(r'^[~><≥≤]?\s*\d+([.,]\d+)?\s*(%|с|s|мс|ms)?$', v_nospace):
        return True
    # Співвідношення (1:11, 1:11,1)
    if re.match(r'^\d+:\d+([.,]\d+)?$', v_nospace):
        return True
    # Діапазони (20-300, 0,10-0,90)
    if re.match(r'^\d+([.,]\d+)?\s*[-–—]\s*\d+([.,]\d+)?$', v_nospace):
        return True
    # Короткі ідентифікатори та коди без кириличних літер (REQ-01, SEC-03)
    if len(v_nospace) <= 12 and re.match(r'^[A-Za-z0-9\-_\.]+$', v_nospace):
        return True
    # Формули в таблиці (Формула (4.1))
    if re.match(r'^Формула\s*\(\d+\.\d+\)$', val):
        return True
    return False


CHAR_CM = 0.205      # average width of a Times New Roman 12 pt character
CELL_PAD_CM = 0.3    # left + right cell margins plus a small safety gap
LONG_TEXT_CHARS = 32 # columns with longer cell text are read as sentences and stay left-aligned


def visible_text(value):
    """Cell text as it is printed: inline math collapses to its symbols, markdown marks are dropped."""
    def math(m):
        s = re.sub(r'\\[a-zA-Z]+', 'x', m.group(1))
        return re.sub(r'[{}_^\\ ]', '', s)
    value = re.sub(r'\$([^$]*)\$', math, value)
    return re.sub(r'[*`]', '', value).strip()


def content_based_widths(rows_data, num_cols, available_cm, headers):
    """Column widths from content: every column gets room for its longest word (no broken words),
    the remaining width goes to columns in proportion to how much their text would still wrap.
    Short numeric columns therefore stay narrow and descriptive columns get wider, which keeps rows low."""
    if num_cols == 2 and headers[0] in ('скорочення', 'позначення', 'умовне позначення'):
        return [available_cm * 0.15, available_cm * 0.85]
    min_w, ideal_w = [], []
    for c in range(num_cols):
        texts = [visible_text(r[c]) for r in rows_data if c < len(r)]
        # Великі латинські літери (VARCHAR, TIMESTAMP) ширші за середній символ.
        longest_word = max((sum(1.45 if ch.isupper() and ch.isascii() else 1 for ch in w)
                            for t in texts for w in t.split()), default=1)
        # Headers may wrap onto two lines, so they pull for half their length; body cells for full length.
        header_line = (len(texts[0]) + 1) // 2 if texts else 1
        longest_line = max([len(t) for t in texts[1:]] + [header_line], default=1)
        min_w.append(max(longest_word * CHAR_CM + CELL_PAD_CM, 0.9))
        ideal_w.append(max(longest_line * CHAR_CM + CELL_PAD_CM, min_w[-1]))
    if headers and headers[0] in ('№', 'номер', '№ з/п'):
        min_w[0] = ideal_w[0] = 0.9
    if sum(ideal_w) <= available_cm:
        # Everything fits on one line: share the spare width evenly so no single column balloons.
        spare = available_cm - sum(ideal_w)
        return [ideal_w[c] + spare / num_cols for c in range(num_cols)]
    if sum(min_w) >= available_cm:
        scale = available_cm / sum(min_w)
        return [w * scale for w in min_w]
    spare = available_cm - sum(min_w)
    want = [ideal_w[c] - min_w[c] for c in range(num_cols)]
    return [min_w[c] + spare * want[c] / sum(want) for c in range(num_cols)]


# Ширини колонок (см), виставлені вручну у Word: scripts/table_widths.json.
_TABLE_WIDTHS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "table_widths.json")
TABLE_WIDTHS = json.load(open(_TABLE_WIDTHS_FILE, encoding="utf-8")) if os.path.exists(_TABLE_WIDTHS_FILE) else {}


def build_word_table(doc, rows_data, col_alignments=None, width_key=None):
    """Побудова таблиці з рамками за стандартом ДСТУ."""
    num_rows = len(rows_data)
    num_cols = max(len(r) for r in rows_data) if num_rows > 0 else 1

    table = doc.add_table(rows=num_rows, cols=num_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    section = doc.sections[-1]
    available_cm = (section.page_width - section.left_margin - section.right_margin) / 360000
    headers = [re.sub(r'[*`$]', '', value).strip().lower() for value in rows_data[0]]
    # Рядок-заголовок групи: заповнена лише перша клітинка, решта порожні; об'єднується на всю ширину.
    group_rows = {i for i, r in enumerate(rows_data) if i > 0 and num_cols > 2
                  and r and r[0].strip() and all(not v.strip() for v in r[1:])}
    regular = [r for i, r in enumerate(rows_data) if i not in group_rows]
    widths = TABLE_WIDTHS.get(width_key) if width_key else None
    if not widths or len(widths) != num_cols:
        widths = content_based_widths(regular, num_cols, available_cm, headers)
    for index, width in enumerate(widths):
        table.columns[index].width = Cm(width)

    # Додавання рамок до таблиці
    tblPr = table._tbl.tblPr
    borders_xml = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>\n'
        f'  <w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/>\n'
        f'  <w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/>\n'
        f'  <w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/>\n'
        f'  <w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/>\n'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="auto"/>\n'
        f'  <w:insideV w:val="single" w:sz="4" w:space="0" w:color="auto"/>\n'
        f'</w:tblBorders>'
    )
    tblPr.append(borders_xml)

    # Колонка центрується лише тоді, коли всі її непорожні значення числові або короткі коди;
    # інакше вся колонка вирівнюється ліворуч, щоб у ній не змішувалися два вирівнювання.
    # Short values (numbers, codes, labels, short phrases) are centred; only sentence columns stay left.
    center_cols = set()
    for c in range(num_cols):
        values = [r[c] for r in regular[1:] if c < len(r) and r[c].strip()]
        if values and (all(is_numeric_or_center(v) for v in values)
                       or max(len(visible_text(v)) for v in values) <= LONG_TEXT_CHARS):
            center_cols.add(c)

    is_abbr_table = (num_cols == 2 and ('скорочення' in headers[0] or headers[0] in ('позначення', 'умовне позначення')))
    v_pad = 25 if is_abbr_table else 80
    h_pad = 60 if is_abbr_table else 40
    cell_font_pt = 11 if is_abbr_table else 12

    for r_idx, row in enumerate(rows_data):
        is_header = (r_idx == 0)
        tr = table.rows[r_idx]._tr
        trPr = tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        if is_header:
            trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

        for c_idx, cell_value in enumerate(row):
            if c_idx < num_cols:
                cell = table.cell(r_idx, c_idx)
                cell.width = Cm(widths[c_idx])
                tcPr = cell._tc.get_or_add_tcPr()
                tcMar = parse_xml(
                    f'<w:tcMar {nsdecls("w")}>\n'
                    f'  <w:top w:w="{v_pad}" w:type="dxa"/>\n'
                    f'  <w:bottom w:w="{v_pad}" w:type="dxa"/>\n'
                    f'  <w:left w:w="{h_pad}" w:type="dxa"/>\n'
                    f'  <w:right w:w="{h_pad}" w:type="dxa"/>\n'
                    f'</w:tcMar>'
                )
                tcPr.append(tcMar)
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

                p = cell.paragraphs[0]
                p.text = ""

                # Вирівнювання: заголовки, числа, вимірювання з ±, коди, відсотки - по центру; текст - ліворуч
                if is_header:
                    align = WD_ALIGN_PARAGRAPH.CENTER
                elif col_alignments and c_idx < len(col_alignments) and col_alignments[c_idx] == 'center':
                    align = WD_ALIGN_PARAGRAPH.CENTER
                elif c_idx in center_cols:
                    align = WD_ALIGN_PARAGRAPH.CENTER
                else:
                    align = WD_ALIGN_PARAGRAPH.LEFT

                format_paragraph_dstu(p, alignment=align, first_line_indent_cm=0, line_spacing=1.0, space_before=0, space_after=0)
                # Заголовки таблиці НЕ жирні за вимогою користувача
                add_formatted_runs(p, cell_value, base_font_size=cell_font_pt, bold_all=False)

    for r_idx in group_rows:
        merged = table.cell(r_idx, 0).merge(table.cell(r_idx, num_cols - 1))
        for extra in merged.paragraphs[1:]:  # порожні абзаци об'єднаних клітинок
            extra._p.getparent().remove(extra._p)
        merged.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        # keep with next: заголовок групи не лишається внизу сторінки без рядків групи
        merged.paragraphs[0].paragraph_format.keep_with_next = True

    return table


def find_diagram_image(text, base_dir):
    """Шукає шлях до PNG-зображення для вказаного плейсхолдера рисунка або markdown-зображення."""
    md_img_match = re.search(r'!\[.*?\]\((.*?)\)', text)
    if md_img_match:
        rel_path = md_img_match.group(1).strip()
        candidates = [
            os.path.normpath(os.path.join(PARTS_DIR, rel_path)),
            os.path.join(base_dir, rel_path),
            os.path.join(base_dir, "diagrams", os.path.basename(rel_path)),
            os.path.join(base_dir, "figures", os.path.basename(rel_path)),
        ]
        for c in candidates:
            if os.path.exists(c):
                return c

    match = re.search(r'(?:diagrams|figures)[\\/]([^\s\],]+)', text)
    if not match:
        return None
    raw_name = match.group(1)
    base_name = os.path.splitext(raw_name)[0]
    png_name = base_name + ".png"
    for sub in ["diagrams", "figures"]:
        png_path = os.path.join(base_dir, sub, png_name)
        if os.path.exists(png_path):
            return png_path
    return None


# Розміри рисунків (ширина, висота в см), підібрані вручну в Word: scripts/figure_sizes.json.
_SIZES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figure_sizes.json")
FIGURE_SIZES = json.load(open(_SIZES_FILE, encoding="utf-8")) if os.path.exists(_SIZES_FILE) else {}


def get_image_dimensions(image_path, max_width_cm=17.0, max_height_cm=15.0):
    """Розрахунок розмірів зображення для сторінки А4.

    Поле тексту 17,0 x 25,7 см (поля 2,5 / 1,5 / 2 / 2 см): рисунок займає всю ширину тексту.
    Межа висоти 15 см не дає високим рисункам переноситися на нову сторінку й залишати
    під попереднім текстом напівпорожню сторінку."""
    try:
        from PIL import Image
        with Image.open(image_path) as img:
            w_px, h_px = img.size
        aspect = w_px / h_px
        target_w = max_width_cm
        target_h = target_w / aspect
        if target_h > max_height_cm:
            target_h = max_height_cm
            target_w = target_h * aspect
        return Cm(target_w), Cm(target_h)
    except Exception:
        return Cm(max_width_cm), None


def block_to_elements(doc, block, base_dir=THESIS_DIR):
    """Створює XML елементи для одного розібраного блоку."""
    b_type = block['type']

    if b_type == 'heading':
        level = block['level']
        p = doc.add_paragraph()
        if level == 1:
            p.style = doc.styles['Heading 1']
            p.paragraph_format.page_break_before = True
            format_paragraph_dstu(p, alignment=WD_ALIGN_PARAGRAPH.CENTER, first_line_indent_cm=0, line_spacing=1.5, space_before=14, space_after=14)
            # «ДОДАТОК А<br>Назва»: назва в тому самому абзаці заголовка після розриву рядка,
            # щоб зміст показував і позначення, і назву додатка.
            head, *subtitles = block['text'].split('<br>')
            add_formatted_runs(p, head.strip().upper(), base_font_size=14, bold_all=True)
            for sub in subtitles:
                p.add_run().add_break()
                add_formatted_runs(p, sub.strip(), base_font_size=14, bold_all=True)
        elif level == 2:
            p.style = doc.styles['Heading 2']
            p.paragraph_format.keep_with_next = True
            format_paragraph_dstu(p, alignment=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_indent_cm=INDENT_CM, line_spacing=1.5, space_before=12, space_after=6)
            add_formatted_runs(p, block['text'], base_font_size=14, bold_all=True)
        else: # level >= 3
            p.style = doc.styles['Heading 3']
            p.paragraph_format.keep_with_next = True
            format_paragraph_dstu(p, alignment=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_indent_cm=INDENT_CM, line_spacing=1.5, space_before=8, space_after=4)
            add_formatted_runs(p, block['text'], base_font_size=14, bold_all=True)
        return [p._p]

    elif b_type == 'appendix_continuation':
        p = doc.add_paragraph()
        p.paragraph_format.page_break_before = True
        p.paragraph_format.keep_with_next = True
        format_paragraph_dstu(p, alignment=WD_ALIGN_PARAGRAPH.RIGHT, first_line_indent_cm=0, line_spacing=1.5, space_before=0, space_after=0)
        add_formatted_runs(p, block['text'], base_font_size=14, bold_all=False)
        return [p._p]

    elif b_type == 'table_caption':
        p = doc.add_paragraph()
        p.paragraph_format.keep_with_next = True
        # Назва таблиці центрується без абзацного відступу.
        format_paragraph_dstu(p, alignment=WD_ALIGN_PARAGRAPH.CENTER, first_line_indent_cm=0, line_spacing=1.5, space_before=12, space_after=4)
        add_formatted_runs(p, block['text'], base_font_size=14, bold_all=False)
        return [p._p]

    elif b_type == 'figure_caption':
        p = doc.add_paragraph()
        format_paragraph_dstu(p, alignment=WD_ALIGN_PARAGRAPH.CENTER, first_line_indent_cm=0, line_spacing=1.5, space_before=4, space_after=12)
        # Підпис рисунка НЕ жирний за вимогою користувача
        add_formatted_runs(p, block['text'], base_font_size=14, bold_all=False)
        return [p._p]

    elif b_type == 'picture_placeholder':
        png_path = find_diagram_image(block['text'], base_dir)
        p = doc.add_paragraph()
        if png_path:
            format_paragraph_dstu(p, alignment=WD_ALIGN_PARAGRAPH.CENTER, first_line_indent_cm=0, line_spacing=1.0, space_before=12, space_after=4)
            p.paragraph_format.keep_with_next = True
            run = p.add_run()
            # Wireframes and the navigation scheme are read at a glance; smaller copies avoid half-empty pages.
            manual = FIGURE_SIZES.get(os.path.basename(png_path))
            compact = os.path.basename(png_path).startswith(("Макет-", "Схема-навігації"))
            # Діаграма послідовності вузька й висока: щоб підписи повідомлень читалися,
            # їй дозволено займати майже всю висоту сторінки.
            tall = os.path.basename(png_path).startswith("Діаграма-послідовності")
            if manual:
                # Ширина, виставлена вручну в Word; висота – за пропорціями поточного PNG.
                w, h = get_image_dimensions(png_path, max_width_cm=manual[0], max_height_cm=100.0)
            elif compact:
                w, h = get_image_dimensions(png_path, max_width_cm=11.5)
            elif tall:
                w, h = get_image_dimensions(png_path, max_height_cm=21.0)
            else:
                w, h = get_image_dimensions(png_path)
            if h is not None:
                run.add_picture(png_path, width=w, height=h)
            else:
                run.add_picture(png_path, width=w)
            return [p._p]
        else:
            format_paragraph_dstu(p, alignment=WD_ALIGN_PARAGRAPH.CENTER, first_line_indent_cm=0, line_spacing=1.5, space_before=6, space_after=6)
            add_formatted_runs(p, block['text'], base_font_size=12, italic_all=True)
            return [p._p]

    elif b_type == 'table':
        tbl = build_word_table(doc, block['rows'], block.get('alignments'), block.get('width_key'))
        # Відступ після таблиці задає add_space_after_tables() інтервалом перед наступним абзацом.
        return [tbl._tbl]

    elif b_type == 'equation':
        raw_latex = block.get('latex', block.get('text', ''))
        eq_num = block.get('eq_number', '')
        norm_latex = normalize_to_latex(raw_latex)
        omml_elem = math_converter.to_omml_element(norm_latex, display=True)

        if eq_num:
            # Стандарт ДСТУ 3008:2015: формула по центру, номер (X.Y) по правому краю на рівні формули
            # Використовуємо безрамкову таблицю шириною 17 см для гарантії того, що номер (X.Y)
            # залишається на одному рівні з формулою і не зсувається при довгих виразах
            tbl = doc.add_table(rows=1, cols=2)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl.autofit = False

            tbl_pr = tbl._tbl.tblPr
            borders = parse_xml(
                f'<w:tblBorders {nsdecls("w")}>\n'
                f'  <w:top w:val="none"/>\n'
                f'  <w:left w:val="none"/>\n'
                f'  <w:bottom w:val="none"/>\n'
                f'  <w:right w:val="none"/>\n'
                f'  <w:insideH w:val="none"/>\n'
                f'  <w:insideV w:val="none"/>\n'
                f'</w:tblBorders>'
            )
            tbl_pr.append(borders)

            cell_eq = tbl.cell(0, 0)
            cell_eq.width = Cm(15.0)
            cell_eq.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p_eq = cell_eq.paragraphs[0]
            # Відступи 6 пт відокремлюють формулу від тексту.
            format_paragraph_dstu(p_eq, alignment=WD_ALIGN_PARAGRAPH.CENTER, first_line_indent_cm=0, line_spacing=1.0, space_before=6, space_after=6)
            if omml_elem is not None:
                p_eq._p.append(omml_elem)
            else:
                add_formatted_runs(p_eq, clean_math_text(raw_latex), base_font_size=13, italic_all=True)

            cell_num = tbl.cell(0, 1)
            cell_num.width = Cm(2.0)
            cell_num.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p_num = cell_num.paragraphs[0]
            format_paragraph_dstu(p_num, alignment=WD_ALIGN_PARAGRAPH.RIGHT, first_line_indent_cm=0, line_spacing=1.0, space_before=4, space_after=4)
            r_num = p_num.add_run(eq_num)
            r_num.font.name = 'Times New Roman'
            r_num.font.size = Pt(14)
            r_num.bold = False
            r_num.italic = False
            return [tbl._tbl]
        else:
            p = doc.add_paragraph()
            format_paragraph_dstu(p, alignment=WD_ALIGN_PARAGRAPH.CENTER, first_line_indent_cm=0, line_spacing=1.5, space_before=6, space_after=6)
            if omml_elem is not None:
                p._p.append(omml_elem)
            else:
                add_formatted_runs(p, clean_math_text(raw_latex), base_font_size=13, italic_all=True)
            return [p._p]

    elif b_type == 'code':
        p = doc.add_paragraph()
        format_paragraph_dstu(p, alignment=WD_ALIGN_PARAGRAPH.LEFT, first_line_indent_cm=0, line_spacing=1.5, space_before=2, space_after=2)
        run = p.add_run(block['text'])
        run.font.name = 'Courier New'
        run.font.size = Pt(11)
        return [p._p]

    elif b_type == 'list_item':
        p = doc.add_paragraph(style='List Paragraph')
        format_paragraph_dstu(p, alignment=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_indent_cm=INDENT_CM, line_spacing=1.5, space_before=0, space_after=0)
        # Стиль List Paragraph має лівий відступ 1,27 см; пункт переліку за ДСТУ вирівнюється
        # як звичайний абзац (лише абзацний відступ), тому лівий відступ скасовуємо явно.
        p.paragraph_format.left_indent = Cm(0)
        marker = block['marker']
        text = block['text']
        full_text = f"{marker} {text}" if marker != '-' and marker != '*' else f"– {text}"
        add_formatted_runs(p, full_text, base_font_size=14)
        if CURRENT_PART == 'references' and re.fullmatch(r'\d+\.', marker):
            add_source_bookmark(p, int(marker[:-1]))
        return [p._p]

    else: # paragraph
        text = block['text'].strip()
        is_continuation = text.startswith('де ') or text.startswith('де,') or text.startswith('де\t') or (len(text) > 0 and text[0].islower())
        p = doc.add_paragraph(style='Normal')
        indent = 0 if is_continuation else INDENT_CM
        format_paragraph_dstu(p, alignment=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_indent_cm=indent, line_spacing=1.5, space_before=0, space_after=0)
        add_formatted_runs(p, block['text'], base_font_size=14)
        return [p._p]


# Після таблиці – відступ висотою в порожній рядок (Times New Roman 14, інтервал 1,5 ≈ 24 pt).
# Його задає «Інтервал перед» абзацу, що йде за таблицею, а не окремий порожній абзац.
TABLE_GAP_TWIPS = 480


def add_space_after_tables(elements):
    """Ставить «Інтервал перед» першому абзацу після кожної таблиці частини."""
    # У додатках таблиці йдуть одна за одною без відступу, щоб дві таблиці вміщувалися на сторінці.
    if CURRENT_PART == 'appendices':
        return
    for current, following in zip(elements, elements[1:]):
        if current.tag != qn('w:tbl') or following.tag != qn('w:p'):
            continue
        # Формули з номером розміщено в таблицях без рамок як окремі блоки m:oMathPara; після них
        # відступ не потрібен. Рядкові позначення (α, τ) у клітинках змістових таблиць – це m:oMath.
        if current.find('.//' + qn('m:oMathPara')) is not None:
            continue
        p_pr = following.get_or_add_pPr()
        if p_pr.find(qn('w:pageBreakBefore')) is not None:
            continue
        spacing = p_pr.find(qn('w:spacing'))
        if spacing is None:
            spacing = OxmlElement('w:spacing')
            p_pr.append(spacing)
        if int(spacing.get(qn('w:before')) or 0) < TABLE_GAP_TWIPS:
            spacing.set(qn('w:before'), str(TABLE_GAP_TWIPS))


def sync_single_part(doc, part_key, parts_dir):
    """Синхронізація однієї частини з точною заміною цільового діапазону в документі."""
    global CURRENT_PART
    CURRENT_PART = part_key
    config = PART_MAPPING[part_key]
    md_file_path = os.path.join(parts_dir, config['file'])

    if not os.path.exists(md_file_path):
        print(f"[Помилка] Файл {md_file_path} не знайдено.")
        return False

    with open(md_file_path, 'r', encoding='utf-8') as f:
        md_text = f.read()

    blocks = parse_markdown(md_text)
    print(f"[{config['file']}] Проаналізовано {len(blocks)} блоків.")

    start_pattern = re.compile(config['start_pattern'], re.IGNORECASE)
    end_pattern = re.compile(config['end_pattern'], re.IGNORECASE)

    start_p = None
    end_p = None

    # Пошук заголовків без захоплення змісту (TOC)
    for p in doc.paragraphs:
        if p.style.name.startswith('toc') or p.style.name.startswith('TOC'):
            continue
        txt = p.text.strip()
        is_target_heading = p.style.name.startswith('Heading') or (txt == txt.upper() and len(txt) <= 70)
        if start_p is None and start_pattern.match(txt) and is_target_heading:
            start_p = p
        elif start_p is not None and txt and end_pattern.match(txt) and is_target_heading:
            end_p = p
            break

    if start_p is None:
        if part_key == "abbreviations":
            for p in doc.paragraphs:
                if p.style.name.startswith('toc') or p.style.name.startswith('TOC'):
                    continue
                txt = p.text.strip()
                is_target_heading = p.style.name.startswith('Heading') or (txt == txt.upper() and len(txt) <= 70)
                if re.match(r"^ВСТУП", txt, re.IGNORECASE) and is_target_heading:
                    target_stop = p._p
                    break
            if target_stop is not None:
                print(f"[Синхронізація] Вставка розділу 'abbreviations' перед ВСТУП...")
                part_elms = []
                for b in blocks:
                    new_elms = block_to_elements(doc, b, base_dir=THESIS_DIR)
                    part_elms.extend(new_elms)
                    for elm in new_elms:
                        target_stop.addprevious(elm)
                add_space_after_tables(part_elms)
                print(f"[Успіх] Розділ '{part_key}' успішно додано перед ВСТУП.")
                return True

        print(f"[Попередження] Не знайдено заголовок початку розділу за шаблоном: {config['start_pattern']}.")
        print("Вставляємо текст у кінець документа.")
        for b in blocks:
            block_to_elements(doc, b, base_dir=THESIS_DIR)
        return True

    # Збираємо всі XML-елементи між початковим заголовком та кінцевим для видалення
    elements_to_delete = []
    curr = start_p._p
    target_stop = end_p._p if end_p is not None else None

    while curr is not None and curr != target_stop:
        # The body-level sectPr holds page size and margins of the last section; never delete it.
        if not curr.tag.endswith('}sectPr'):
            elements_to_delete.append(curr)
        curr = curr.getnext()

    print(f"[Синхронізація] Заміна {len(elements_to_delete)} елементів тіла документа...")

    insertion_anchor = target_stop

    # Генерація нових елементів та переміщення на місце заміни
    part_elms = []
    for b in blocks:
        new_elms = block_to_elements(doc, b, base_dir=THESIS_DIR)
        part_elms.extend(new_elms)
        for elm in new_elms:
            if insertion_anchor is not None:
                insertion_anchor.addprevious(elm)
    add_space_after_tables(part_elms)

    # Видалення застарілих елементів
    for elm in elements_to_delete:
        parent = elm.getparent()
        if parent is not None:
            parent.remove(elm)

    print(f"[Успіх] Розділ '{part_key}' успішно інтегровано.")
    return True


def main():
    parser = argparse.ArgumentParser(description="Синхронізація Markdown файлів дисертації у Word (Чорновик.docx)")
    parser.add_argument("--part", choices=["abbreviations", "intro", "1", "2", "3", "4", "summary", "references", "appendices"], help="Номер або назва частини для синхронізації")
    parser.add_argument("--all", action="store_true", help="Синхронізувати всі частини")
    parser.add_argument("--file", default=DOCX_TEMPLATE, help="Шлях до вхідного файлу docx (за замовчуванням Чорновик.docx)")
    parser.add_argument("--output", default=None, help="Шлях до вихідного файлу docx (за замовчуванням оновлює вхідний файл)")
    parser.add_argument("--no-backup", action="store_true", help="Вимкнути створення резервної копії (.backup.docx)")
    parser.add_argument("--no-continuations", action="store_true", help="Не розставляти написи «Продовження таблиці» через MS Word")

    args = parser.parse_args()

    if not args.part and not args.all:
        parser.print_help()
        print("\nПриклад запуску: python sync_to_docx.py --part 3")
        sys.exit(1)

    docx_path = os.path.abspath(args.file)
    if not os.path.exists(docx_path):
        print(f"[Помилка] Файл {docx_path} не знайдено!")
        sys.exit(1)

    output_path = os.path.abspath(args.output) if args.output else docx_path

    if not args.no_backup:
        backup_path = docx_path.replace(".docx", ".backup.docx")
        folder, name = os.path.split(backup_path)
        if os.path.exists(os.path.join(folder, "~$" + name[2:])):
            # Резервна копія відкрита у Word: не перезаписуємо її, щоб не втратити зміни в ній.
            print(f"[Резервна копія] Пропущено: {backup_path} відкритий у Word")
        else:
            shutil.copyfile(docx_path, backup_path)
            print(f"[Резервна копія] Збережено: {backup_path}")

    doc = docx.Document(docx_path)
    parts_to_sync = list(PART_MAPPING.keys()) if args.all else [args.part]

    for p_key in parts_to_sync:
        print(f"\n---> Обробка розділу: {p_key} <---")
        sync_single_part(doc, p_key, PARTS_DIR)
    apply_page_setup(doc)
    apply_ukrainian_language(doc)
    shrink_trailing_paragraph(doc)

    try:
        update_fields = doc.settings.element.find(qn('w:updateFields'))
        if update_fields is None:
            update_fields = OxmlElement('w:updateFields')
            doc.settings.element.append(update_fields)
        update_fields.set(qn('w:val'), 'true')
        doc.save(output_path)
        print(f"\n[Завершено] Результат збережено: {output_path}")
        saved_path = output_path
    except PermissionError:
        alt_path = output_path.replace(".docx", "_оновлений.docx")
        doc.save(alt_path)
        saved_path = alt_path
        print(f"\n[Увага] Файл '{os.path.basename(output_path)}' наразі відкритий у редакторі Word (файл заблоковано).")
        print(f"[Завершено] Результат збережено у файл-копію: {alt_path}")
        print("Будь ласка, закрийте файл у Word для прямого збереження в основний 'Чорновик.docx'.")

    if not args.no_continuations:
        # Розрив таблиці між сторінками відомий лише після верстки, тому написи
        # «Продовження таблиці X.Y» розставляє MS Word після кожної синхронізації.
        # Окремий процес: COM-автоматизація Word у процесі синхронізації зависає.
        import subprocess
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "add_table_continuations.py")
        try:
            interpreter = sys.executable
            try:
                import pythoncom  # noqa: F401  (pywin32 is needed for Word automation)
            except ImportError:
                # The project venv usually lacks pywin32; fall back to the system interpreter that has it.
                for candidate in [shutil.which("python"), shutil.which("py")]:
                    if candidate and subprocess.run([candidate, "-c", "import pythoncom"], capture_output=True).returncode == 0:
                        interpreter = candidate
                        break
            res = subprocess.run([interpreter, "-X", "utf8", script, "--file", saved_path],
                                 capture_output=True, text=True, encoding="utf-8", timeout=600)
            out = (res.stdout or "").strip() or (res.stderr or "").strip().splitlines()[-1:]
            if res.returncode == 0:
                print(out)
            else:
                print(f"[Попередження] Написи «Продовження таблиці» не оновлено (потрібні MS Word і pywin32): {out}")
        except Exception as exc:
            print(f"[Попередження] Написи «Продовження таблиці» не оновлено: {exc}")


if __name__ == "__main__":
    main()
