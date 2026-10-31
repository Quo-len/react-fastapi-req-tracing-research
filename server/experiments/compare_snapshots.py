"""Порівняння двох знімків вимірювань: повторного запуску і замороженого знімка записки.

    server/venv/Scripts/python.exe server/experiments/compare_snapshots.py results/demo results/final

Таблиці якості (P, R, F1, FDR, IR, SSR, абляція, бутстреп) мають збігатися дослівно, бо
обчислення детерміновані. Таблиця часу виконання залежить від обладнання й завантаження
комп’ютера, тому для неї показуються обидва варіанти без вимоги збігу.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TIMING = "timings"


def load(path):
    p = Path(path)
    if not p.is_absolute():
        p = HERE / p
    return json.loads((p / "tables.json").read_text(encoding="utf-8")), p


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    (new, new_dir), (ref, ref_dir) = load(sys.argv[1]), load(sys.argv[2])
    print(f"Повторний запуск: {new_dir}\nЗнімок записки:   {ref_dir}\n")
    differ = []
    for name in ref:
        if name == TIMING:
            continue
        same = new.get(name) == ref[name]
        print(f"  {'збігається' if same else 'ВІДРІЗНЯЄТЬСЯ':14} {name}")
        if not same:
            differ.append(name)
    print(
        f"\nЧас виконання (залежить від комп’ютера):\n\n-- повторний запуск --\n{new.get(TIMING, '')}\n"
        f"-- знімок записки --\n{ref.get(TIMING, '')}"
    )
    if differ:
        sys.exit(f"\nВідрізняються таблиці: {', '.join(differ)}")
    print(
        f"\nУсі {len(ref) - 1} таблиць якості збігаються зі знімком, на якому побудовано розділ 4."
    )


if __name__ == "__main__":
    main()
