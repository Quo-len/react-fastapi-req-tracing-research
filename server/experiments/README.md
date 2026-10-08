# Відтворення дослідження для розділу 4

Запуск із кореня репозиторію у PowerShell:

```powershell
& server/venv/Scripts/python.exe -m pip install -r server/requirements.txt matplotlib
& server/venv/Scripts/python.exe server/experiments/run_all.py
& server/venv/Scripts/python.exe server/experiments/verify_audit.py
```

Потрібна локально кешована модель `paraphrase-multilingual-MiniLM-L12-v2`.
Протокол за замовчуванням працює без мережі. Склад середовища фактично
виконаного запуску наведено в `results/audit/measurements.json`.

`run_all.py` послідовно викликає `research_audit.py` та `render_audit.py`.
Протокол не пише до робочої бази та не змінює досліджувані алгоритми.
Обидва режими підготовки полів виконуються явно; колишній перемикач `--raw`
більше не потрібен. Скрипт не генерує наперед визначеного висновку про
підтвердження гіпотези.

Основні артефакти:

- `results/audit/measurements.json`: первинні метрики, матриці помилок,
  сітка параметрів, часові повтори, версії та SHA-256 джерел.
- `results/audit/factor_grid.csv`: усі 612 конфігурацій α–τ.
- `results/EXPERIMENT_RESULTS.md`: таблиці, сформовані лише з вимірювань.
- `docs/masters-thesis/figures/4-*.png` і `.svg`: рисунки для записки.
- `results/backend-tests/results.xml`: результат наявних 9 тестів API.
- `results/audit/protocol-tests.log`: окремі тести розрахунку метрик.
- `results/audit/verification.json`: перевірка арифметики, відповідності
  таблиць розділу первинним даним і дослівних 12-слівних збігів із локальними
  прикладами четвертих розділів та курсовими матеріалами.

Тести метрик виконуються з каталогу `server`:

```powershell
& venv/Scripts/python.exe -m unittest experiments.test_audit_metrics -v
```

Наявні тести API створюють `test.db` у поточному каталозі. Для їх повторного
запуску слід використати окремий робочий каталог, наприклад
`server/experiments/results/backend-tests`, і передати абсолютні шляхи
до інтерпретатора, `server/tests` та `server/pytest.ini`.

Лише рисунки й звіт можна оновити командою
`server/venv/Scripts/python.exe server/experiments/render_audit.py`.
Для повторення часової серії є параметр `run_all.py --timing-only`;
попередні часові вимірювання зберігаються в JSON. Під час підготовки
поточного розділу час повторно виміряно після завершення встановлення
бібліотеки побудови графіків, щоб не змішувати ці навантаження.

Текст розділу не переписується автоматично після нового вимірювання.
`verify_audit.py` виявить розбіжність таблиць, якщо новий запуск змінив дані.
Тоді таблиці та їх інтерпретацію потрібно оновити разом. Локальна перевірка
текстових збігів не замінює університетську перевірку академічної доброчесності.
