"""
Генерація наукової статті у форматі Microsoft Word (.docx) з файлу article.md
за правилами журналу «Грааль науки» (requirements-rules.md, references-rules.md, Article-example.docx).

Оформлення (як у Article-example.docx):
  A4, поля 2 см; Times New Roman; інтервал 1,5 у всьому документі;
  назви українською та англійською – 14 pt, жирний, по центру;
  авторські дані, анотація, ключові слова, список джерел – 12 pt;
  основний текст – 14 pt, по ширині, абзацний відступ 1 см;
  «Таблиця N» – курсив праворуч, назва – жирний по центру, джерело таблиці – жирний курсив;
  «Рис N. Назва» – по центру, назва жирна; таблиці та підписи – 12 pt (дозволено 10–12);
  формули – редактор формул Word (OMML), номер (N) праворуч;
  список джерел – APA 7, алфавітний порядок, один пункт – один абзац, виступ 0,5 см.

Запуск:  python scripts/generate_docx.py [шлях_до_docx]
"""

import os
import re
import sys
from io import BytesIO

import docx
import latex2mathml.converter
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from lxml import etree

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ARTICLE_DIR = os.path.dirname(SCRIPT_DIR)
PROJECT_ROOT = os.path.abspath(os.path.join(ARTICLE_DIR, "..", "..", ".."))
XSL_PATH = os.path.join(PROJECT_ROOT, "docs", "scripts", "MML2OMML.XSL")
SOURCE_MD = os.path.join(ARTICLE_DIR, "article.md")
OUTPUT_DOCX = os.path.join(ARTICLE_DIR, "output", "Стаття-СтійкістьТрасуванняВимог.docx")

FONT = "Times New Roman"
BODY_PT = 14
SMALL_PT = 12  # авторські дані, анотація, ключові слова, таблиці, підписи, джерела
TEXT_WIDTH_CM = 17.0  # 21 см - 2 × 2 см
SPACING = 1.5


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

        # Явні дужки для m:d без begChr/endChr (інакше Word інколи їх губить).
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

        for r in element.iter(qn("m:r")):
            w_rpr = r.find(qn("w:rPr"))
            if w_rpr is None:
                w_rpr = OxmlElement("w:rPr")
                m_rpr = r.find(qn("m:rPr"))
                r.insert(1 if m_rpr is not None else 0, w_rpr)
            for tag in ("w:sz", "w:szCs"):
                sz = OxmlElement(tag)
                sz.set(qn("w:val"), str(font_size * 2))
                w_rpr.append(sz)
        return element


# ---------------------------------------------------------------------------
# Допоміжні функції форматування
# ---------------------------------------------------------------------------
def set_run_font(run, size=BODY_PT, bold=False, italic=False, lang="uk-UA"):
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
    lang_el = OxmlElement("w:lang")
    lang_el.set(qn("w:val"), lang)
    rpr.append(lang_el)


def format_paragraph(p, align, first_line_cm=0.0, left_cm=0.0, keep_next=False):
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = SPACING
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Cm(first_line_cm)
    pf.left_indent = Cm(left_cm)
    pf.right_indent = Cm(0)
    pf.widow_control = True
    if keep_next:
        pf.keep_with_next = True


def nbsp(text):
    """Нерозривні пробіли (вимога зразка): «100,0 %», «табл. 1», «рис. 2», «pp. 225», ініціали перед прізвищем."""
    text = re.sub(r"(\d) %", "\\1\u00a0%", text)
    text = re.sub(r"\b(табл\.|рис\.|pp\.|Vol\.) (?=\d)", "\\1\u00a0", text)
    text = re.sub(r"(\b[А-ЯІЇЄҐA-Z]\.) (?=[А-ЯІЇЄҐA-Z]\.)", "\\1\u00a0", text)  # «В. О.»
    return text


INLINE_RE = re.compile(r"(\$[^$]+\$|\*\*[^*]+\*\*|\*[^*]+\*)")


def add_inline(p, text, math, size=BODY_PT, bold=False, italic=False, lang="uk-UA"):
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
        set_run_font(p.add_run(clean), size=size, bold=b, italic=i, lang=lang)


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
    """Біла рамка навколо рисунка, щоб крайні пікселі не обрізалися після масштабування у Word."""
    from PIL import Image

    img = Image.open(path).convert("RGB")
    canvas = Image.new("RGB", (img.width + 2 * pad, img.height + 2 * pad), "white")
    canvas.paste(img, (pad, pad))
    buf = BytesIO()
    canvas.save(buf, format="PNG", dpi=img.info.get("dpi", (96, 96)))
    buf.seek(0)
    return buf


