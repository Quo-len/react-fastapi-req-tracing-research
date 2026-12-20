"""
Скрипт генерації наукової статті у форматі Microsoft Word (.docx)
відповідно до вимог міжнародного наукового журналу «Grail of Science» (ДСТУ / APA 7th).

Автор: Імя Фамілія По батькові
Тема: Комбінований метод та інструментальне середовище автоматизованого трасування вимог
на основі псевдодинамічного структурування та семантичного аналізу.
"""

import os
import re
import sys
import docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls
from lxml import etree
import latex2mathml.converter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ARTICLE_DIR = os.path.dirname(SCRIPT_DIR)
PROJECT_ROOT = os.path.abspath(os.path.join(ARTICLE_DIR, "..", "..", ".."))
XSL_PATH = os.path.join(PROJECT_ROOT, "docs", "scripts", "MML2OMML.XSL")
OUTPUT_DOCX = os.path.join(ARTICLE_DIR, "output", "Стаття-ТрасуванняВимог.docx")

FIG1_PATH = os.path.join(ARTICLE_DIR, "figures", "fig1_f1_comparison.png")
FIG2_PATH = os.path.join(ARTICLE_DIR, "figures", "fig2_runtime.png")


class MathConverter:
    """Конвертер математичних формул LaTeX у нативний формат Office Math (OMML)."""
    def __init__(self, xsl_path):
        if not os.path.exists(xsl_path):
            raise FileNotFoundError(f"Файл MML2OMML.XSL не знайдено за шляхом: {xsl_path}")
        xslt_doc = etree.parse(xsl_path)
        self.transform = etree.XSLT(xslt_doc)

    def to_omml_element(self, latex_str, font_size=14):
        clean_latex = latex_str.strip()
        if clean_latex.startswith("$$") and clean_latex.endswith("$$"):
            clean_latex = clean_latex[2:-2].strip()
        elif clean_latex.startswith("$") and clean_latex.endswith("$"):
            clean_latex = clean_latex[1:-1].strip()

        mml = latex2mathml.converter.convert(clean_latex)
        mml_doc = etree.fromstring(mml)
        omml = self.transform(mml_doc)
        omml_str = etree.tostring(omml, encoding="unicode")
        element = parse_xml(omml_str)

        # Фіксуємо круглі дужки для розділювачів m:d у формулах
        for d in element.iter(qn("m:d")):
            dPr = d.find(qn("m:dPr"))
            if dPr is not None:
                begChr = dPr.find(qn("m:begChr"))
                if begChr is None:
                    beg = OxmlElement("m:begChr")
                    beg.set(qn("m:val"), "(")
                    dPr.insert(0, beg)
                endChr = dPr.find(qn("m:endChr"))
                if endChr is None:
                    end = OxmlElement("m:endChr")
                    end.set(qn("m:val"), ")")
                    dPr.append(end)

        for r in element.iter(qn("m:r")):
            rPr = r.find(qn("m:rPr"))
            if rPr is None:
                rPr = OxmlElement("m:rPr")
                r.insert(0, rPr)
            sz = OxmlElement("w:sz")
            sz.set(qn("w:val"), str(font_size * 2))
            rPr.append(sz)
            szCs = OxmlElement("w:szCs")
            szCs.set(qn("w:val"), str(font_size * 2))
            rPr.append(szCs)
        return element


