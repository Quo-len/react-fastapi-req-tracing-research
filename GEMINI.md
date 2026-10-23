# Контекст проєкту

Однокористувацьке дослідницьке середовище магістерської роботи з трасування вимог і аналізу впливу змін. Облікових записів та автентифікації немає. Мова інтерфейсу — українська.

## Архітектура

- `client/`: React 19, TypeScript, Vite, Tailwind CSS, TanStack Query, React Router, React Flow, Recharts. Точні версії — у `package-lock.json`.
- `client/src/api/client.ts`: fetch-клієнт та експорт типів із `generated.ts`; схема API визначається FastAPI. Не дублювати контракти у компонентах.
- `client/src/components/layout/Shell.tsx`: навігація, dataset і mode в URL. Набори S, M, Eng, Rent, L; Eng підтримує auto, L призначений для швидкодії.
- `client/src/features/`: lab, data, impact, sweep, transfer, benchmark, runs. Спільні стани задач і форматування — `shared/researchState.ts`, компоненти — `shared/ResearchUI.tsx`.
- `server/routers/lab.py`: API лабораторії, параметричного пошуку, перенесення, впливу, швидкодії та журналу.
- `server/services/jobs.py`: фонові задачі у пам’яті процесу. Вони не зберігаються після перезапуску сервера. Клієнт опитує `/jobs/{id}` до completed або failed.
- `server/logic/core_tracing.py`: спільне розрахункове ядро. AOC — Action–Object–Condition; RAE — Role–Action–Entity; структуризація використовує правила з `server/logic/structuring.py`.
- FastAPI, SQLAlchemy Async, SQLite або PostgreSQL. Модель SentenceTransformers: `paraphrase-multilingual-MiniLM-L12-v2`.

## Поведінка інтерфейсу

- `/lab`: матриця, граф і порівняння методів; `/data`: перегляд і редагування вимог.
- `/sweep`: сітка α×τ, F1-міра, FDR і чутливість; максимум обчислюється з відповіді API. Сітка τ із кроком 0,05 не містить 0,42.
- `/transfer`: фіксований протокол M-auto → Eng-auto та Rent-auto; кожен метод калібрує власний поріг на джерелі, цільові набори не перекалібровуються.
- `/impact`: додавання/модифікація, власні поля AOC, керування GuardLink; еталон доступний лише для відповідного незміненого сценарію M. Для власного тексту IDA та P не оцінюються. При модифікації сама вимога виключається зі списку кандидатів і знаменника SSR.
- `/benchmark`: набір L, розміри 20–300; середній час і SD. SD не називати довірчим інтервалом.
- `/runs`: фільтри, деталі, підтверджене видалення, CSV усього журналу. Фільтри журналу незалежні від глобального набору.
- React Query керує асинхронними запитами. Поточний Toast API: `showToast(message, type)`.
- CSS-змінні: `--panel`, `--line`, `--ink`, `--muted`, `--accent`, `--ok`, `--bad`.

## Збереження та сумісність

`Run` / таблиця `runs` зберігає розрахунки нового API лабораторії. Попереднє API проєктів використовує `TracingRun` / `tracing_runs` та `links.tracing_run_id`. Це різні контракти; не перейменовувати або об’єднувати їх без міграції даних. Назву «експеримент» залишати для наукових досліджень, а збережений розрахунок називати запуском. `server/migrations.py` переносить стару схему experiments та видаляє users/owner_id при запуску сервера.

## Наукові матеріали

- Основний текст: `docs/masters-thesis/`; правила оформлення — `docs/masters-thesis/RULES.md`.
- Дані: `server/experiments/data/`; відтворювані вимірювання — `server/experiments/results/audit/measurements.json`.
- Скрипти дослідження: `server/experiments/run_all.py`, `research_audit.py` та пов’язані модулі.
- Не підставляти числа із записки у результати інтерактивного запуску. Не ототожнювати SSR зі скороченням часу роботи аналітика. Висновок про вплив мови потребує контролю предметної області та інших факторів.
- Не перегенеровувати дослідницькі артефакти лише через зміну UI. Зберігати походження вимірювань і перевірки хешів.

## Запуск і перевірка

Із `server/`: активувати venv, встановити requirements.txt, налаштувати DATABASE_URL, виконати `uvicorn main:app --reload`.
Із `client/`: `npm ci`, `npm run dev`; рекомендовано Node.js 22.12+. Vite проксі спрямовує API на localhost:8000 і залишає HTML-навігацію SPA.

Перевірки: `npm run build`, ESLint для змінених файлів, `python -m pytest tests -q` із server. Тести використовують окрему SQLite. Якщо стандартний basetemp недоступний на Windows, передати нову доступну директорію через `--basetemp`; не видаляти чужі тимчасові файли.
