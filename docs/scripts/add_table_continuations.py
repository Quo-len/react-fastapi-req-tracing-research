"""
Автоматичні написи «Продовження таблиці X.Y» за ДСТУ 3008:2015.

Розрив таблиці між сторінками залежить від верстки, тому його визначає MS Word (COM).
Скрипт працює ідемпотентно:
  1. зшиває таблиці, розділені попереднім запуском (видаляє абзац «Продовження таблиці …»
     та копію рядка заголовків наступної частини);
  2. для кожної таблиці з підписом «Таблиця X.Y – …» перевіряє, чи закінчується вона на тій самій
     сторінці, де почалася. Якщо ні, додає під рядком заголовків вузький рядок з номерами
     стовпців (1, 2, 3, …), знаходить перший рядок на новій сторінці, розділяє таблицю перед ним,
     вставляє абзац «Продовження таблиці X.Y» і повторює на продовженні лише рядок номерів
     (заголовки на продовженні не повторюються, як того вимагає кафедра).
Якщо таблиця вміщується на одній сторінці, напис не з'являється.

Використання:
    python add_table_continuations.py                 # обробити output/Чорновик.docx
    python add_table_continuations.py --file шлях.docx
"""

import argparse
import os
import re
import sys

THESIS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DOCX = os.path.join(THESIS_DIR, "output", "Чорновик.docx")

CONT_PREFIX = "Продовження таблиці"
CAPTION_RE = re.compile(r"^\s*Таблиця\s+((?:[А-ЯІЇЄҐ]\.)?\d+(?:\.\d+)*)\s*[-–—]")
CONT_RE = re.compile(r"^\s*Продовження таблиці\s+((?:[А-ЯІЇЄҐ]\.)?\d+(?:\.\d+)*)")

WD_PARAGRAPH = 4
WD_COLLAPSE_START = 1
WD_COLLAPSE_END = 0
WD_ACTIVE_END_PAGE = 3
WD_WITHIN_TABLE = 12
WD_ALIGN_RIGHT = 2
WD_FIND_STOP = 0
WD_LINE_SPACE_1PT5 = 1


WD_ALIGN_CENTER = 1
WD_LINE_SPACE_SINGLE = 0
WD_ROW_HEIGHT_AUTO = 0


def _is_number_row_texts(texts):
    return len(texts) >= 2 and texts == [str(i) for i in range(1, len(texts) + 1)]


def _row_texts_xml(tr):
    from docx.oxml.ns import qn
    return [''.join(t.text or '' for t in tc.iter(qn('w:t'))).strip() for tc in tr.findall(qn('w:tc'))]


def _clean(text):
    return text.replace("\r", "").replace("\x07", "").strip()


def _start_page(rng):
    r = rng.Duplicate
    r.Collapse(WD_COLLAPSE_START)
    return r.Information(WD_ACTIVE_END_PAGE)


def _end_page(rng):
    r = rng.Duplicate
    r.Collapse(WD_COLLAPSE_END)
    r.MoveEnd(1, -1)  # wdCharacter: stay inside the table's last cell
    return r.Information(WD_ACTIVE_END_PAGE)


def _para_before(table):
    rng = table.Range.Duplicate
    rng.Collapse(WD_COLLAPSE_START)
    return rng.Previous(WD_PARAGRAPH, 1)


