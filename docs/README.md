# Thesis documentation

This folder holds the master's thesis (explanatory note) and the defence presentation for the requirements tracing environment. The text is written in Markdown. Scripts build the Word document `output/Чорновик.docx` and the PowerPoint decks from it, so all edits go into Markdown, not into Word.

## Layout

| Path | Contents |
| --- | --- |
| `input/` | Thesis text in Markdown, one file per part: `abbreviations`, `intro`, `part-1` … `part-4`, `summary`, `references`, `appendices` |
| `diagrams/` | UML and model diagrams: `.drawio` sources and the rendered `.png` files |
| `figures/` | Chapter 4 charts, generated from the experiment snapshot (do not edit by hand) |
| `scripts/` | The build pipeline (see below) |
| `presentation/` | Defence deck generator (Node.js + `pptxgenjs`) |
| `output/` | Generated Word document, its backup, presentations; `output/read/` has the talk text and defence notes |
| `notes/` | Working notes, e.g. a chapter 4 cheat sheet |
| `validation/` | Department guidelines, study programme, academic integrity rules, review notes |
| `articles/` | Conference papers and abstracts built from the thesis; each folder has its own scripts |
| `RULES.md` | Writing rules for the thesis text (terminology, lists, formulas, style); read before editing `input/` |
| `justfile` | Entry point for all recipes |

## Prerequisites

