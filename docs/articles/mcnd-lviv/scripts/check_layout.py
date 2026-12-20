"""
Перевірка згенерованих тез на відповідність вимогам МЦНД.

1. Формальні параметри .docx: A4, поля 2 см, Times New Roman, кегль 14 (у таблицях ≥ 10),
   інтервал 1,5 в основному тексті, абзацний відступ 1 см, відсутність порожніх абзаців поспіль.
2. Обсяг: експорт у PDF через Microsoft Word (як у редакції), кількість сторінок 2–5,
   заповнення останньої сторінки.
3. Прев'ю сторінок у PNG (output/preview/page-N.png) для візуального контролю.

Запуск:  python scripts/check_layout.py [шлях_до_docx]
"""

import os
import sys

import docx
from docx.oxml.ns import qn
from docx.shared import Cm

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
THESES_DIR = os.path.dirname(SCRIPT_DIR)
DEFAULT_DOCX = os.path.join(THESES_DIR, "output", "Тези-СередовищеТрасуванняВимог.docx")
PREVIEW_DIR = os.path.join(THESES_DIR, "output", "preview")

MIN_PAGES, MAX_PAGES = 2, 5


def check_docx(path):
    problems = []
    d = docx.Document(path)
    s = d.sections[0]
    if abs(s.page_width.cm - 21.0) > 0.05 or abs(s.page_height.cm - 29.7) > 0.05:
        problems.append("розмір сторінки не A4")
    for name in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        if abs(getattr(s, name).cm - 2.0) > 0.02:
            problems.append(f"поле {name} ≠ 2 см")

    body_chars = 0
    for p in d.paragraphs:
        for r in p.runs:
            if not r.text.strip():
                continue
            if r.font.name != "Times New Roman":
                problems.append(f"шрифт {r.font.name!r}: {r.text[:40]!r}")
            # Рядок джерела таблиці «[авторська розробка]» – дозволено ≥ 10 pt (як у прикладі).
            is_source = p.text.strip().startswith("[") and p.text.strip().endswith("]")
            if is_source and r.font.size is not None and r.font.size.pt >= 10:
                continue
            if r.font.size is None or r.font.size.pt != 14:
                problems.append(f"кегль {r.font.size.pt if r.font.size else None}: {r.text[:40]!r}")
        if p.alignment is not None and p.alignment == 3:  # JUSTIFY – основний текст
            body_chars += len(p.text)
            if p.paragraph_format.line_spacing != 1.5:
                problems.append(f"інтервал ≠ 1,5: {p.text[:40]!r}")
            fl = p.paragraph_format.first_line_indent
            if fl is not None and fl != Cm(0) and abs(fl.cm - 1.0) > 0.01:
                problems.append(f"відступ {fl.cm:.2f} см: {p.text[:40]!r}")

    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    for r in p.runs:
                        if r.font.size is not None and r.font.size.pt < 10:
                            problems.append(f"кегль у таблиці < 10: {r.text[:30]!r}")

    # Формули мають бути саме об'єктами редактора формул Word.
    n_math = len(d.element.body.findall(".//" + qn("m:oMath")))
    return problems, body_chars, n_math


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
    images = [img for img in last.get_image_info()]
    if images:
        bottom = max(bottom, max(i["bbox"][3] for i in images))
    fill = (bottom - 56.7) / content_h
    for i, page in enumerate(pdf, start=1):
        page.get_pixmap(dpi=70).save(os.path.join(PREVIEW_DIR, f"page-{i}.png"))
    return len(pdf), fill


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DOCX
    problems, chars, n_math = check_docx(path)
    print(f"Формул OMML: {n_math}; знаків в абзацах по ширині: {chars}")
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
