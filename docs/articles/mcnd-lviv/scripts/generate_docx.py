"""
Генерація тез доповіді у форматі Microsoft Word (.docx) з файлу theses.md
відповідно до вимог I Міжнародної наукової конференції
«Сучасний науковий дискурс: концепції, методології та перспективи міждисциплінарного розвитку» (МЦНД, Львів, 5 грудня 2026).

Вимоги (conference-requirements.md, 05_12_2026_ua.pdf, examplenew.docx):
  A4, поля 2 см, Times New Roman 14, інтервал 1,5, абзацний відступ 1 см, по ширині;
  назва – великі літери, жирний, по центру; автори та керівник – по правому краю;
  країна – курсив по правому краю; формули – редактор формул Word (OMML), номер (N) курсивом;
  «Рис N. Назва» по центру (назва жирна); «Таблиця N» курсивом праворуч, назва жирна по центру,
  джерело таблиці жирним курсивом; текст у таблицях і підписах – не менше 10 pt.
  Обсяг тез – 2–5 повних сторінок (перевіряє scripts/check_layout.py).

Запуск:  python scripts/generate_docx.py
"""

import os
import re
import sys

import docx
import latex2mathml.converter
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from lxml import etree

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
THESES_DIR = os.path.dirname(SCRIPT_DIR)
PROJECT_ROOT = os.path.abspath(os.path.join(THESES_DIR, "..", "..", ".."))
XSL_PATH = os.path.join(PROJECT_ROOT, "docs", "scripts", "MML2OMML.XSL")
SOURCE_MD = os.path.join(THESES_DIR, "theses.md")
OUTPUT_DOCX = os.path.join(THESES_DIR, "output", "Тези-СередовищеТрасуванняВимог.docx")

FONT = "Times New Roman"
BODY_PT = 14
TABLE_PT = 12
TEXT_WIDTH_CM = 17.0  # 21 см - 2 × 2 см


# ---------------------------------------------------------------------------
# Формули: LaTeX -> MathML -> OMML (нативний редактор формул Word)
# ---------------------------------------------------------------------------
class MathConverter:
    def __init__(self, xsl_path):
        if not os.path.exists(xsl_path):
            raise FileNotFoundError(f"MML2OMML.XSL не знайдено: {xsl_path}")
        self.transform = etree.XSLT(etree.parse(xsl_path))

    def to_omml(self, latex, font_size=BODY_PT):
        mml = latex2mathml.converter.convert(latex.strip())
        omml = self.transform(etree.fromstring(mml))
        element = parse_xml(etree.tostring(omml, encoding="unicode"))

        # Явні круглі дужки для m:d без begChr/endChr (інакше Word інколи їх губить).
        for d in element.iter(qn("m:d")):
            dPr = d.find(qn("m:dPr"))
            if dPr is None:
                continue
            if dPr.find(qn("m:begChr")) is None:
                beg = OxmlElement("m:begChr")
                beg.set(qn("m:val"), "(")
                dPr.insert(0, beg)
            if dPr.find(qn("m:endChr")) is None:
                end = OxmlElement("m:endChr")
                end.set(qn("m:val"), ")")
                dPr.append(end)

        # Системи (cases): стовпці вирівнюються по лівому краю.
        for mcjc in element.iter(qn("m:mcJc")):
            mcjc.set(qn("m:val"), "left")
        for mpr in element.iter(qn("m:mPr")):
            if mpr.find(qn("m:mcs")) is None:
                continue
            for mc in mpr.iter(qn("m:mcPr")):
                if mc.find(qn("m:mcJc")) is None:
                    jc = OxmlElement("m:mcJc")
                    jc.set(qn("m:val"), "left")
                    mc.append(jc)

        for r in element.iter(qn("m:r")):
            # Український текст у формулі (\text{...}) – прямим шрифтом Times New Roman.
            t = r.find(qn("m:t"))
            is_text = t is not None and re.search(r"[А-Яа-яІіЇїЄєҐґ]", t.text or "")
            w_rpr = r.find(qn("w:rPr"))
            if w_rpr is None:
                w_rpr = OxmlElement("w:rPr")
                m_rpr = r.find(qn("m:rPr"))
                r.insert(1 if m_rpr is not None else 0, w_rpr)
            if is_text:
                m_rpr = r.find(qn("m:rPr"))
                if m_rpr is None:
                    m_rpr = OxmlElement("m:rPr")
                    r.insert(0, m_rpr)
                if m_rpr.find(qn("m:nor")) is None:
                    m_rpr.append(OxmlElement("m:nor"))
                fonts = OxmlElement("w:rFonts")
                for attr in ("w:ascii", "w:hAnsi", "w:cs"):
                    fonts.set(qn(attr), FONT)
                w_rpr.append(fonts)
            for tag in ("w:sz", "w:szCs"):
                sz = OxmlElement(tag)
                sz.set(qn("w:val"), str(font_size * 2))
                w_rpr.append(sz)
        return element


