# Команди стенда трасування вимог. Список: `just`; запуск: `just <команда>`.

set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

py := if os_family() == "windows" { "server/venv/Scripts/python.exe" } else { "server/venv/bin/python" }
demo := "server/experiments/results/demo"

# Показати всі команди
default:
    @just --list --unsorted

# Створити віртуальне середовище Python і встановити залежності
setup:
    python -m venv server/venv
    {{py}} -m pip install -r server/requirements.txt

# Модульні тести метрик дослідження (P, R, F1, FDR, вибір порогу)
test-metrics:
    {{py}} -m pytest server/experiments/test_audit_metrics.py -v

# Усі тести сервера
test:
    cd server; ../{{py}} -m pytest tests -q

# Повторно провести всі експерименти (близько 3–5 хв) у results/demo; знімок записки не змінюється
[windows]
experiments:
    $env:AUDIT_OUT_DIR = "{{demo}}"; {{py}} server/experiments/research_audit.py; {{py}} server/experiments/render_audit.py

[unix]
experiments:
    AUDIT_OUT_DIR={{demo}} {{py}} server/experiments/research_audit.py
    AUDIT_OUT_DIR={{demo}} {{py}} server/experiments/render_audit.py

# Порівняти повторний запуск зі знімком, на якому побудовано розділ 4
compare:
    {{py}} server/experiments/compare_snapshots.py results/demo results/final

# Повторити експерименти й одразу порівняти з результатами записки
reproduce: experiments compare

# Переглянути таблиці повторного запуску
[windows]
show:
    Get-Content -Encoding utf8 {{demo}}/EXPERIMENT_RESULTS.md

[unix]
show:
    cat {{demo}}/EXPERIMENT_RESULTS.md

# Перевірити, що числа записки відповідають замороженому знімку і код не змінено після вимірювань
verify:
    {{py}} server/experiments/verify_audit.py

# Запустити API (http://localhost:8000/docs)
server:
    cd server; ../{{py}} -m uvicorn main:app --reload

# Запустити інтерфейс (http://localhost:5173)
client:
    cd client; npm run dev
