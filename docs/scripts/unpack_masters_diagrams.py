import os
import sys
import xml.etree.ElementTree as ET
import subprocess

THESIS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIAGRAMS_DIR = os.path.join(THESIS_DIR, "diagrams")
SCRIPTS_DIR = os.path.join(THESIS_DIR, "scripts")

# Mapping of page IDs / keywords / page indices to exact target filenames
PAGE_MAPPINGS = [
    {
        "filename": "Use-case-діаграма.drawio",
        "ids": ["usecase-diagram", "usecase", "use-case"],
        "names": ["use case", "прецедент", "юскейс", "використання"],
    },
    {
        "filename": "ER-діаграма-бази-даних.drawio",
        "ids": ["er-diagram", "er"],
        "names": ["бази даних", "база даних", "реалізація бази даних", "er"],
    },
    {
        "filename": "Структурна-схема.drawio",
        "ids": ["struct-diagram", "struct", "architecture"],
        "names": ["структурна схема", "структурна", "архітектура"],
    },
    {
        "filename": "Діаграма-пакетів.drawio",
        "ids": ["package-diagram", "package", "packages"],
        "names": ["діаграма пакетів", "пакетів", "пакети"],
    },
    {
        "filename": "Діаграма-послідовності-завантаження-та-структурування-вимог.drawio",
        "ids": ["seq-diagram", "sequence", "seq"],
        "names": ["послідовності", "послідовність"],
    },
    {
        "filename": "Діаграма-діяльності-структурування-вимог.drawio",
        "ids": ["act-struct", "struct-act"],
        "names": ["структурування вимог", "структурування"],
    },
    {
        "filename": "Діаграма-діяльності-гібридного-трасування.drawio",
        "ids": ["act-hybrid", "hybrid-act"],
        "names": ["гібридного трасування", "гібридне трасування", "гібрид"],
    },
    {
        "filename": "Діаграма-діяльності-моделювання-впливу-змін.drawio",
        "ids": ["act-impact", "impact-act"],
        "names": ["моделювання впливу", "вплив", "впливу", "guardlink"],
    },
    {
        "filename": "Діаграма-діяльності-панелі-налаштувань.drawio",
        "ids": ["act-settings", "settings-act"],
        "names": ["панелі налаштувань", "налаштувань", "налаштування"],
    },
    {
        "filename": "Діаграма-діяльності-інтерактивного-аналізу-та-статистики.drawio",
        "ids": ["act-stats", "stats-act"],
        "names": ["інтерактивного аналізу", "статистики", "аналізу та статистики", "метрики"],
    },
    {
        "filename": "Діаграма-діяльності-процесу-трасування.drawio",
        "ids": ["act-process", "process-act"],
        "names": ["процесу трасування", "процес трасування", "процес"],
    },
    {
        "filename": "Діаграма-ORM-моделей-бази-даних.drawio",
        "ids": ["orm-diagram", "orm"],
        "names": ["orm", "моделей бази даних", "orm-моделей"],
    },
    {
        "filename": "Модель-обробки-AOC.drawio",
        "ids": ["aoc-model"],
        "names": ["модель обробки aoc"],
    },
    {
        "filename": "Модель-гібридного-трасування.drawio",
        "ids": ["hybrid-model"],
        "names": ["модель гібридного трасування"],
    },
    {
        "filename": "Модель-оцінки-впливу.drawio",
        "ids": ["impact-model"],
        "names": ["модель оцінки впливу"],
    },
    {
        "filename": "Концептуальна-модель-дослідження.drawio",
        "ids": ["research-model", "research"],
        "names": ["концептуальна модель", "модель дослідження"],
    },
    {
        "filename": "Макет-сторінки-вимог.drawio",
        "ids": ["mockup-data"],
        "names": ["макет сторінки вимог"],
    },
    {
        "filename": "Макет-сторінки-трасування.drawio",
        "ids": ["mockup-lab"],
        "names": ["макет сторінки трасування"],
    },
    {
        "filename": "Макет-сторінки-змін-вимог.drawio",
        "ids": ["mockup-impact"],
        "names": ["макет сторінки змін"],
    },
    {
        "filename": "Схема-навігації.drawio",
        "ids": ["navigation"],
        "names": ["схема навігації"],
    },
    {
        "filename": "Макет-робочого-простору-проєкту.drawio",
        "ids": ["mockup-projects"],
        "names": ["макет робочого простору"],
    },
]

ORDERED_FILENAMES = [m["filename"] for m in PAGE_MAPPINGS]