def merge_previous_splits(docx_path):
    """Прибирає результати попереднього запуску на рівні XML, повертаючи цілісні таблиці.

    Шаблон «таблиця → абзац "Продовження таблиці X.Y" → таблиця» замінюється однією таблицею:
    абзац видаляється, у другій частині відкидається повторений рядок заголовків, а решта
    рядків переноситься в першу частину.
    """
    import docx
    from docx.oxml.ns import qn

    document = docx.Document(docx_path)
    body = document.element.body
    merged = 0
    for para in list(body.iterchildren(qn('w:p'))):
        text = ''.join(t.text or '' for t in para.iter(qn('w:t')))
        if not CONT_RE.match(text.strip()):
            continue
        prev_el, next_el = para.getprevious(), para.getnext()
        if prev_el is None or next_el is None or prev_el.tag != qn('w:tbl') or next_el.tag != qn('w:tbl'):
            continue
        rows = next_el.findall(qn('w:tr'))
        for row in rows[1:]:
            prev_el.append(row)
        body.remove(para)
        body.remove(next_el)
        merged += 1

    # Рядок номерів стовпців потрібен лише таблицям, що розриваються; після зшивання його прибираємо,
    # а split_tables додасть його знову, якщо таблиця й далі не вміщується на сторінці.
    for tbl in body.iterchildren(qn('w:tbl')):
        rows = tbl.findall(qn('w:tr'))
        if len(rows) > 2 and _is_number_row_texts(_row_texts_xml(rows[1])):
            tbl.remove(rows[1])
            merged += 1

    # Прапорець «оновити поля під час відкриття» змушує Word показати модальний діалог,
    # який блокує автоматизацію. Знімаємо його на час роботи Word і повертаємо після.
    settings = document.settings.element
    had_update = False
    for el in settings.findall(qn('w:updateFields')):
        settings.remove(el)
        had_update = True
    if merged or had_update:
        document.save(docx_path)
    return merged, had_update


def tighten_number_rows(docx_path):
    """Обнуляє верхнє й нижнє поля клітинок у рядках номерів стовпців.

    Word копіює в новий рядок поля рядка даних (по 4 пт), а властивості Cell.TopPadding через
    COM у збереженому файлі не з'являються, тому поля виправляються безпосередньо в XML.
    """
    import docx
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    document = docx.Document(docx_path)
    changed = 0
    for tbl in document.element.body.iterchildren(qn('w:tbl')):
        for tr in tbl.findall(qn('w:tr'))[:2]:
            if not _is_number_row_texts(_row_texts_xml(tr)):
                continue
            for tc in tr.findall(qn('w:tc')):
                tc_pr = tc.get_or_add_tcPr()
                mar = tc_pr.find(qn('w:tcMar'))
                if mar is None:
                    mar = OxmlElement('w:tcMar')
                    tc_pr.append(mar)
                for side in ('top', 'bottom'):
                    el = mar.find(qn(f'w:{side}'))
                    if el is None:
                        el = OxmlElement(f'w:{side}')
                        mar.append(el)
                    el.set(qn('w:w'), '0')
                    el.set(qn('w:type'), 'dxa')
            changed += 1
    if changed:
        document.save(docx_path)
    return changed


def set_ukrainian_language(docx_path):
    """Word під час оновлення змісту ставить у нього мову ru-UA; повертаємо українську."""
    import docx
    from docx.oxml.ns import qn

    document = docx.Document(docx_path)
    changed = 0
    for root in (document.element.body, document.styles.element):
        for lang in root.iter(qn('w:lang')):
            val = lang.get(qn('w:val'))
            if val is not None and not val.startswith(('uk', 'en')):
                lang.set(qn('w:val'), 'uk-UA')
                changed += 1
    if changed:
        document.save(docx_path)
    return changed


def restore_update_fields(docx_path):
    import docx
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    document = docx.Document(docx_path)
    settings = document.settings.element
    if settings.find(qn('w:updateFields')) is None:
        el = OxmlElement('w:updateFields')
        el.set(qn('w:val'), 'true')
        settings.append(el)
        document.save(docx_path)


def _first_row_on_next_page(table, first_page):
    lo, hi = 2, table.Rows.Count  # row `hi` is known to be on a later page
    while lo < hi:
        mid = (lo + hi) // 2
        if _start_page(table.Rows(mid).Range) > first_page:
            hi = mid
        else:
            lo = mid + 1
    return lo


def _row_texts(table, r):
    row = table.Rows(r)
    return [_clean(row.Cells(c).Range.Text) for c in range(1, row.Cells.Count + 1)]


def _has_number_row(table, r):
    return table.Rows.Count >= r and _is_number_row_texts(_row_texts(table, r))