def set_cell_margins(cell, top=35, bottom=35, left=55, right=55):
    """Встановлення компактних полів клітинки таблиці."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_table_borders(table):
    """Додавання суцільної тонкої чорної сітки до таблиці."""
    tblPr = table._tbl.tblPr
    borders = parse_xml(f"""
        <w:tblBorders {nsdecls('w')}>
            <w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>
        </w:tblBorders>
    """)
    tblPr.append(borders)


def add_formatted_runs(p, text, base_font_size=14, default_bold=False, default_italic=False, math_conv=None):
    """Розбір тексту з розміткою (**жирний**, *курсив*) та інлайн-формулами ($...$)."""
    text = text.replace("—", "–")
    text = text.replace(r"\u00a0", "\u00a0")

    tokens = re.split(r"(\$[^$]+\$|\*\*[^*]+\*\*|\*[^*]+\*)", text)

    for token in tokens:
        if not token:
            continue

        if token.startswith("$") and token.endswith("$") and len(token) > 2 and math_conv is not None:
            formula_latex = token[1:-1].strip()
            try:
                omml_elem = math_conv.to_omml_element(formula_latex, font_size=base_font_size)
                p._p.append(omml_elem)
                continue
            except Exception:
                token = formula_latex

        bold = default_bold
        italic = default_italic
        clean = token

        if token.startswith("**") and token.endswith("**") and len(token) > 4:
            bold = True
            clean = token[2:-2]
        elif token.startswith("*") and token.endswith("*") and len(token) > 2:
            italic = True
            clean = token[1:-1]

        run = p.add_run(clean)
        run.font.name = "Times New Roman"
        run.font.size = Pt(base_font_size)
        run.bold = bold
        run.italic = italic
        run.font.color.rgb = RGBColor(0, 0, 0)


def create_article_document():
    doc = docx.Document()
    math_conv = MathConverter(XSL_PATH)

    # 1. Параметри сторінки А4, поля по 2,0 см
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)

    # 2. Назва статті українською мовою
    p_title_ua = doc.add_paragraph()
    p_title_ua.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title_ua.paragraph_format.line_spacing = 1.5
    p_title_ua.paragraph_format.space_before = Pt(0)
    p_title_ua.paragraph_format.space_after = Pt(3)
    p_title_ua.paragraph_format.first_line_indent = Cm(0)
    r = p_title_ua.add_run("КОМБІНОВАНИЙ МЕТОД ТА ІНСТРУМЕНТАЛЬНЕ СЕРЕДОВИЩЕ АВТОМАТИЗОВАНОГО ТРАСУВАННЯ ВИМОГ НА ОСНОВІ ПСЕВДОДИНАМІЧНОГО СТРУКТУРУВАННЯ ТА СЕМАНТИЧНОГО АНАЛІЗУ")
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)
    r.bold = True

    # 3. Авторські дані українською мовою (12 pt, 1.0 інтервал)
    authors_ua = [
        ("Імя Фамілія По батькові", True),
        ("здобувач ступеня магістра кафедри програмного забезпечення автоматизованих систем", False),
        ("Черкаський національний університет імені Богдана Хмельницького, Україна", False),
        ("ORCID ID: [ORCID]", False),
        ("Імя Фамілія По батькові", True),
        ("канд. тех. наук, доцент кафедри програмного забезпечення автоматизованих систем", False),
        ("Черкаський національний університет імені Богдана Хмельницького, Україна", False),
        ("ORCID ID: [ORCID]", False),
    ]
    for line, is_bold in authors_ua:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.first_line_indent = Cm(0)
        r = p.add_run(line)
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)
        r.bold = is_bold

    # 4. Анотація українською мовою (12 pt, 1.5 інтервал)
    p_abs_ua = doc.add_paragraph()
    p_abs_ua.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs_ua.paragraph_format.line_spacing = 1.5
    p_abs_ua.paragraph_format.space_before = Pt(2)
    p_abs_ua.paragraph_format.space_after = Pt(1)
    p_abs_ua.paragraph_format.first_line_indent = Cm(1.0)
    r_abs = p_abs_ua.add_run("Анотація. ")
    r_abs.font.name = "Times New Roman"
    r_abs.font.size = Pt(12)
    r_abs.bold = True
    add_formatted_runs(p_abs_ua, 
        "Досліджено проблему автоматизованого виявлення взаємозв'язків між функціональними вимогами та локалізації "
        "хвильового ефекту змін у програмному забезпеченні. Запропоновано комбінований метод трасування вимог, що поєднує "
        "семантичне кодування Sentence-BERT із легким псевдодинамічним структуруванням «дія–предметний об'єкт–умова» (AOC) "
        "та міжкомпонентним шлюзом. Створено клієнт-серверне інструментальне середовище (FastAPI, React) з кешуванням матриць спорідненості. "
        "На каліброваному бенчмарку підготовлених специфікацій гібридна модель забезпечує F1-міру 0,471, знижуючи частку шуму FDR до 60,9\u00a0%. "
        "Скорочення простору перегляду при аналізі змін становить 48,3–94,0\u00a0%.",
        base_font_size=12,
        math_conv=math_conv
    )

    # 5. Ключові слова українською (12 pt, 1.5 інтервал)
    p_kw_ua = doc.add_paragraph()
    p_kw_ua.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw_ua.paragraph_format.line_spacing = 1.5
    p_kw_ua.paragraph_format.space_before = Pt(1)
    p_kw_ua.paragraph_format.space_after = Pt(3)
    p_kw_ua.paragraph_format.first_line_indent = Cm(1.0)
    r_kw = p_kw_ua.add_run("Ключові слова: ")
    r_kw.font.name = "Times New Roman"
    r_kw.font.size = Pt(12)
    r_kw.bold = True
    r_kw.italic = True
    r_kwt = p_kw_ua.add_run("трасування вимог; зміни вимог у програмному проєкті; псевдодинамічне структурування; інформаційний пошук; Sentence-BERT; інструментальне середовище.")
    r_kwt.font.name = "Times New Roman"
    r_kwt.font.size = Pt(12)
    r_kwt.italic = True

    # 6. Назва статті англійською мовою
    p_title_en = doc.add_paragraph()
    p_title_en.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title_en.paragraph_format.line_spacing = 1.5
    p_title_en.paragraph_format.space_before = Pt(2)
    p_title_en.paragraph_format.space_after = Pt(2)
    p_title_en.paragraph_format.first_line_indent = Cm(0)
    r_en = p_title_en.add_run("COMBINED METHOD AND TOOL ENVIRONMENT FOR AUTOMATED REQUIREMENTS TRACEABILITY BASED ON PSEUDO-DYNAMIC STRUCTURING AND SEMANTIC ANALYSIS")
    r_en.font.name = "Times New Roman"
    r_en.font.size = Pt(14)
    r_en.bold = True

    # 7. Авторські дані англійською мовою (12 pt, 1.0 інтервал)
    authors_en = [
        ("Імя Фамілія По батькові", True),
        ("Master's Degree Student of the Department of Software for Automated Systems", False),
        ("Bohdan Khmelnytsky National University of Cherkasy, Ukraine", False),
        ("ORCID ID: [ORCID]", False),
        ("Імя Фамілія По батькові", True),
        ("PhD in Tech. Sci., Associate Prof. of the Department of Software for Automated Systems", False),
        ("Bohdan Khmelnytsky National University of Cherkasy, Ukraine", False),
        ("ORCID ID: [ORCID]", False),
    ]
    for line, is_bold in authors_en:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.first_line_indent = Cm(0)
        r = p.add_run(line)
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)
        r.bold = is_bold

    # 8. Summary англійською мовою (12 pt, 1.5 інтервал)
    p_abs_en = doc.add_paragraph()
    p_abs_en.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs_en.paragraph_format.line_spacing = 1.5
    p_abs_en.paragraph_format.space_before = Pt(2)
    p_abs_en.paragraph_format.space_after = Pt(1)
    p_abs_en.paragraph_format.first_line_indent = Cm(1.0)
    r_sum = p_abs_en.add_run("Summary. ")
    r_sum.font.name = "Times New Roman"
    r_sum.font.size = Pt(12)
    r_sum.bold = True
    add_formatted_runs(p_abs_en,
        "The paper addresses automated requirement dependency discovery and ripple effect localization during software evolution. "
        "A combined requirements tracing method is proposed, integrating Sentence-BERT semantic representations with lightweight "
        "Action-Object-Condition (AOC) pseudo-dynamic structuring and an inter-component gateway. A client-server tool environment "
        "(FastAPI, React) was implemented with similarity matrix caching. Benchmarking on calibrated specifications demonstrates "
        "that the hybrid model achieves an F1-score of 0.471, reducing False Discovery Rate (FDR) to 60.9\u00a0%. In change impact scenarios, "
        "manual review space is reduced by 48.3–94.0\u00a0%.",
        base_font_size=12,
        math_conv=math_conv
    )

    # 9. Ключові слова англійською (12 pt, 1.5 інтервал)
    p_kw_en = doc.add_paragraph()
    p_kw_en.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw_en.paragraph_format.line_spacing = 1.5
    p_kw_en.paragraph_format.space_before = Pt(1)
    p_kw_en.paragraph_format.space_after = Pt(3)
    p_kw_en.paragraph_format.first_line_indent = Cm(1.0)
    r_kwe = p_kw_en.add_run("Keywords: ")
    r_kwe.font.name = "Times New Roman"
    r_kwe.font.size = Pt(12)
    r_kwe.bold = True
    r_kwe.italic = True
    r_kwet = p_kw_en.add_run("requirements traceability; requirement changes in software project; pseudo-dynamic structuring; information retrieval; Sentence-BERT; tool environment.")
    r_kwet.font.name = "Times New Roman"
    r_kwet.font.size = Pt(12)
    r_kwet.italic = True

    # Допоміжна функція для абзаців основного тексту (14 pt, 1.5 інтервал)
    def add_body_p(text, heading_prefix=None, space_after=0.0):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.first_line_indent = Cm(1.0)
        if heading_prefix:
            r_hp = p.add_run(heading_prefix + " ")
            r_hp.font.name = "Times New Roman"
            r_hp.font.size = Pt(14)
            r_hp.bold = True
        add_formatted_runs(p, text, base_font_size=14, math_conv=math_conv)
        return p

    # Допоміжна функція для виводу формули в один рядок із номером справа
    def add_formula_block(latex_formula, formula_num):
        tbl = doc.add_table(rows=1, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        tbl.columns[0].width = Cm(15.2)
        tbl.columns[1].width = Cm(1.8)

        tblPr = tbl._tbl.tblPr
        tblPr.append(parse_xml(f"""
            <w:tblBorders {nsdecls('w')}>
                <w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/>
                <w:insideH w:val="none"/><w:insideV w:val="none"/>
            </w:tblBorders>
        """))

        cell_eq = tbl.cell(0, 0)
        cell_eq.width = Cm(15.2)
        cell_eq.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell_eq, top=10, bottom=10, left=0, right=0)
        p_eq = cell_eq.paragraphs[0]
        p_eq.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_eq.paragraph_format.line_spacing = 1.0
        p_eq.paragraph_format.space_before = Pt(1)
        p_eq.paragraph_format.space_after = Pt(1)
        p_eq.paragraph_format.first_line_indent = Cm(0)

        omml_elem = math_conv.to_omml_element(latex_formula, font_size=14)
        p_eq._p.append(omml_elem)

        cell_num = tbl.cell(0, 1)
        cell_num.width = Cm(1.8)
        cell_num.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell_num, top=10, bottom=10, left=0, right=0)
        p_num = cell_num.paragraphs[0]
        p_num.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p_num.paragraph_format.line_spacing = 1.0
        p_num.paragraph_format.space_before = Pt(1)
        p_num.paragraph_format.space_after = Pt(1)
        p_num.paragraph_format.first_line_indent = Cm(0)
        r_num = p_num.add_run(f"({formula_num})")
        r_num.font.name = "Times New Roman"
        r_num.font.size = Pt(14)
        r_num.italic = True

    # Допоміжна функція для додавання рисунка
    def add_figure_block(img_path, fig_num, fig_title, width_cm=8.5):
        if not os.path.exists(img_path):
            print(f"[УВАГА] Рисунок не знайдено: {img_path}")
            return
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(1)
        p_img.paragraph_format.space_after = Pt(1)
        p_img.paragraph_format.first_line_indent = Cm(0)
        p_img.paragraph_format.line_spacing = 1.0
        r_img = p_img.add_run()
        r_img.add_picture(img_path, width=Cm(width_cm))

        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_before = Pt(1)
        p_cap.paragraph_format.space_after = Pt(2)
        p_cap.paragraph_format.first_line_indent = Cm(0)
        p_cap.paragraph_format.line_spacing = 1.5
        
        r_prefix = p_cap.add_run(f"Рис {fig_num}. ")
        r_prefix.font.name = "Times New Roman"
        r_prefix.font.size = Pt(12)

        r_title = p_cap.add_run(fig_title)
        r_title.font.name = "Times New Roman"
        r_title.font.size = Pt(12)
        r_title.bold = True

    # 10. Постановка проблеми
    add_body_p(
        "Сучасні програмні системи функціонують в умовах безперервної еволюції специфікацій. Модифікація окремих модулів або "
        "додавання нових функцій породжує хвильовий ефект каскадних змін у пов'язаних компонентах. Автоматизоване трасування вимог є "
        "критично важливим для управління ризиками регресії та аналізу впливу змін. Проте специфікації традиційно фіксуються природною "
        "мовою у слабко структурованому вигляді. Традиційні підходи інформаційного пошуку (TF-IDF, BM25) генерують надмірний шум: "
        "частка помилкових зв'язків (False Discovery Rate, FDR) сягає понад 80\u00a0% [8], що змушує інженерів витрачати значний час на ручне "
        "відсіювання нерелевантних кандидатів. Застосування трансформерних моделей суттєво покращує семантичне порівняння, проте без врахування "
        "внутрішньої структури вимог та архітектурних меж також веде до хибних міжмодульних асоціацій. Актуальним є створення методу "
        "та інструментарію, що поєднують семантичний аналіз із структуруванням для надійної локалізації впливу змін.",
        heading_prefix="Постановка проблеми."
    )

    # 11. Аналіз досліджень та публікацій
    add_body_p(
        "Питанням автоматизованого трасування вимог присвячено значну кількість робіт. Вплив повноти та якості зв'язків трасування "
        "на зниження дефектності програмного продукту обґрунтовано Rempel та Mäder [8]. У дослідженні Guo, Cheng та Cleland-Huang [4] "
        "розглянуто семантичне розширення трасування за допомогою методів глибокого навчання, де відзначено переваги виявлення непрямих "
        "смислових зв'язків, але констатовано вразливість до термінологічного дрейфу без додаткових контекстних обмежень. Lin та ін. [6] "
        "розробили архітектуру T-BERT на основі попередньо навчених трансформерів, підтвердивши їхню високу вибірковість порівняно з "
        "класичними методами IR. Разом з тим, повнотекстові векторні подання без диференціації функціональних ролей слів (дій, об'єктів та умов) "
        "залишають суттєвий ризик формування хибних міжкомпонентних асоціацій через спільну лексику.",
        heading_prefix="Аналіз досліджень та публікацій."
    )
    add_body_p(
        "Сучасний стан досліджень (2024–2026 рр.) характеризується активним залученням великих мовних моделей (LLM) до задач відновлення "
        "простежуваності (Traceability Link Recovery) вимог у програмних проєктах. Зокрема, Alturayeif, Ahmad та Hassine [1] у фреймворку TraceLLM продемонстрували "
        "перспективність оптимізації інженерії промптів та контекстного навчання для зв'язування вимог. Ge та ін. [2] дослідили "
        "крос-рівневе трасування на базі LLM із аугментацією даних, показавши перевагу генеративних архітектур у смисловому зіставленні описів. "
        "Водночас Hey, Keim та Corallo [5] показали, що наявність нерелевантних фрагментів у специфікаціях ускладнює відновлення залежностей. "
        "Автори [5] запропонували попередньо фільтрувати неінформативні частини вимог класифікатором NoRBERT перед відновленням зв'язків "
        "вимоги–код підходом FTLR на базі векторних подань слів. Попри успіхи LLM, їхнє промислове застосування для рутинного регресійного "
        "аналізу стримується високою вартістю та затримками API. Тому сіамські трансформери Sentence-BERT (SBERT), запропоновані Reimers та "
        "Gurevych [7], зберігають ключове значення для локальних інструментів, хоча чистий SBERT залишається чутливим до міжкомпонентного шуму. "
        "Синтаксичні шаблони (зокрема EARS), порівняльний аналіз "
        "яких виконали Großer, Rukavitsyna та Jürjens [3], суттєво підвищують однозначність формулювань, проте самі по собі не містять "
        "алгоритмічного апарату кількісної оцінки сили зв'язку. Отже, доцільним є комбінування методу "
        "SBERT із легким структуруванням за діями, об'єктами й guard-умовами."
    )

    # 12. Мета роботи
    add_body_p(
        "Метою дослідження є підвищення точності автоматизованого трасування вимог та ефективності локалізації впливу змін шляхом "
        "розроблення й експериментального дослідження комбінованого методу на основі моделі Sentence-BERT, псевдодинамічного структурування "
        "«дія–предметний об'єкт–умова» (AOC) і міжкомпонентного шлюзу, а також створення клієнт-серверного інструментального середовища "
        "для трасування вимог у програмних проєктах.",
        heading_prefix="Мета роботи."
    )

    # 13. Опис алгоритму береться з Markdown, щоб формули не розходилися з Word.
    with open(os.path.join(ARTICLE_DIR, "article.md"), encoding="utf-8") as source:
        article_text = source.read()
    algorithm_heading = "Ідея комбінування методів для трасування вимог."
    algorithm_section = article_text.split(f"**{algorithm_heading}**", 1)[1].split(
        "**Інструментальні засоби та початкові дані для проведення експериментів.**", 1
    )[0].strip()
    first_paragraph = True
    for fragment in re.split(r"(\$\$.*?\$\$)", algorithm_section, flags=re.DOTALL):
        fragment = fragment.strip()
        if not fragment:
            continue
        if fragment.startswith("$$"):
            formula = fragment[2:-2].strip()
            numbered = re.fullmatch(r"(.*?)\s*\\qquad\s*\((\d+)\)", formula, flags=re.DOTALL)
            if numbered:
                add_formula_block(numbered[1].strip(), int(numbered[2]))
            else:
                add_body_p(f"${formula}$")
        else:
            for paragraph in re.split(r"\n\s*\n", fragment):
                paragraph = paragraph.strip().replace("\n", " ")
                paragraph = paragraph.replace("_Наукова гіпотеза:_", "*Наукова гіпотеза:*")
                add_body_p(paragraph, heading_prefix=algorithm_heading if first_paragraph else None)
                first_paragraph = False

    # 14. Інструментальні засоби та початкові дані для проведення експериментів
    add_body_p(
        r"Інструментальне середовище побудовано за клієнт-серверною архітектурою (FastAPI, React) як лабораторний стенд дослідника "
        r"з кешуванням матриць спорідненості. У режимі auto поля вилучаються правиловим екстрактором на основі регулярних виразів і словників: "
        r"маркер умови визначає cond, дія після модальної конструкції або зі словника визначає act, а фрагмент після дії до умови визначає obj. "
        r"Повний синтаксичний розбір речення не виконується; невизначені поля залишаються порожніми. "
        r"Дослідження охоплювало серію масивів: пілотний Dataset-S (20 вимог одного компонента, 19 зв'язків); "
        r"основний калібрований бенчмарк Dataset-M (60 вимог, 4 компоненти, 103 еталонні зв'язки) у режимах M-prepared (поля підготовлено автором) "
        r"та M-auto (автоматичний парсинг); Dataset-Eng (50 англомовних вимог банківської системи, 18 зв'язків); Dataset-Rent (20 вимог, "
        r"10 зв'язків, режими prepared та auto); Dataset-L (до 300 вимог для тестів навантаження). Розрахунки виконано на CPU AMD64 (12 логічних ядер, "
        r"Windows 11) із моделлю sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 (384 виміри, ревізія main). "
        r"*Методичні обмеження:* пороги $\tau^*$ підібрано за максимумом $F_1$ на Dataset-M "
        r"без розділення на train/test на авторській розмітці (калібрований потенціал підходу); стійкість перевірялася перенесенням порогу 0,40 "
        r"з M-auto на Eng-auto та Rent-auto без повторного налаштування.",
        heading_prefix="Інструментальні засоби та початкові дані для проведення експериментів."
    )

    # 15. Результати експериментів
    add_body_p(
        r"*Експеримент 1. Порівняльний аналіз методів трасування вимог.* На бенчмарку Dataset-M у режимі підготовлених полів (M-prepared) "
        r"порівняно п'ять конфігурацій за їхніми оптимальними порогами $\tau^*$ (табл.\u00a01).",
        heading_prefix="Результати експериментів."
    )

    # Таблиця 1
    p_t1_num = doc.add_paragraph()
    p_t1_num.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_t1_num.paragraph_format.line_spacing = 1.05
    p_t1_num.paragraph_format.space_before = Pt(2)
    p_t1_num.paragraph_format.space_after = Pt(1)
    p_t1_num.paragraph_format.first_line_indent = Cm(0)
    r_t1n = p_t1_num.add_run("Таблиця 1")
    r_t1n.font.name = "Times New Roman"
    r_t1n.font.size = Pt(12)
    r_t1n.italic = True

    p_t1_title = doc.add_paragraph()
    p_t1_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t1_title.paragraph_format.line_spacing = 1.05
    p_t1_title.paragraph_format.space_before = Pt(0)
    p_t1_title.paragraph_format.space_after = Pt(2)
    p_t1_title.paragraph_format.first_line_indent = Cm(0)
    r_t1t = p_t1_title.add_run("Порівняння ефективності методів трасування на наборі Dataset-M (режим M-prepared)")
    r_t1t.font.name = "Times New Roman"
    r_t1t.font.size = Pt(12)
    r_t1t.bold = True

    table1_data = [
        ["Метод трасування", "Поріг τ*", "Точність P", "Повнота R", "F1-міра", "Шум FDR, %", "Приріст F1, %"],
        ["TF-IDF (лексичний)", "0,10", "0,183", "0,534", "0,272", "81,7", "базовий"],
        ["RAE (рольовий)", "0,55", "0,191", "0,544", "0,283", "80,9", "+4,0"],
        ["AOC (псевдодинамічний)", "0,60", "0,452", "0,272", "0,339", "54,8", "+24,6"],
        ["SBERT MiniLM (семантичний)", "0,50", "0,318", "0,398", "0,353", "68,2", "+29,8"],
        ["Гібрид (SBERT + AOC)", "0,45", "0,391", "0,592", "0,471", "60,9", "+73,0"]
    ]

    t1 = doc.add_table(rows=len(table1_data), cols=len(table1_data[0]))
    t1.alignment = WD_TABLE_ALIGNMENT.CENTER
    t1.autofit = False
    col_widths1 = [Cm(4.6), Cm(1.9), Cm(2.1), Cm(2.1), Cm(1.9), Cm(2.2), Cm(2.2)]
    for i, w in enumerate(col_widths1):
        t1.columns[i].width = w

    for r_idx, row in enumerate(table1_data):
        tr = t1.rows[r_idx]._tr
        trPr = tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        if r_idx == 0:
            trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

        for c_idx, val in enumerate(row):
            cell = t1.cell(r_idx, c_idx)
            cell.width = col_widths1[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=35, bottom=35, left=50, right=50)
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.first_line_indent = Cm(0)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (c_idx == 0 and r_idx > 0) else WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(10.5)
            if r_idx == 0 or r_idx == len(table1_data) - 1:
                r.bold = True
    add_table_borders(t1)

    p_t1_src = doc.add_paragraph()
    p_t1_src.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_t1_src.paragraph_format.line_spacing = 1.05
    p_t1_src.paragraph_format.space_before = Pt(1)
    p_t1_src.paragraph_format.space_after = Pt(2)
    p_t1_src.paragraph_format.first_line_indent = Cm(0)
    r_t1s = p_t1_src.add_run("[авторська розробка]")
    r_t1s.font.name = "Times New Roman"
    r_t1s.font.size = Pt(11)
    r_t1s.italic = True

    add_body_p(
        r"Як видно з табл.\u00a01, комбінований метод (SBERT + AOC) досягає $F_1 = 0{,}471$, що на +73,0\u00a0% перевищує базовий лексичний "
        r"метод TF-IDF (розрахунок за точними первинними даними вимірювань дає $(0{,}47104 - 0{,}27228)/0{,}27228 = 73{,}00\u00a0\%$, тоді як за "
        r"тризначними округленими даними таблиці виходить $+73{,}2\u00a0\%$) та на +33,4\u00a0% випереджає повнотекстову модель SBERT ($F_1 = 0{,}353$). "
        r"Частка помилкових зв'язків FDR знижується до 60,9\u00a0% (рис.\u00a01). Водночас FDR = 60,9\u00a0% означає, що 6 із 10 запропонованих "
        r"системою пар є надлишковими, що підтверджує призначення інструменту як людино-машинного асистента для попереднього звуження простору пошуку, "
        r"а не для повністю автономного затвердження матриці. "
        r"У режимі повністю автоматичного парсингу M-auto гібридна модель при $\tau^* = 0{,}40$ забезпечує $F_1 = 0{,}415$ ($P = 0{,}357$, $R = 0{,}495$, "
        r"$\text{FDR} = 64{,}3\u00a0\%$), що також зберігає суттєву перевагу над чистим SBERT ($F_1 = 0{,}353$)."
    )

    # Вставка Рис. 1 (графік F1)
    add_figure_block(FIG1_PATH, 1, "Порівняння значень F1-міри методів трасування", width_cm=7.5)

    add_body_p(
        r"*Експеримент 2. Параметрична оптимізація балансу α.* Досліджено чутливість гібридної моделі до балансу семантичного каналу "
        r"$\alpha \in [0{,}0; 1{,}0]$ на дискретній сітці з кроком 0,20 на наборі M-prepared (табл.\u00a02). Для кожного значення наведено "
        r"найкращий знайдений поріг $\tau^*$."
    )

    # Таблиця 2
    p_t2_num = doc.add_paragraph()
    p_t2_num.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_t2_num.paragraph_format.line_spacing = 1.05
    p_t2_num.paragraph_format.space_before = Pt(2)
    p_t2_num.paragraph_format.space_after = Pt(1)
    p_t2_num.paragraph_format.first_line_indent = Cm(0)
    r_t2n = p_t2_num.add_run("Таблиця 2")
    r_t2n.font.name = "Times New Roman"
    r_t2n.font.size = Pt(12)
    r_t2n.italic = True

    p_t2_title = doc.add_paragraph()
    p_t2_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t2_title.paragraph_format.line_spacing = 1.05
    p_t2_title.paragraph_format.space_before = Pt(0)
    p_t2_title.paragraph_format.space_after = Pt(2)
    p_t2_title.paragraph_format.first_line_indent = Cm(0)
    r_t2t = p_t2_title.add_run("Залежність метрик трасування від балансу семантики α (Dataset-M, режим M-prepared)")
    r_t2t.font.name = "Times New Roman"
    r_t2t.font.size = Pt(12)
    r_t2t.bold = True

    table2_data = [
        ["Вага α", "Поріг τ*", "Точність P", "Повнота R", "F1-міра", "Шум FDR, %", "Характеристика режиму"],
        ["0,0", "0,60", "0,452", "0,272", "0,339", "54,8", "Чисто структурне трасування AOC"],
        ["0,2", "0,50", "0,338", "0,466", "0,392", "66,2", "Домінування структурного каналу"],
        ["0,4", "0,45", "0,318", "0,621", "0,421", "68,2", "Збалансоване поєднання"],
        ["0,6", "0,45", "0,391", "0,592", "0,471", "60,9", "Оптимальна точка синергії"],
        ["0,8", "0,45", "0,338", "0,524", "0,411", "66,2", "Домінування семантичного каналу"],
        ["1,0", "0,50", "0,318", "0,398", "0,353", "68,2", "Чисто семантичне кодування SBERT"]
    ]

    t2 = doc.add_table(rows=len(table2_data), cols=len(table2_data[0]))
    t2.alignment = WD_TABLE_ALIGNMENT.CENTER
    t2.autofit = False
    col_widths2 = [Cm(1.8), Cm(1.9), Cm(2.1), Cm(2.1), Cm(1.9), Cm(2.2), Cm(5.0)]
    for i, w in enumerate(col_widths2):
        t2.columns[i].width = w

    for r_idx, row in enumerate(table2_data):
        tr = t2.rows[r_idx]._tr
        trPr = tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        if r_idx == 0:
            trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

        for c_idx, val in enumerate(row):
            cell = t2.cell(r_idx, c_idx)
            cell.width = col_widths2[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=35, bottom=35, left=50, right=50)
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.first_line_indent = Cm(0)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (c_idx == 6 and r_idx > 0) else WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(10.5)
            if r_idx == 0 or r_idx == 4:
                r.bold = True
    add_table_borders(t2)

    p_t2_src = doc.add_paragraph()
    p_t2_src.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_t2_src.paragraph_format.line_spacing = 1.05
    p_t2_src.paragraph_format.space_before = Pt(1)
    p_t2_src.paragraph_format.space_after = Pt(2)
    p_t2_src.paragraph_format.first_line_indent = Cm(0)
    r_t2s = p_t2_src.add_run("[авторська розробка]")
    r_t2s.font.name = "Times New Roman"
    r_t2s.font.size = Pt(11)
    r_t2s.italic = True

    add_body_p(
        r"Таблиця 2 підтверджує наявність синергетичного максимуму при $\alpha = 0{,}60$ (діапазон ефективності $\alpha \in [0{,}4; 0{,}8]$). "
        r"При перевірці перенесення порогу $\tau = 0{,}40$ (відкаліброваного на M-auto) на масив Rent-auto "
        r"гібрид досяг $F_1 = 0{,}357$ (проти 0,345 у SBERT). Однак на англомовному масиві Eng-auto гібрид поступився чистому SBERT "
        r"($F_1 = 0{,}111$ проти 0,200). Це важливий практичний результат: універсального налаштування не існує, а перевага структурного "
        r"каналу залежить від мови та якості синтаксичного розпізнавання."
    )
    add_body_p(
        r"*Аналіз впливу змін специфікацій та часова складність.* Змодельовано три сценарії модифікації вимог ($\alpha = 0{,}60$, $\tau = 0{,}42$): "
        r"1) Додавання вимоги безпеки REQ-NEW-01 до Dataset-M: на M-prepared виявлено всі 5 залежностей ($\text{IDA} = 100{,}0\u00a0\%$) "
        r"серед 31 кандидата з 60 ($\text{SSR} = (1 - 31/60) \times 100\u00a0\% = 48{,}3\u00a0\%$). На M-auto список звузився до 16 кандидатів із 60 "
        r"($\text{SSR} = (1 - 16/60) \times 100\u00a0\% = 73{,}3\u00a0\%$, знайдено 2 зв'язки, $\text{IDA} = 40{,}0\u00a0\%$). "
        r"2) Додавання вимоги захисту транзакцій NEW-ENG-01 до Eng-auto ($N = 50$ наявних вимог): відібрано 3 кандидатів із 50, "
        r"що дало максимальне скорочення $\text{SSR} = (1 - 3/50) \times 100\u00a0\% = 94{,}0\u00a0\%$, проте повнота склала "
        r"$\text{IDA} = 33{,}3\u00a0\%$ (1 зв'язок із 3), що ілюструє ризик пропусків при надмірному відсіюванні. "
        r"3) Модифікація вимоги рольового доступу REQ-S-13 (набір M-prepared): оскільки вимога вже входить до специфікації, простір пошуку складає "
        r"$N_{\text{total}} = 60 - 1 = 59$ вимог; виявлено 2 із 4 залежностей ($\text{IDA} = 50{,}0\u00a0\%$) серед 29 кандидатів "
        r"($\text{SSR} = (1 - 29/59) \times 100\u00a0\% = 50{,}8\u00a0\%$ проти $\text{SSR} = 15{,}3\u00a0\%$ та $\text{IDA} = 100{,}0\u00a0\%$ "
        r"у чистого AOC із 50 кандидатами). "
        r"Середній час повного матричного розрахунку обчислювальним ядром моделі наведено на рис.\u00a02."
    )

    # Вставка Рис. 2 (графік масштабованості та часу виконання)
    add_figure_block(FIG2_PATH, 2, "Залежність середнього часу розрахунків від обсягу вимог N", width_cm=7.5)

    add_body_p(
        r"Для $N = 100$ вимог середній час розрахунку складає $1{,}85 \pm 0{,}38\u00a0с$, а обробка повного графа зв'язків із 44 850 пар "
        r"($N = 300$) виконується на CPU в середньому за $4{,}51 \pm 0{,}53\u00a0с$ (рис.\u00a02), що вкладається в межі комфортної "
        r"інтерактивної взаємодії. "
        r"*Оцінювання наукової гіпотези:* "
        r"1) приріст $F_1$-міри на +73,0\u00a0% проти TF-IDF ($\ge 50\u00a0\%$) – **підтверджено**; "
        r"2) рівень інформаційного шуму $\text{FDR} = 60{,}9\u00a0\%$ (< 65\u00a0%) – **підтверджено**; "
        r"3) скорочення простору перегляду $\text{SSR} \ge 50\u00a0\%$ – **підтверджено частково**: у сценарії додавання на M-prepared орієнтація "
        r"на повну повноту ($\text{IDA} = 100\u00a0\%$) дала $\text{SSR} = 48{,}3\u00a0\%$ (дещо нижче орієнтиру 50\u00a0%), тоді як в інших "
        r"сценаріях скорочення становило 50,8–94,0\u00a0%. Перевага гібрида не підтвердилася на масиві Eng-auto, що чітко "
        r"окреслює межі застосовності підходу."
    )

    # 16. Висновки та практичні рекомендації
    add_body_p(
        "Запропоновано комбінований метод трасування вимог, що інтегрує векторні представлення SBERT із псевдодинамічним "
        "структуруванням AOC та міжкомпонентним шлюзом об'єктів. "
        r"На бенчмарку Dataset-M модель забезпечує $F_1 = 0{,}471$ (+73,0\u00a0% до TF-IDF за точним розрахунком та +33,4\u00a0% до SBERT), "
        r"знижуючи частку помилкових виявлень FDR до 60,9\u00a0%.",
        heading_prefix="Висновки та практичні рекомендації."
    )
    add_body_p(
        r"На M-prepared досліджено баланс $\alpha \in [0{,}4; 0{,}8]$ з найкращим результатом при $\alpha = 0{,}60$ "
        r"(на сітці з кроком 0,20) і порозі матриці $\tau^* = 0{,}45$. Поріг об'єктної подібності 0,48 та коефіцієнти "
        r"компонентного послаблення є фіксованими налаштуваннями. В аналізі впливу поріг 0,42 застосовується "
        r"до максимуму об'єктно-умовної ознаки та GuardLink для вибору міжкомпонентної формули оцінювання."
    )
    add_body_p(
        r"Розроблено клієнт-серверне середовище для порівняння методів визначення зв'язності вимог і формування кандидатів. "
        r"У досліджених сценаріях скорочення списку перегляду становило 48,3–94,0\u00a0%; ці значення слід оцінювати разом "
        r"із повнотою виявлення залежностей."
    )
    add_body_p(
        r"*Методичні обмеження та перспективи:* пороги відкалібровано на Dataset-M без розділення на навчальну/тестову вибірки на базі "
        r"авторської розмітки, тому результати є каліброваним потенціалом. На англомовному наборі Eng-auto гібрид поступився SBERT "
        r"($F_1 = 0{,}111$ проти 0,200), що засвідчує залежність від мови та екстрактора. Перспективи досліджень полягають у залученні незалежних "
        r"експертів для верифікації промислових масивів, удосконаленні багатомовних синтаксичних парсерів та адаптивному "
        r"навчанні вагових коефіцієнтів каналів."
    )
    add_body_p(
        r"*Практичні рекомендації:* 1) застосовувати баланс $\alpha \in [0{,}4; 0{,}8]$ (базове значення $\alpha = 0{,}60$); "
        r"2) формалізувати критичні вимоги за нотацією дій та guard-умов."
    )

    # 17. Список використаних джерел | References: (12 pt, 1.3 інтервал)
    p_ref_head = doc.add_paragraph()
    p_ref_head.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_ref_head.paragraph_format.line_spacing = 1.3
    p_ref_head.paragraph_format.space_before = Pt(6)
    p_ref_head.paragraph_format.space_after = Pt(3)
    p_ref_head.paragraph_format.first_line_indent = Cm(0)
    r_rh = p_ref_head.add_run("Список використаних джерел | References:")
    r_rh.font.name = "Times New Roman"
    r_rh.font.size = Pt(12)
    r_rh.bold = True

    references = [
        "Alturayeif, N., Ahmad, I., & Hassine, J. (2026). TraceLLM: Leveraging large language models with prompt engineering for enhanced requirements traceability. *arXiv preprint arXiv:2602.01253*. https://doi.org/10.48550/arXiv.2602.01253",
        "Ge, C., Wang, T., Yang, X., & Treude, C. (2025). Cross-level requirements tracing based on large language models. *IEEE Transactions on Software Engineering*, *51*(7), 2044-2066. https://doi.org/10.1109/TSE.2025.3572094",
        "Großer, K., Rukavitsyna, M., & Jürjens, J. (2023). A comparative evaluation of requirement template systems. In *2023 IEEE 31st International Requirements Engineering Conference (RE)* (pp. 41-52). IEEE. https://doi.org/10.1109/RE57278.2023.00014",
        "Guo, J., Cheng, J., & Cleland-Huang, J. (2017). Semantically enhanced software traceability using deep learning techniques. In *2017 IEEE/ACM 39th International Conference on Software Engineering (ICSE)* (pp. 3-14). IEEE. https://doi.org/10.1109/ICSE.2017.9",
        "Hey, T., Keim, J., & Corallo, S. (2024). Requirements classification for traceability link recovery. In *2024 IEEE 32nd International Requirements Engineering Conference (RE)* (pp. 155-167). IEEE. https://doi.org/10.1109/RE59067.2024.00024",
        "Lin, J., Liu, Y., Zeng, Q., Jiang, M., & Cleland-Huang, J. (2021). Traceability transformed: Generating more accurate links with pre-trained BERT models. In *2021 IEEE/ACM 43rd International Conference on Software Engineering (ICSE)* (pp. 324-335). IEEE. https://doi.org/10.1109/ICSE43902.2021.00040",
        "Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using siamese BERT-networks. In *Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing and the 9th International Joint Conference on Natural Language Processing (EMNLP-IJCNLP)* (pp. 3982-3992). Association for Computational Linguistics. https://doi.org/10.18653/v1/D19-1410",
        "Rempel, P., & Mäder, P. (2017). Preventing defects: The impact of requirements traceability completeness on software quality. *IEEE Transactions on Software Engineering*, *43*(8), 777-797. https://doi.org/10.1109/TSE.2016.2622264"
    ]

    for idx, ref_text in enumerate(references, 1):
        p_ref = doc.add_paragraph()
        p_ref.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_ref.paragraph_format.line_spacing = 1.3
        p_ref.paragraph_format.space_before = Pt(0)
        p_ref.paragraph_format.space_after = Pt(2)
        p_ref.paragraph_format.first_line_indent = Cm(-0.8)
        p_ref.paragraph_format.left_indent = Cm(0.8)

        r_num = p_ref.add_run(f"{idx}. ")
        r_num.font.name = "Times New Roman"
        r_num.font.size = Pt(12)
        r_num.bold = True

        add_formatted_runs(p_ref, ref_text, base_font_size=12, math_conv=math_conv)

    try:
        doc.save(OUTPUT_DOCX)
        print(f"[УСПІХ] Статтю успішно згенеровано: {OUTPUT_DOCX}")
    except PermissionError:
        alt_path = os.path.join(ARTICLE_DIR, "output", "Стаття-ТрасуванняВимог-нова.docx")
        doc.save(alt_path)
        print(f"[УВАГА] Основний файл відкрито в Microsoft Word. Оновлену версію успішно збережено як: {alt_path}")


if __name__ == "__main__":
    create_article_document()
