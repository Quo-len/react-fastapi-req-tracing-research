"""
Перевірка згенерованої статті на відповідність вимогам журналу (requirements-rules.md, references-rules.md).

1. Формальні параметри .docx: A4, поля 2 см, Times New Roman, кегль 14 в основному тексті та 12 у службових
   елементах (дозволено 10–12), інтервал 1,5, абзацний відступ 1 см.
2. Зміст за вимогами: анотації українською та англійською 200–2000 символів, не менше 3 ключових слів,
   не менше 3 джерел, алфавітний порядок (кирилиця, потім латиниця, як у зразку), кожне джерело процитоване,
   немає посилань на неіснуючі номери, самоцитування ≤ 25 %, у джерелах із DOI вказано https://doi.org/….
3. Обсяг: експорт у PDF через Microsoft Word, 5–10 сторінок; прев'ю сторінок у output/preview/.

Запуск:  python scripts/check_layout.py [шлях_до_docx]
"""

import os
import re
import sys

import docx
from docx.oxml.ns import qn
from docx.shared import Cm

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ARTICLE_DIR = os.path.dirname(SCRIPT_DIR)
DEFAULT_DOCX = os.path.join(ARTICLE_DIR, "output", "Стаття-СтійкістьТрасуванняВимог.docx")
PREVIEW_DIR = os.path.join(ARTICLE_DIR, "output", "preview")
SOURCE_MD = os.path.join(ARTICLE_DIR, "article.md")

MIN_PAGES, MAX_PAGES = 5, 10
SELF_AUTHORS = ("Імя Фамілія По батькові",)


def check_docx(path):
    problems = []
    d = docx.Document(path)
    s = d.sections[0]
    if abs(s.page_width.cm - 21.0) > 0.05 or abs(s.page_height.cm - 29.7) > 0.05:
        problems.append("розмір сторінки не A4")
    for name in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        if abs(getattr(s, name).cm - 2.0) > 0.02:
            problems.append(f"поле {name} ≠ 2 см")

    for p in d.paragraphs:
        if p.text.strip() and p.paragraph_format.line_spacing not in (1.0, 1.5):
            problems.append(f"інтервал {p.paragraph_format.line_spacing}: {p.text[:40]!r}")
        for r in p.runs:
            if not r.text.strip():
                continue
            if r.font.name != "Times New Roman":
                problems.append(f"шрифт {r.font.name!r}: {r.text[:40]!r}")
            if r.font.size is None or r.font.size.pt not in (12, 14):
                problems.append(f"кегль {r.font.size.pt if r.font.size else None}: {r.text[:40]!r}")
        fl = p.paragraph_format.first_line_indent
        if p.alignment == 3 and fl is not None and fl.cm > 0 and abs(fl.cm - 1.0) > 0.01:
            problems.append(f"відступ {fl.cm:.2f} см: {p.text[:40]!r}")

    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    for r in p.runs:
                        if r.font.size is not None and not 10 <= r.font.size.pt <= 12:
                            problems.append(f"кегль у таблиці {r.font.size.pt}: {r.text[:30]!r}")

    n_math = len(d.element.body.findall(".//" + qn("m:oMath")))
    return problems, n_math