def _format_number_row(row):
    rng = row.Range
    rng.Font.Name = "Times New Roman"
    rng.Font.Size = 12
    rng.Font.Bold = False
    rng.Font.Italic = False
    pf = rng.ParagraphFormat
    pf.Alignment = WD_ALIGN_CENTER
    pf.LeftIndent = 0
    pf.FirstLineIndent = 0
    pf.SpaceBefore = 0
    pf.SpaceAfter = 0
    pf.LineSpacingRule = WD_LINE_SPACE_SINGLE
    row.HeightRule = WD_ROW_HEIGHT_AUTO
    row.HeadingFormat = False
    # Рядок номерів максимально вузький: без верхнього й нижнього полів клітинок
    # (рядок даних, з якого Word копіює формат, має поля по 4 пт).
    for c in range(1, row.Cells.Count + 1):
        row.Cells(c).TopPadding = 0
        row.Cells(c).BottomPadding = 0


def _insert_number_row(table):
    """Вставляє під рядком заголовків рядок з номерами стовпців 1, 2, 3, …."""
    n_cols = table.Rows(1).Cells.Count
    table.Rows.Add(table.Rows(2))
    if table.Rows(2).Cells.Count != n_cols:
        # Наступний рядок був заголовком групи, об'єднаним на всю ширину.
        table.Cell(2, 1).Split(1, n_cols)
        for c in range(1, n_cols + 1):
            table.Cell(2, c).Width = table.Cell(1, c).Width
    for c in range(1, n_cols + 1):
        cell = table.Cell(2, c)
        cell.Range.Text = str(c)
        cell.VerticalAlignment = 1  # wdCellAlignVerticalCenter
    _format_number_row(table.Rows(2))


def split_tables(doc):
    added = 0
    idx = 1
    while idx <= doc.Tables.Count:
        table = doc.Tables(idx)
        prev = _para_before(table)
        prev_text = _clean(prev.Text) if prev is not None else ""
        m = CAPTION_RE.match(prev_text) or CONT_RE.match(prev_text)
        if not m or table.Rows.Count < 3:
            idx += 1
            continue
        is_first_part = bool(CAPTION_RE.match(prev_text))
        # У першій частині рядок номерів іде після заголовків, у продовженні він перший.
        num_row = 2 if is_first_part else 1
        has_num = _has_number_row(table, num_row)
        head_rows = num_row if has_num else num_row - 1
        first_page = _start_page(table.Rows(1).Range)
        if _start_page(table.Rows(table.Rows.Count).Range) == first_page:
            idx += 1
            continue
        split_row = _first_row_on_next_page(table, first_page)
        if split_row <= head_rows + 1:
            # На сторінці лише заголовки: не розділяємо, Word перенесе їх сам.
            idx += 1
            continue
        n_cols_head = table.Rows(1).Cells.Count
        # Рядки-заголовки груп (об'єднані на всю ширину) не є рядками даних.
        data_on_first = sum(1 for r in range(head_rows + 1, split_row) if table.Rows(r).Cells.Count == n_cols_head)
        if data_on_first <= 1 and is_first_part and not prev.ParagraphFormat.PageBreakBefore:
            # На першій сторінці лишився б один рядок даних: переносимо всю таблицю з підписом.
            prev.ParagraphFormat.PageBreakBefore = True
            doc.Repaginate()
            continue
        if is_first_part and not has_num:
            # Рядок номерів займає місце, тому після вставки місце розриву визначаємо заново.
            _insert_number_row(table)
            doc.Repaginate()
            continue
        force_break = False
        if split_row == table.Rows.Count and split_row >= 5:
            # На наступну сторінку перейшов би один рядок: переносимо разом із ним попередній.
            split_row -= 1
            force_break = True

        number = m.group(1)
        new_table = table.Split(split_row)

        # Split вставляє порожній абзац між частинами; текст пишемо перед його знаком абзацу,
        # інакше заміна разом зі знаком абзацу зливає напис із першою клітинкою таблиці.
        cont = _para_before(new_table)
        inner = cont.Duplicate
        inner.MoveEnd(1, -1)
        inner.Text = f"{CONT_PREFIX} {number}"
        cont = _para_before(new_table)
        pf = cont.ParagraphFormat
        pf.Alignment = WD_ALIGN_RIGHT
        pf.LeftIndent = 0
        pf.RightIndent = 0
        pf.FirstLineIndent = 0
        pf.SpaceBefore = 0
        pf.SpaceAfter = 0
        pf.LineSpacingRule = WD_LINE_SPACE_1PT5
        pf.KeepWithNext = True
        # Продовження завжди починається з нової сторінки: інакше напис і вузький рядок номерів
        # можуть уміститися внизу попередньої сторінки, куди не вліз високий рядок даних.
        pf.PageBreakBefore = True
        cont.Font.Name = "Times New Roman"
        cont.Font.Size = 14
        cont.Font.Bold = False
        cont.Font.Italic = False

        # Продовження починається не з повтору заголовків, а з рядка номерів стовпців.
        n_cols = table.Rows(num_row).Cells.Count
        new_table.Rows.Add(new_table.Rows(1))
        if new_table.Rows(1).Cells.Count != n_cols:
            # Продовження починається з рядка-заголовка групи, об'єднаного на всю ширину:
            # нова копія теж об'єднана, тому ділимо її на стовпці.
            new_table.Cell(1, 1).Split(1, n_cols)
            for c in range(1, n_cols + 1):
                new_table.Cell(1, c).Width = table.Cell(num_row, c).Width
        for c in range(1, n_cols + 1):
            dst_cell = new_table.Cell(1, c)
            dst_cell.Range.Text = str(c)
            dst_cell.VerticalAlignment = 1
            dst_cell.Range.Shading.BackgroundPatternColor = table.Cell(num_row, c).Range.Shading.BackgroundPatternColor
        _format_number_row(new_table.Rows(1))
        added += 1
        idx += 1  # перевірити продовження: воно теж може не вміститися на сторінці
    return added


