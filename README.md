# Стенд трасування вимог

Однокористувацький дослідницький вебзастосунок магістерської роботи: порівняння TF-IDF, SBERT, AOC, RAE та гібридного методу; аналіз впливу змін вимог. Реєстрація та облікові записи відсутні.

## Розділи інтерфейсу

| Маршрут | Призначення |
| --- | --- |
| `/lab` | Матриця, граф зв’язків і метрики трасування |
| `/data` | Перегляд та редагування вимог |
| `/sweep` | Пошук параметрів α і τ, теплова карта та чутливість F1 |
| `/transfer` | Перенесення порогів M-auto → Eng-auto / Rent-auto |
| `/impact` | Сценарії додавання й модифікації, власна вимога, IR та SSR |
| `/benchmark` | Час ядра для 20–300 вимог, середнє та SD |
| `/runs` | Журнал, фільтри, деталі, видалення й CSV |

Пошук використовує активні dataset/mode з URL. Перенесення та швидкодія мають власні фіксовані протоколи. Результати надходять від API, а не копіюються з тексту записки. Фонові задачі зберігаються у пам’яті сервера; після його перезапуску вони недоступні. Результати `/lab/run` зберігаються в БД і доступні в журналі.

## Локальний запуск

Потрібні Node.js 22.12+, Python із залежностями `server/requirements.txt` та SQLite або PostgreSQL. Для PostgreSQL можна використати `docker compose up -d`.