def check_content(md_text):
    problems, info = [], []
    md_text = re.sub(r"<!--.*?-->", "", md_text, flags=re.S)

    for label in ("Анотація.", "Summary."):
        m = re.search(r"::: abstract " + re.escape(label) + r"\n(.+?)\n:::", md_text, flags=re.S)
        n = len(m.group(1).strip()) if m else 0
        info.append(f"{label} {n} знаків")
        if not 200 <= n <= 2000:
            problems.append(f"{label} {n} знаків (потрібно 200–2000)")
    for label in ("Ключові слова:", "Keywords:"):
        m = re.search(r"::: keywords " + re.escape(label) + r"\n(.+?)\n:::", md_text, flags=re.S)
        n = len([k for k in m.group(1).strip().rstrip(".").split(";") if k.strip()]) if m else 0
        if n < 3:
            problems.append(f"{label} {n} (потрібно ≥ 3)")

    body, refs_part = md_text.split("## Список використаних джерел", 1)
    refs = re.findall(r"^\d+\.\s+(.+)$", refs_part, flags=re.M)
    info.append(f"джерел: {len(refs)}")
    if len(refs) < 3:
        problems.append("менше 3 джерел")

    def sort_key(ref):
        first = ref.lstrip("*").strip()
        cyr = bool(re.match(r"[А-ЯІЇЄҐа-яіїєґ]", first))
        return (0 if cyr else 1, first.casefold())

    if [sort_key(r) for r in refs] != sorted(sort_key(r) for r in refs):
        problems.append("список джерел не в алфавітному порядку")

    cited = set()
    for group in re.findall(r"\[([\d;,\s]+)\]", body):
        for n in re.split(r"[;,]", group):
            if n.strip():
                cited.add(int(n))
    missing = set(range(1, len(refs) + 1)) - cited
    extra = {n for n in cited if n > len(refs)}
    if missing:
        problems.append(f"не процитовано джерела: {sorted(missing)}")
    if extra:
        problems.append(f"посилання на неіснуючі номери: {sorted(extra)}")

    own = sum(1 for r in refs if r.startswith(SELF_AUTHORS))
    share = own / len(refs) if refs else 0
    info.append(f"самоцитування {own}/{len(refs)} = {share:.0%}")
    if share > 0.25:
        problems.append(f"самоцитування {share:.0%} > 25 %")
    for r in refs:
        if "doi" in r.lower() and "https://doi.org/" not in r:
            problems.append(f"DOI не у форматі https://doi.org/: {r[:50]!r}")
    return problems, info


def export_pdf(docx_path):
    import win32com.client  # Microsoft Word

    pdf_path = os.path.splitext(docx_path)[0] + ".pdf"
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        doc = word.Documents.Open(os.path.abspath(docx_path), ReadOnly=True)
        pages = doc.ComputeStatistics(2)  # wdStatisticPages
        doc.ExportAsFixedFormat(os.path.abspath(pdf_path), 17)  # wdExportFormatPDF
        doc.Close(False)
    finally:
        word.Quit()
    return pdf_path, pages


def analyse_pdf(pdf_path):
    import pymupdf

    os.makedirs(PREVIEW_DIR, exist_ok=True)
    for f in os.listdir(PREVIEW_DIR):
        os.remove(os.path.join(PREVIEW_DIR, f))
    pdf = pymupdf.open(pdf_path)
    last = pdf[-1]
    content_h = last.rect.height - 2 * 56.7  # 2 см у пунктах
    bottom = max((b[3] for b in last.get_text("blocks")), default=0)
    fill = (bottom - 56.7) / content_h
    for i, page in enumerate(pdf, start=1):
        page.get_pixmap(dpi=70).save(os.path.join(PREVIEW_DIR, f"page-{i}.png"))
    return len(pdf), fill


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DOCX
    problems, n_math = check_docx(path)
    with open(SOURCE_MD, encoding="utf-8") as f:
        content_problems, info = check_content(f.read())
    problems += content_problems
    print(f"Формул OMML: {n_math}; " + "; ".join(info))
    pdf_path, word_pages = export_pdf(path)
    pdf_pages, fill = analyse_pdf(pdf_path)
    print(f"Сторінок (Word): {word_pages}; у PDF: {pdf_pages}; заповнення останньої: {fill:.0%}")
    print(f"PDF: {pdf_path}\nПрев'ю: {PREVIEW_DIR}")
    if not MIN_PAGES <= word_pages <= MAX_PAGES:
        problems.append(f"обсяг {word_pages} с. поза межами {MIN_PAGES}–{MAX_PAGES}")
    if problems:
        print("ЗАУВАЖЕННЯ:")
        for p in dict.fromkeys(problems):
            print("  –", p)
        sys.exit(1)
    print("OK: усі перевірки пройдено")


if __name__ == "__main__":
    main()
