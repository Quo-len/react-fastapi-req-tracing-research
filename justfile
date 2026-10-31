# Run `just` to list the requirements traceability recipes and `just <recipe>` to run one.

set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

py := if os_family() == "windows" { "server/venv/Scripts/python.exe" } else { "server/venv/bin/python" }
demo := "server/experiments/results/demo"

# List all recipes
default:
    @just --list --unsorted

# Create a Python virtual environment and install dependencies
setup:
    python -m venv server/venv
    {{py}} -m pip install -r server/requirements.txt

# Run unit tests for precision, recall, F1, FDR, and threshold selection
test-metrics:
    {{py}} -m pytest server/experiments/test_audit_metrics.py -v

# Run all server tests
test:
    cd server; ../{{py}} -m pytest tests -q

# Format the Python backend
format-python:
    {{py}} -m ruff format server

# Rerun all experiments in results/demo (about 3–5 minutes) and preserve the frozen snapshot
[windows]
experiments:
    $env:AUDIT_OUT_DIR = "{{demo}}"; {{py}} server/experiments/research_audit.py; {{py}} server/experiments/render_audit.py

[unix]
experiments:
    AUDIT_OUT_DIR={{demo}} {{py}} server/experiments/research_audit.py
    AUDIT_OUT_DIR={{demo}} {{py}} server/experiments/render_audit.py

# Compare the rerun with the frozen snapshot
compare:
    {{py}} server/experiments/compare_snapshots.py results/demo results/final

# Rerun the experiments and compare the results with the frozen snapshot
reproduce: experiments compare

# Show the tables from the rerun
[windows]
show:
    Get-Content -Encoding utf8 {{demo}}/EXPERIMENT_RESULTS.md

[unix]
show:
    cat {{demo}}/EXPERIMENT_RESULTS.md

# Verify the frozen measurements and check the hashes of the input data and code
verify:
    {{py}} server/experiments/verify_audit.py

# Start the API (http://localhost:8000/docs)
server:
    cd server; ../{{py}} -m uvicorn main:app --reload

# Start the web interface (http://localhost:5173)
client:
    cd client; npm run dev