def find_source_file():
    candidates = [
        os.path.join(THESIS_DIR, "Masters-diagrams.drawio"),
        os.path.join(DIAGRAMS_DIR, "Masters-diagrams.drawio"),
        os.path.join(THESIS_DIR, "masters-diagrams.drawio"),
        os.path.join(DIAGRAMS_DIR, "masters-diagrams.drawio"),
        os.path.join(DIAGRAMS_DIR, "дипломка-всі-діаграми.drawio"),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None

def match_diagram_to_filename(idx, diag_id, diag_name, used_filenames):
    diag_id_lower = (diag_id or "").lower()
    diag_name_lower = (diag_name or "").lower()

    # 1. Match by ID
    for m in PAGE_MAPPINGS:
        fn = m["filename"]
        if fn in used_filenames:
            continue
        for id_candidate in m["ids"]:
            if id_candidate == diag_id_lower or id_candidate in diag_id_lower:
                return fn

    # 2. Match by Name
    for m in PAGE_MAPPINGS:
        fn = m["filename"]
        if fn in used_filenames:
            continue
        for name_candidate in m["names"]:
            if name_candidate in diag_name_lower:
                return fn

    # Без збігу за id або назвою сторінку не прив'язуємо до файлу за порядковим номером:
    # після додавання нових сторінок номери зсуваються, і така прив'язка перезаписувала
    # чужий рисунок. Сторінка без відповідності зберігається в окремий новий файл.
    return None

def unpack_drawio(src_path, auto_render=True, auto_sync=False):
    print(f"[Імпорт] Зчитування багатосторінкового файлу: {src_path}")
    tree = ET.parse(src_path)
    root = tree.getroot()

    # In drawio XML: root is <mxfile> containing multiple <diagram> tags
    diagrams = root.findall("diagram")
    if not diagrams:
        raise ValueError(f"Файл {src_path} не містить сторінок <diagram>!")

    print(f"[Знайдено сторінок]: {len(diagrams)}")

    used_filenames = set()
    unpacked_files = []

    for idx, diag in enumerate(diagrams):
        diag_id = diag.get("id", "")
        diag_name = diag.get("name", "")

        matched_fn = match_diagram_to_filename(idx, diag_id, diag_name, used_filenames)
        if not matched_fn:
            matched_fn = f"Діаграма-{idx+1}-{diag_id or 'page'}.drawio"
            print(f"  [УВАГА] Сторінку '{diag_name}' (id: '{diag_id}') не зареєстровано в PAGE_MAPPINGS; "
                  f"її збережено в новий файл {matched_fn}. Додайте її до PAGE_MAPPINGS і render_drawio_to_png.py.")

        used_filenames.add(matched_fn)
        target_path = os.path.join(DIAGRAMS_DIR, matched_fn)

        # Create a single-page drawio XML
        single_mxfile = ET.Element("mxfile", {
            "host": "app.diagrams.net",
            "modified": "2026-11-23T12:00:00.000Z",
            "agent": "Antigravity",
            "version": "24.0.0",
            "type": "device"
        })
        single_mxfile.append(diag)

        xml_str = ET.tostring(single_mxfile, encoding="utf-8").decode("utf-8")
        with open(target_path, "w", encoding="utf-8") as f:
            f.write(xml_str)

        print(f"  [{idx+1}/{len(diagrams)}] Сторінка '{diag_name}' (id: '{diag_id}') -> {matched_fn}")
        unpacked_files.append(target_path)

    # Also keep/update 'дипломка-всі-діаграми.drawio' copy in diagrams dir
    consolidated_path = os.path.join(DIAGRAMS_DIR, "дипломка-всі-діаграми.drawio")
    if os.path.abspath(src_path) != os.path.abspath(consolidated_path):
        import shutil
        shutil.copyfile(src_path, consolidated_path)
        print(f"[Оновлено] Скопійовано у {consolidated_path}")

    print(f"\n[Успішно розбито]: оновлено {len(unpacked_files)} файлів у {DIAGRAMS_DIR}")

    if auto_render:
        render_script = os.path.join(SCRIPTS_DIR, "render_drawio_to_png.py")
        if os.path.exists(render_script):
            print("\n[Авто-рендеринг] Запуск render_drawio_to_png.py для експорту PNG...")
            subprocess.run([sys.executable, render_script], check=True)

    if auto_sync:
        sync_script = os.path.join(SCRIPTS_DIR, "sync_to_docx.py")
        if os.path.exists(sync_script):
            print("\n[Синхронізація Word] Оновлення Розділу 3 у output/Чорновик.docx...")
            subprocess.run([sys.executable, sync_script, "--part", "3"], check=True)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Розбиття багатосторінкового Masters-diagrams.drawio на окремі діаграми")
    parser.add_argument("--file", "-f", help="Шлях до файлу Masters-diagrams.drawio (за замовчуванням шукає автоматично)")
    parser.add_argument("--no-render", action="store_true", help="Не експортувати PNG автоматично")
    parser.add_argument("--sync-docx", action="store_true", help="Автоматично оновити рисунки у Чорновик.docx")

    args = parser.parse_args()

    source = args.file if args.file else find_source_file()
    if not source:
        print("[ПОМИЛКА] Файл Masters-diagrams.drawio не знайдено!")
        print("Покладіть файл Masters-diagrams.drawio у docs/ або docs/diagrams/")
        sys.exit(1)

    unpack_drawio(source, auto_render=not args.no_render, auto_sync=args.sync_docx)