def process(docx_path, passes=2):
    """Зшиває попередні розриви й розставляє нові.

    Файл, збережений python-docx, Word верстає трохи інакше, ніж уже збережений самим Word,
    тому другий прохід уточнює розриви за остаточною версткою.
    """
    folder, name = os.path.split(os.path.abspath(docx_path))
    owner_file = os.path.join(folder, "~$" + name[2:])
    if os.path.exists(owner_file):
        # Інакше Word покаже діалог «файл використовується» і автоматизація зависне.
        raise RuntimeError(f"файл відкритий у Word (є {os.path.basename(owner_file)}); закрийте його і повторіть")

    # Word працює з тимчасовою копією під унікальною назвою: так на результат не впливають
    # його попередження, прив'язані до шляху файлу (наприклад, «файл спричинив серйозну
    # помилку минулого разу»), які блокують автоматизацію модальним вікном.
    import shutil
    import tempfile

    fd, work_path = tempfile.mkstemp(prefix="thesis_", suffix=".docx")
    os.close(fd)
    shutil.copyfile(docx_path, work_path)
    merged = added = 0
    restore = False
    try:
        for i in range(passes):
            m, added, had_update = _process_once(work_path)
            restore = restore or had_update
            if i == 0:
                merged = m
        tighten_number_rows(work_path)
        set_ukrainian_language(work_path)
        if restore:
            restore_update_fields(work_path)
        shutil.copyfile(work_path, docx_path)
    finally:
        try:
            os.remove(work_path)
        except OSError:
            pass
    return merged, added


def _process_once(docx_path):
    import pythoncom
    import win32com.client  # pywin32

    merged, had_update = merge_previous_splits(docx_path)

    pythoncom.CoInitialize()
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    doc = None
    try:
        doc = word.Documents.Open(FileName=os.path.abspath(docx_path), ConfirmConversions=False,
                                  ReadOnly=False, AddToRecentFiles=False, Visible=False)
        # Довжина змісту впливає на верстку, тому спершу оновлюємо його так само,
        # як це зробить Word під час відкриття файлу користувачем.
        for i in range(1, doc.TablesOfContents.Count + 1):
            doc.TablesOfContents(i).Update()
        doc.Repaginate()
        added = split_tables(doc)
        doc.Save()
        return merged, added, had_update
    finally:
        if doc is not None:
            doc.Close(SaveChanges=False)
        word.Quit()
        pythoncom.CoUninitialize()


def main():
    parser = argparse.ArgumentParser(description="Написи «Продовження таблиці» для таблиць, що переходять на наступну сторінку")
    parser.add_argument("--file", default=DEFAULT_DOCX)
    args = parser.parse_args()
    merged, added = process(args.file)
    print(f"[Продовження таблиць] Знято попередніх розривів: {merged}; додано написів: {added}")


if __name__ == "__main__":
    sys.exit(main())
