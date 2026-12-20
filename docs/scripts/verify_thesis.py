"""Check the generated Word document after sync_to_docx.py.

Numbers and tables are checked against the frozen snapshot by server/experiments/verify_audit.py;
this script checks the Word layout required by the department guidelines.
    server/venv/Scripts/python.exe docs/scripts/verify_thesis.py
"""
import argparse
import re
import sys
from pathlib import Path
from docx import Document
from docx.shared import Mm, Cm

D = Path(__file__).resolve().parent.parent
M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--docx', type=Path, default=D / 'output' / 'Чорновик.docx')
    args = parser.parse_args()
    doc = Document(args.docx)
    errors, checks = [], []

    def check(ok, label):
        (checks if ok else errors).append(label)

    for i, s in enumerate(doc.sections):
        got = [round(x.mm) for x in (s.left_margin, s.right_margin, s.top_margin, s.bottom_margin)]
        check(got == [25, 15, 20, 20], f'section {i + 1} margins 25/15/20/20 mm, got {got}')

    texts = [p.text.strip() for p in doc.paragraphs]
    for heading in ['ВИСНОВКИ', 'ПЕРЕЛІК ВИКОРИСТАНИХ ДЖЕРЕЛ']:
        check(heading in texts, f'heading «{heading}» present')
    for old in ['ЗАГАЛЬНІ ВИСНОВКИ', 'СПИСОК ВИКОРИСТАНИХ ДЖЕРЕЛ']:
        check(old not in texts, f'old heading «{old}» removed')

    start = next(i for i, p in enumerate(doc.paragraphs) if p.style.name.startswith('Heading') and p.text.strip().startswith('СКОРОЧЕННЯ'))
    indents = {round(p.paragraph_format.first_line_indent.cm, 2) for p in doc.paragraphs[start:]
               if p.paragraph_format.first_line_indent and p.paragraph_format.first_line_indent.cm > 0.5}
    check(indents == {1.26}, f'paragraph indent 1,26 cm, got {sorted(indents)}')

    content_tables = [t for t in doc.tables if len(t.rows) > 1 and len(t.columns) > 2]
    for index, table in enumerate(content_tables):
        sizes = {run.font.size.pt for row in table.rows for cell in row.cells for p in cell.paragraphs
                 for run in p.runs if run.text.strip() and run.font.size}
        check(sizes <= {12.0}, f'table {index + 1}: 12 pt, got {sorted(sizes)}')

    body = doc.element.body
    check(len(body.findall(f'.//{M}oMathPara')) == 17, 'formulas (1.1)–(1.6), (2.1)–(2.11) are Office Math blocks')

    captions = [t for t in texts if re.match(r'^Рисунок \d+\.\d+ – ', t)]
    for chapter in range(1, 5):
        nums = [int(c.split()[1].split('.')[1]) for c in captions if c.split()[1].startswith(f'{chapter}.')]
        check(nums == list(range(1, len(nums) + 1)), f'chapter {chapter} figure numbering consecutive')
    tables = [t for t in texts if re.match(r'^Таблиця \d+\.\d+ – ', t)]
    t4 = [t.split()[1] for t in tables if t.split()[1].startswith('4.')]
    check(t4 == [f'4.{i}' for i in range(1, 13)], f'chapter 4 tables 4.1–4.12, got {t4}')

    # Зміст, оновлений без закладок заголовків, показує «Error! Bookmark not defined.» замість номерів сторінок.
    broken = [t for t in texts if 'Bookmark not defined' in t or 'Закладку не визначено' in t]
    check(not broken, f'table of contents has page numbers, {len(broken)} broken entries')

    print(f'{len(checks)} checks passed')
    for e in errors:
        print('FAIL', e)
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