# ---------------------------------------------------------------------------
# Допоміжні функції форматування
# ---------------------------------------------------------------------------
def set_run_font(run, size=BODY_PT, bold=False, italic=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(0, 0, 0)
    rpr = run._r.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(attr), FONT)
    lang = OxmlElement("w:lang")
    lang.set(qn("w:val"), "uk-UA")
    rpr.append(lang)


def format_paragraph(p, align, first_line_cm=0.0, line_spacing=1.5, keep_next=False):
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = line_spacing
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Cm(first_line_cm)
    pf.left_indent = Cm(0)
    pf.right_indent = Cm(0)
    pf.widow_control = True
    if keep_next:
        pf.keep_with_next = True


def nbsp(text):
    """Нерозривні пробіли: «P. 3982», «С. 832», «№ 80», «33,3 %» не розриваються між рядками."""
    text = re.sub(r"(\bP\.|\bС\.|№) (?=\d)", "\\1\u00a0", text)
    text = re.sub(r"(\d) (?=с\.)", "\\1\u00a0", text)  # «5 с.»
    return re.sub(r"(\d) %", "\\1\u00a0%", text)


INLINE_RE = re.compile(r"(\$[^$]+\$|\*\*[^*]+\*\*|\*[^*]+\*)")


def add_inline(p, text, math, size=BODY_PT, bold=False, italic=False):
    """Текст з **жирним**, *курсивом* і $формулами$."""
    text = nbsp(text.replace("—", "–"))
    for token in INLINE_RE.split(text):
        if not token:
            continue
        if token.startswith("$") and token.endswith("$") and len(token) > 2:
            p._p.append(math.to_omml(token[1:-1], font_size=size))
            continue
        b, i, clean = bold, italic, token
        if token.startswith("**") and token.endswith("**") and len(token) > 4:
            b, clean = True, token[2:-2]
        elif token.startswith("*") and token.endswith("*") and len(token) > 2:
            i, clean = True, token[1:-1]
        set_run_font(p.add_run(clean), size=size, bold=b, italic=i)


def set_cell_margins(cell, top=30, bottom=30, left=60, right=60):
    tcPr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        mar.append(node)
    tcPr.append(mar)


def add_table_borders(table):
    table._tbl.tblPr.append(parse_xml(f"""
        <w:tblBorders {nsdecls('w')}>
            <w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>
        </w:tblBorders>"""))


def padded_image(path, pad=8):
    """Біла рамка навколо рисунка: лінії діаграм drawio лежать на крайніх пікселях
    і після масштабування у Word обрізаються."""
    from io import BytesIO

    from PIL import Image

    img = Image.open(path).convert("RGB")
    canvas = Image.new("RGB", (img.width + 2 * pad, img.height + 2 * pad), "white")
    canvas.paste(img, (pad, pad))
    buf = BytesIO()
    canvas.save(buf, format="PNG", dpi=img.info.get("dpi", (96, 96)))
    buf.seek(0)
    return buf


def prevent_row_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


