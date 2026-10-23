# Стенд трасування вимог

Однокористувацький дослідницький вебзастосунок магістерської роботи: порівняння TF-IDF, SBERT, AOC, RAE та гібридного методу; аналіз впливу змін вимог. Реєстрація та облікові записи відсутні.

## Розділи інтерфейсу

| Маршрут | Призначення |
| --- | --- |
| `/lab` | Матриця, граф зв’язків і метрики трасування |
| `/data` | Перегляд та редагування вимог |
| `/sweep` | Пошук параметрів α і τ, теплова карта та чутливість F1 |
| `/transfer` | Перенесення порогів M-auto → Eng-auto / Rent-auto |
| `/impact` | Сценарії додавання й модифікації, власна вимога, IDA та SSR |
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

## Перевірки

- Із `client`: `npm run build` та `npm run lint` (повний lint також охоплює попередні компоненти).
- Із `server`: `python -m pytest tests -q`; тести працюють з окремою SQLite.
- `client/tests/research-smoke.cjs`: браузерна перевірка п’яти нових маршрутів із контрольованими відповідями API. Запустіть Vite на 5175, встановіть Playwright і його Chromium, виконайте `node tests/research-smoke.cjs` із client. За потреби шлях до модуля Playwright передається першим аргументом, шлях до браузера — змінною `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH`.

## Документація та дані

- [GEMINI.md](GEMINI.md) — актуальна архітектура й інструкції для роботи з кодом.
- [Магістерська записка](docs/masters-thesis/) та [правила оформлення](docs/masters-thesis/RULES.md).
- `server/experiments/data/` — набори та еталонні зв’язки.
- `server/experiments/results/audit/measurements.json` — дослідницькі вимірювання; інтерактивні запуски можуть відрізнятися через дані, параметри й обладнання.
- `server/experiments/run_all.py` — сценарій відтворення дослідження. Перед виконанням перевірте його параметри й каталоги вихідних артефактів; запуск оновлює результати дослідження.

Новий журнал використовує `Run` / `runs`; попереднє API проєктів — `TracingRun` / `tracing_runs`. Автоматична міграція старої схеми описана в `server/migrations.py`.