Із директорії `server`:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Налаштуйте DATABASE_URL у .env
uvicorn main:app --reload
```

Модель SentenceTransformers завантажується при першому використанні; для роботи без мережі вона має бути в локальному кеші.

В іншому терміналі, з `client`:

```powershell
npm ci
npm run dev
```

Інтерфейс: http://localhost:5173. API: http://localhost:8000/docs. Vite проксі очікує API на порту 8000; HTML-навігація обробляється SPA. Для окремого розгортання налаштуйте `VITE_API_BASE`; конфігурації — `render.yaml` та `docker-compose.yaml`.

## Відтворення експериментів

Усі експерименти розділу 4 записки запускаються звичайними Python-скриптами з каталогу `server/experiments/`; для зручності їх зібрано в команди [just](https://github.com/casey/just) у файлі `justfile` у корені репозиторію.

1. Встановіть just: `winget install Casey.Just` (Windows) або `brew install just` (macOS).
2. Підготуйте середовище (один раз): `just setup`. Модель SBERT `paraphrase-multilingual-MiniLM-L12-v2` завантажується при першому запуску й надалі береться з локального кешу.
3. Відтворіть експерименти: `just reproduce`.

`just reproduce` виконує дві дії:

- `just experiments` – заново обчислює всі вимірювання (набори S, M, Rent, Eng, перебір порогів, бутстреп, перенесення порогів, абляцію, аналіз впливу змін, час обчислень) і записує їх у `server/experiments/results/demo/`. Триває кілька хвилин;
- `just compare` – порівнює отримані таблиці зі знімком `server/experiments/results/final/`, на якому побудовано розділ 4. Таблиці якості мають збігатися повністю, оскільки обчислення детерміновані; час виконання залежить від комп’ютера й виводиться поруч для порівняння.

Знімок `results/final/` позначено файлом `FROZEN` і повторним запуском не перезаписується.

### Розташування файлів

**Вхідні дані** – `server/experiments/data/`:

| Файл | Вміст | Де використовується |
| --- | --- | --- |
| `dataset_s.json`, `dataset_m.json`, `dataset_rent.json` | тексти вимог, компоненти, підготовлені поля AOC / RAE та еталонні пари | S-prepared, M-prepared, Rent-prepared |
| `raw/requirements_m.txt`, `raw/requirements_rent.txt` | вихідні тексти специфікацій, згруповані за розділами; поля вилучає екстрактор | M-auto, Rent-auto |
| `ground_truth/ground_truth_m.json`, `ground_truth_rent.json` | еталонні пари для режиму auto | M-auto, Rent-auto |
| `dataset_eng.json` | англомовний набір без підготовлених полів, з еталонними парами | Eng-auto |
| `dataset_l.json` | набір до 300 вимог без еталона | час обчислень |
| `new_requirement.json`, `modified_requirement.json` | сценарії змін (нова вимога REQ-NEW-01 і нова редакція REQ-S-13) з еталонними залежностями | аналіз впливу змін |

Вміст `raw/` і `ground_truth/` згенеровано з `dataset_*.json` скриптом `split_raw_data.py`: ті самі тексти без підготовлених полів, щоб режим auto отримував лише текст і розділи специфікації. Файли `raw/requirements_s.txt`, `raw/new_requirement.txt`, `ground_truth/ground_truth_s.json` і `ground_truth/ground_truth_impact.json` у вимірюваннях не читаються.

**Обчислювальне ядро** – `server/logic/` (той самий код використовує вебзастосунок):

- `structuring.py` – правиловий екстрактор полів AOC і RAE;
- `core_tracing.py` – TF-IDF, SBERT, структурні оцінки AOC / RAE, компонентне послаблення, гібридна оцінка та оцінка впливу змін;
- `tracing.py` – завантаження моделі SBERT і адаптер ядра для API.

**Код експериментів** – `server/experiments/`:

| Файл | Призначення |
| --- | --- |
| `datasets.py` | завантаження наборів, сценаріїв змін і еталона |
| `engine.py` | запуск методів трасування на наборі та обчислення метрик |
| `research_audit.py` | усі експерименти розділу 4: перебір порогів, бутстреп, перенесення порогів, абляція, аналіз впливу змін, час обчислень; результат – `measurements.json` з SHA-256 вхідних даних і коду |
| `render_audit.py` | таблиці розділу 4 з `measurements.json` |
| `compare_snapshots.py` | порівняння повторного запуску зі знімком записки |
| `verify_audit.py` | перевірка записки щодо знімка |
| `test_audit_metrics.py` | модульні тести метрик |

**Вихідні результати** – `server/experiments/results/`:

| Каталог / файл | Вміст |
| --- | --- |
| `final/measurements.json` | первинні вимірювання, на яких побудовано розділ 4 (заморожений знімок) |
| `final/tables.json`, `final/EXPERIMENT_RESULTS.md` | таблиці розділу 4 у форматі записки |
| `final/key_numbers.json`, `final/factor_grid.csv` | ключові числа висновків і дані поверхні F1(α, τ) |
| `demo/` | результати повторного запуску `just experiments` (не зберігаються в git) |

Рисунки 4.1–4.3 будує `docs/masters-thesis/scripts/generate_charts.py` з того самого `final/measurements.json`.

Інші команди (повний перелік – `just`):

| Команда | Дія |
| --- | --- |
| `just test-metrics` | модульні тести обчислення P, R, F1, FDR і вибору порогу |
| `just test` | усі тести сервера |
| `just show` | таблиці повторного запуску у вигляді Markdown |
| `just verify` | перевірка, що таблиці й ключові числа записки збігаються зі знімком, а вхідні дані й код ядра не змінено після вимірювань (SHA-256) |
| `just server`, `just client` | запуск API та інтерфейсу стенда |

Кожна команда лише викликає відповідний скрипт, тому їх можна запускати й напряму, наприклад `server/venv/Scripts/python.exe server/experiments/research_audit.py` зі змінною `AUDIT_OUT_DIR`, яка задає каталог результатів.

## Перевірки

- Із `client`: `npm run build` та `npm run lint` (повний lint також охоплює попередні компоненти).
- Із `server`: `python -m pytest tests -q`; тести працюють з окремою SQLite.
- `client/tests/research-smoke.cjs`: браузерна перевірка п’яти нових маршрутів із контрольованими відповідями API. Запустіть Vite на 5175, встановіть Playwright і його Chromium, виконайте `node tests/research-smoke.cjs` із client. За потреби шлях до модуля Playwright передається першим аргументом, шлях до браузера — змінною `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH`.

## Документація та дані

- [GEMINI.md](GEMINI.md) — актуальна архітектура й інструкції для роботи з кодом.
- [Магістерська записка](docs/masters-thesis/) та [правила оформлення](docs/masters-thesis/RULES.md).
- `server/experiments/data/` — набори та еталонні зв’язки.
- `server/experiments/results/audit/measurements.json` — дослідницькі вимірювання; інтерактивні запуски можуть відрізнятися через дані, параметри й обладнання.
- `server/experiments/run_all.py` — повний конвеєр автора: таблиці, рисунки й перевірка записки зі знімка `results/final/`; для демонстрації відтворення використовуйте `just reproduce`.

Новий журнал використовує `Run` / `runs`; попереднє API проєктів — `TracingRun` / `tracing_runs`. Автоматична міграція старої схеми описана в `server/migrations.py`.