# ---------------------------------------------------------------------------
# Блоки документа
# ---------------------------------------------------------------------------
class ThesesBuilder:
    def __init__(self):
        self.doc = docx.Document()
        self.math = MathConverter(XSL_PATH)
        self.figure_no = 0
        self._setup_page()

    def _setup_page(self):
        s = self.doc.sections[0]
        s.page_width, s.page_height = Cm(21.0), Cm(29.7)
        s.top_margin = s.bottom_margin = s.left_margin = s.right_margin = Cm(2.0)
        s.header_distance = s.footer_distance = Cm(1.25)
        normal = self.doc.styles["Normal"]
        normal.font.name = FONT
        normal.font.size = Pt(BODY_PT)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        normal.paragraph_format.space_after = Pt(0)
        normal.paragraph_format.line_spacing = 1.5

    def empty_line(self):
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.LEFT)
        set_run_font(p.add_run(""))

    def title(self, text):
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.CENTER, keep_next=True)
        set_run_font(p.add_run(text.upper()), bold=True)
        self.empty_line()

    def header(self, lines):
        for line in lines:
            p = self.doc.add_paragraph()
            format_paragraph(p, WD_ALIGN_PARAGRAPH.RIGHT, keep_next=True)
            add_inline(p, line, self.math)
        self.empty_line()

    def body(self, text, indent=True):
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_cm=1.0 if indent else 0.0)
        add_inline(p, text, self.math)
        return p

    def formula(self, latex, number):
        """Формула по центру, номер (N) курсивом біля правого поля (як у прикладі)."""
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.LEFT, keep_next=True)
        stops = p.paragraph_format.tab_stops
        stops.add_tab_stop(Cm(TEXT_WIDTH_CM / 2), WD_TAB_ALIGNMENT.CENTER)
        stops.add_tab_stop(Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT)
        set_run_font(p.add_run("\t"))
        p._p.append(self.math.to_omml(latex))
        set_run_font(p.add_run("\t"))
        set_run_font(p.add_run(f"({number})"), italic=True)

    def figure(self, caption, path, width_cm):
        self.figure_no += 1
        p_img = self.doc.add_paragraph()
        format_paragraph(p_img, WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0, keep_next=True)
        p_img.add_run().add_picture(padded_image(os.path.join(THESES_DIR, path)), width=Cm(width_cm))
        p_cap = self.doc.add_paragraph()
        format_paragraph(p_cap, WD_ALIGN_PARAGRAPH.CENTER)
        set_run_font(p_cap.add_run(f"Рис {self.figure_no}. "))
        set_run_font(p_cap.add_run(caption), bold=True)

    def table(self, number, caption, rows, source):
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.RIGHT, keep_next=True)
        set_run_font(p.add_run(f"Таблиця {number}"), italic=True)
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.CENTER, keep_next=True)
        set_run_font(p.add_run(caption), bold=True)

        n_cols = len(rows[0])
        widths = [4.2] + [(TEXT_WIDTH_CM - 4.2) / (n_cols - 1)] * (n_cols - 1)
        tbl = self.doc.add_table(rows=len(rows), cols=n_cols)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        add_table_borders(tbl)
        for r_idx, row in enumerate(rows):
            prevent_row_split(tbl.rows[r_idx])
            for c_idx, value in enumerate(row):
                cell = tbl.cell(r_idx, c_idx)
                cell.width = Cm(widths[c_idx])
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                set_cell_margins(cell)
                cp = cell.paragraphs[0]
                # Числа – по центру, текст і перший стовпець – ліворуч; заголовок – по центру.
                is_number = re.fullmatch(r"[\d\s,.±–*%]+", value.replace("**", "")) is not None
                if r_idx == 0 or (is_number and c_idx > 0):
                    align = WD_ALIGN_PARAGRAPH.CENTER
                else:
                    align = WD_ALIGN_PARAGRAPH.LEFT
                # Таблицю не розривати між сторінками: усі рядки, крім останнього, «з наступним».
                format_paragraph(cp, align, line_spacing=1.0, keep_next=r_idx < len(rows) - 1)
                add_inline(cp, value, self.math, size=TABLE_PT, bold=(r_idx == 0))

        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.LEFT)
        # Як у examplenew.docx: жирний курсив, 12 pt.
        set_run_font(p.add_run(source), size=12, bold=True, italic=True)

    def references_heading(self, text):
        self.empty_line()  # як у прикладі: порожній рядок перед списком джерел
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.CENTER, keep_next=True)
        set_run_font(p.add_run(text), bold=True)

    def reference(self, text):
        # Один пункт джерела – один абзац, без розривів рядка.
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_cm=1.0)
        set_run_font(p.add_run(nbsp(text.replace("—", "–"))))

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        props = self.doc.core_properties
        props.author = "Імя Фамілія По батькові"
        props.title = "Тези доповіді"
        props.language = "uk-UA"
        self.doc.save(path)


# ---------------------------------------------------------------------------
# Розбір theses.md
# ---------------------------------------------------------------------------
FORMULA_RE = re.compile(r"^\$\$(.+)\$\$\s*\{#(\d+)\}\s*$")
FIGURE_RE = re.compile(r"^!\[(.+?)\]\((.+?)\)(?:\{width=([\d.]+)\})?\s*$")
TABLE_START_RE = re.compile(r"^:::\s*table\s+(\d+)\s*\|\s*(.+)$")
REF_RE = re.compile(r"^\d+\.\s+(.+)$")


def build(md_text):
    md_text = re.sub(r"<!--.*?-->", "", md_text, flags=re.S)
    lines = md_text.splitlines()
    b = ThesesBuilder()
    in_refs = False
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if not line:
            continue

        if line.startswith("# "):
            b.title(line[2:].strip())
        elif line == "::: header":
            block = []
            while lines[i].strip() != ":::":
                if lines[i].strip():
                    block.append(lines[i].strip())
                i += 1
            i += 1
            b.header(block)
        elif line == "::: where":
            while lines[i].strip() != ":::":
                if lines[i].strip():
                    b.body(lines[i].strip(), indent=False)
                i += 1
            i += 1
        elif TABLE_START_RE.match(line):
            m = TABLE_START_RE.match(line)
            rows, source = [], ""
            while lines[i].strip() != ":::":
                row = lines[i].strip()
                if row.startswith("|"):
                    cells = [c.strip() for c in row.strip("|").split("|")]
                    if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                        rows.append(cells)
                elif row:
                    source = row
                i += 1
            i += 1
            b.table(m.group(1), m.group(2).strip(), rows, source)
        elif FORMULA_RE.match(line):
            m = FORMULA_RE.match(line)
            b.formula(m.group(1), m.group(2))
        elif FIGURE_RE.match(line):
            m = FIGURE_RE.match(line)
            b.figure(m.group(1), m.group(2), float(m.group(3) or TEXT_WIDTH_CM))
        elif line.startswith("## "):
            in_refs = True
            b.references_heading(line[3:].strip())
        elif in_refs and REF_RE.match(line):
            b.reference(line)
        else:
            b.body(line)
    return b


def main():
    with open(SOURCE_MD, encoding="utf-8") as f:
        builder = build(f.read())
    out = sys.argv[1] if len(sys.argv) > 1 else OUTPUT_DOCX
    builder.save(out)
    print(f"Збережено: {out}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