def prevent_row_split(row, header=False):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))
    if header:
        trPr.append(OxmlElement("w:tblHeader"))


def column_widths(rows):
    """Ширини стовпців пропорційно довжині найдовшого слова/вмісту, у сумі – ширина тексту."""
    n = len(rows[0])
    weights = []
    for c in range(n):
        longest = max(len(r[c].replace("**", "")) for r in rows[1:])
        header_word = max(len(w) for w in rows[0][c].split())
        weights.append(max(min(longest, 34), header_word, 9))
    total = sum(weights)
    return [TEXT_WIDTH_CM * w / total for w in weights]


# ---------------------------------------------------------------------------
# Блоки документа
# ---------------------------------------------------------------------------
class ArticleBuilder:
    def __init__(self):
        self.doc = docx.Document()
        self.math = MathConverter(XSL_PATH)
        self.figure_no = 0
        self.lang = "uk-UA"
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
        normal.paragraph_format.line_spacing = SPACING

    def empty_line(self, size=BODY_PT):
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.LEFT)
        set_run_font(p.add_run(""), size=size)

    def title(self, text, english=False):
        self.lang = "en-US" if english else "uk-UA"
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.CENTER, keep_next=True)
        set_run_font(p.add_run(text.upper()), bold=True, lang=self.lang)
        self.empty_line()

    def authors(self, lines):
        for line in lines:
            p = self.doc.add_paragraph()
            format_paragraph(p, WD_ALIGN_PARAGRAPH.RIGHT, keep_next=True)
            add_inline(p, line, self.math, size=SMALL_PT, lang=self.lang)
        self.empty_line(SMALL_PT)

    def abstract(self, label, text):
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_cm=1.0)
        set_run_font(p.add_run(label + " "), size=SMALL_PT, bold=True, lang=self.lang)
        add_inline(p, text, self.math, size=SMALL_PT, lang=self.lang)

    def keywords(self, label, text):
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_cm=1.0)
        set_run_font(p.add_run(label + " "), size=SMALL_PT, bold=True, italic=True, lang=self.lang)
        set_run_font(p.add_run(text), size=SMALL_PT, italic=True, lang=self.lang)

    def separator(self):
        self.empty_line()
        self.empty_line()

    def body(self, text, indent=True):
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_cm=1.0 if indent else 0.0)
        add_inline(p, text, self.math)
        return p

    def where(self, text):
        """«де …» – курсивом без абзацного відступу, як у зразку."""
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.JUSTIFY)
        add_inline(p, text, self.math)

    def formula(self, latex, number):
        """Формула по центру, номер (N) біля правого поля (як у зразку)."""
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.LEFT, keep_next=True)
        stops = p.paragraph_format.tab_stops
        stops.add_tab_stop(Cm(TEXT_WIDTH_CM / 2), WD_TAB_ALIGNMENT.CENTER)
        stops.add_tab_stop(Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT)
        set_run_font(p.add_run("\t"))
        p._p.append(self.math.to_omml(latex))
        set_run_font(p.add_run("\t"))
        set_run_font(p.add_run(f"({number})"))

    def figure(self, caption, path, width_cm):
        self.figure_no += 1
        p_img = self.doc.add_paragraph()
        format_paragraph(p_img, WD_ALIGN_PARAGRAPH.CENTER, keep_next=True)
        p_img.paragraph_format.line_spacing = 1.0
        p_img.add_run().add_picture(padded_image(os.path.join(ARTICLE_DIR, path)), width=Cm(width_cm))
        p_cap = self.doc.add_paragraph()
        format_paragraph(p_cap, WD_ALIGN_PARAGRAPH.CENTER)
        set_run_font(p_cap.add_run(f"Рис {self.figure_no}. "), size=SMALL_PT)
        set_run_font(p_cap.add_run(caption), size=SMALL_PT, bold=True)

    def table(self, number, caption, rows, source):
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.RIGHT, keep_next=True)
        set_run_font(p.add_run(f"Таблиця {number}"), size=SMALL_PT, italic=True)
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.CENTER, keep_next=True)
        set_run_font(p.add_run(caption), size=SMALL_PT, bold=True)

        widths = column_widths(rows)
        tbl = self.doc.add_table(rows=len(rows), cols=len(rows[0]))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        add_table_borders(tbl)
        for r_idx, row in enumerate(rows):
            prevent_row_split(tbl.rows[r_idx], header=r_idx == 0)
            for c_idx, value in enumerate(row):
                cell = tbl.cell(r_idx, c_idx)
                cell.width = Cm(widths[c_idx])
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                set_cell_margins(cell)
                cp = cell.paragraphs[0]
                # Числа – по центру; текст першого стовпця – ліворуч; заголовок – по центру.
                is_number = re.fullmatch(r"[\d\s,.±–−…/*%із]+", value.replace("**", "")) is not None
                align = WD_ALIGN_PARAGRAPH.CENTER if (r_idx == 0 or is_number or c_idx > 0) else WD_ALIGN_PARAGRAPH.LEFT
                format_paragraph(cp, align, keep_next=r_idx < len(rows) - 1)
                cp.paragraph_format.line_spacing = 1.0
                add_inline(cp, value, self.math, size=SMALL_PT, bold=(r_idx == 0))

        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.LEFT)
        set_run_font(p.add_run(source), size=SMALL_PT, bold=True, italic=True)

    def references_heading(self, text):
        self.empty_line()
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.LEFT, keep_next=True)
        set_run_font(p.add_run(text), size=SMALL_PT, bold=True)

    def reference(self, number, text):
        # Один пункт джерела – один абзац без розривів; виступ 0,5 см (як у зразку).
        p = self.doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_cm=-0.5, left_cm=0.5)
        set_run_font(p.add_run(f"{number}. "), size=SMALL_PT, lang="en-US")
        add_inline(p, text, self.math, size=SMALL_PT, lang="en-US")

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        props = self.doc.core_properties
        props.author = "Імя Фамілія По батькові; Імя Фамілія По батькові"
        props.title = "Стійкість і межі застосовності гібридного трасування вимог"
        props.language = "uk-UA"
        self.doc.save(path)