- Windows with Microsoft Word and PowerPoint (COM automation is used for table continuations and slide previews).
- The project virtual environment `server/venv` (`python-docx`, `lxml`, `latex2mathml`, `matplotlib`).
- `pywin32` in some Python interpreter: the sync script looks for it in the venv first, then in the system `python`.
- Chrome or Edge (renders `.drawio` diagrams to PNG).
- Node.js for the presentation: run `npm install` once in `presentation/`.
- [`just`](https://github.com/casey/just) to run the recipes.

Run `just` in `docs/` or any subfolder to list the recipes.

## Pipeline

```
server/experiments/results/final/measurements.json   (frozen experiment snapshot)
        │
        ├── render_audit.py ──► tables.json, key_numbers.json ──► pasted verbatim into input/part-4.md
        ├── generate_charts.py ──► figures/*.png
        └── presentation/common/data.js ──► numbers on slides

diagrams/*.drawio ── render_drawio_to_png.py ──► diagrams/*.png

input/*.md + diagrams/ + figures/ ── sync_to_docx.py ──► output/Чорновик.docx
                                                   └── add_table_continuations.py (via Word)
output/Чорновик.docx ── verify_thesis.py (layout checks)
input/*.md + snapshot ── verify_audit.py (number checks)
```

### 1. Experiment snapshot

All result numbers come from one frozen snapshot in `server/experiments/results/final/`:

- `measurements.json`: raw measurements, parameters, environment, SHA-256 of the data and the core code;
- `tables.json`: result tables already in the thesis format (decimal comma, separate «Набір» and «Режим» columns);
- `key_numbers.json`: key metrics used in the conclusions and on the slides;
- `EXPERIMENT_RESULTS.md`, `factor_grid.csv`: summaries for reading.

Quality metrics are deterministic. Timing repeats (100 per size and method) vary slightly between runs. A `FROZEN` file in the folder stops the snapshot from being overwritten.

```powershell
# From the repository root: render tables, export the research snapshot, build charts, verify
server/venv/Scripts/python.exe server/experiments/run_all.py
```

Do not re-measure unless the core code or the data changed. If they did, run `run_all.py --force` (or `research_audit.py --timings-only` for the runtime series only), create `FROZEN` again, then update the thesis text and the slides from the new snapshot.

### 2. Diagrams and charts

```powershell
just diagrams   # .drawio → .png in diagrams/ (headless Chrome/Edge)
just charts     # figures/4-*.png from measurements.json
```

Edit diagrams in draw.io, save the `.drawio` file and run `just diagrams`. Charts are never edited by hand: change `scripts/generate_charts.py` or the snapshot instead.

### 3. Markdown → Word

```powershell
just sync       # all parts
just sync 4     # one part: abbreviations, intro, 1–4, summary, references, appendices
```

`scripts/sync_to_docx.py`:

1. copies the current document to `output/Чорновик.backup.docx` (skipped if the backup is open in Word);
2. for each part, finds its block in the document between two headings (for example `РОЗДІЛ 3` … `РОЗДІЛ 4`) and replaces it with content built from the Markdown file; the title page and everything outside these blocks are kept;
3. applies the department layout (DSTU 3008:2015): Times New Roman 14, 1.5 spacing, 1.26 cm indent, margins 25/15/20/20 mm, Ukrainian proofing language;
4. saves the document; if it is open in Word, saves `Чорновик_оновлений.docx` instead;
5. runs `add_table_continuations.py` in a separate process: Word lays out the document, and every table that crosses a page gets a column-number row and a «Продовження таблиці X.Y» caption. The script is idempotent.

Close `Чорновик.docx` in Word before syncing. Word refreshes the table of contents and other fields when the document is next opened.

#### Markdown conventions

- Headings: `#` for chapter titles, `##`/`###` for subsections, written exactly as they must appear in the document.
- Tables: a caption line `Таблиця 4.1 – …` followed by a standard pipe table. Column widths for specific tables are fixed in `scripts/table_widths.json` (key: table number); other tables get widths from their content.
- Figures: `![caption](../diagrams/Name.png)` or a `figures/` path, followed by `Рисунок X.Y – …`. Sizes chosen by hand in Word are stored in `scripts/figure_sizes.json`.
- Formulas: LaTeX in `$…$` (inline) or `$$…$$` (display). They become editable Word equations through `MML2OMML.XSL`; a formula that cannot be converted stops the sync instead of being flattened.
- Citations `[12]` link to the bookmarks of the reference list.
- HTML comments `<!-- … -->` are skipped.
- Use a decimal comma in numbers and the en dash `–` in captions; see `RULES.md` for the rest.

### 4. Checks

```powershell
just check-thesis                                          # Word layout
server/venv/Scripts/python.exe server/experiments/verify_audit.py   # numbers (from the repo root)
server/venv/Scripts/python.exe docs/scripts/test_word_equations.py  # equation converter tests
```

- `verify_thesis.py` checks the generated document: margins, paragraph indent, required headings, 12 pt table text, Office Math formulas, consecutive figure and table numbering, and page numbers in the table of contents.
- `verify_audit.py` checks that every generated table appears verbatim in `part-4.md`, that the figures are newer than the snapshot, that the data and code hashes still match, that chapters use a decimal comma, and that every result number in the introduction and conclusions exists in the snapshot.

### 5. Presentation

```powershell
just presentation
```

`presentation/build.js` builds two decks:

- `output/Презентація.pptx`: the main deck for the talk;
- `output/Презентація_розширена.pptx` (`--full`): the same deck plus UML diagram slides for questions.

Structure:

- `common/theme.js`: palette and fonts;
- `common/deck.js`: layouts, helpers, icons;
- `common/data.js`: reads `key_numbers.json`, so slide numbers always match the thesis;
- `slides/01-intro.js` … `05-conclusions.js`: slides grouped by section of the talk; the order is set in `SLIDES` in `build.js`.

`postprocess.py` then adds animations (shapes named `a_NN_…` appear in step `NN`), fade transitions and theme colours, and fixes timestamps so the same input always gives the same file. To preview slides as PNG:

```powershell
powershell -File presentation/render.ps1 -Deck "<full path>\Презентація.pptx" -OutDir "<folder>"
```

## Typical workflows

**Text edit.** Edit `input/*.md` → `just sync <part>` → `just check-thesis` → open the document in Word to update the table of contents.

**Supervisor's corrections in a .docx.** Compare the reviewed file with yours in Word (Review → Compare), carry each change into the matching Markdown file, then sync. Do not edit `Чорновик.docx` directly: the next sync overwrites the changed part.

**New or changed diagram.** Edit the `.drawio` file → `just diagrams` → `just sync <part>`. If the size looks wrong, adjust it in Word and record it in `scripts/figure_sizes.json`.

**Experiment numbers.** Never type result numbers by hand. Take them from `tables.json` / `key_numbers.json`, then run `verify_audit.py`.

**Before sending the document.** `just sync` → `just check-thesis` → `verify_audit.py` → `just presentation` if any numbers changed → open in Word, update fields, export to PDF.

## Troubleshooting

- *«Продовження таблиці» captions are not updated*: Word or `pywin32` is missing, or Word is busy with a dialog. Close Word and run `python docs/scripts/add_table_continuations.py`.
- *The result went to `Чорновик_оновлений.docx`*: the document was open in Word. Close it and sync again.
- *A part disappeared or got duplicated*: a heading that delimits the part was renamed in Markdown or in Word. Restore it from `Чорновик.backup.docx` and check `PART_MAPPING` in `sync_to_docx.py`.
- *The table of contents shows «Error! Bookmark not defined.»*: several parts were synced one after another with `just sync <part>`, and Word updated the contents between the runs. Run `just sync` once for all parts.
- *`verify_audit.py` fails on hashes*: the core code or data changed after the snapshot. Revert the change, or re-measure deliberately (see step 1).