# ---------------------------------------------------------------------------
# Розбір article.md
# ---------------------------------------------------------------------------
FORMULA_RE = re.compile(r"^\$\$(.+)\$\$\s*\{#(\d+)\}\s*$")
FIGURE_RE = re.compile(r"^!\[(.+?)\]\((.+?)\)(?:\{width=([\d.]+)\})?\s*$")
TABLE_START_RE = re.compile(r"^:::\s*table\s+(\d+)\s*\|\s*(.+)$")
BLOCK_RE = re.compile(r"^:::\s*(authors|abstract|keywords|where)\s*(.*)$")
REF_RE = re.compile(r"^(\d+)\.\s+(.+)$")


def read_block(lines, i):
    block = []
    while lines[i].strip() != ":::":
        if lines[i].strip():
            block.append(lines[i].strip())
        i += 1
    return block, i + 1


def build(md_text):
    md_text = re.sub(r"<!--.*?-->", "", md_text, flags=re.S)
    lines = md_text.splitlines()
    b = ArticleBuilder()
    titles = 0
    in_refs = False
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if not line:
            continue
        if line.startswith("# "):
            b.title(line[2:].strip(), english=titles > 0)
            titles += 1
        elif line == "---":
            b.separator()
            b.lang = "uk-UA"
        elif BLOCK_RE.match(line):
            kind, label = BLOCK_RE.match(line).groups()
            block, i = read_block(lines, i)
            if kind == "authors":
                b.authors(block)
            elif kind == "abstract":
                b.abstract(label, " ".join(block))
            elif kind == "keywords":
                b.keywords(label, " ".join(block))
            else:
                for text in block:
                    b.where(text)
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
            m = REF_RE.match(line)
            b.reference(m.group(1), m.group(2))
        else:
            b.body(line)
    return b


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    with open(SOURCE_MD, encoding="utf-8") as f:
        builder = build(f.read())
    out = sys.argv[1] if len(sys.argv) > 1 else OUTPUT_DOCX
    builder.save(out)
    print(f"Збережено: {out}")


if __name__ == "__main__":
    main()
