# Requirements Traceability Testbed

A single-user research web application developed for a master's project. It compares TF-IDF, SBERT, AOC, RAE, and hybrid scoring and analyzes the impact of requirement changes. The application has no registration or user accounts.

## Interface

| Route | Purpose |
| --- | --- |
| `/lab` | Traceability matrix, link graph, and metrics |
| `/data` | View and edit requirements |
| `/sweep` | Search α and τ, visualize the grid as a heatmap, and measure F1 sensitivity |
| `/transfer` | Transfer thresholds from M-auto to Eng-auto and Rent-auto |
| `/impact` | Addition and modification scenarios, custom requirements, IR, and SSR |
| `/benchmark` | Core algorithm runtime for 20–300 requirements, reported as mean and SD |
| `/runs` | Run history, filters, details, deletion, and CSV export |

The sweep uses the active dataset and mode from the URL. Threshold transfer and benchmarking follow their own fixed protocols. Results come from the API. Background jobs are stored in server memory and disappear when the server restarts. Results from `/lab/run` are saved to the database and available in the run history.

## Run locally

You need Node.js 22.12+, Python with the dependencies in `server/requirements.txt`, and SQLite or PostgreSQL. You can start PostgreSQL with `docker compose up -d`.

Run the following from `server`.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Configure DATABASE_URL in .env
uvicorn main:app --reload
```

The SentenceTransformers model downloads on first use. Offline use requires a locally cached copy.

In a separate terminal, run the following from `client`.

```powershell
npm ci
npm run dev
```

The interface runs at http://localhost:5173, and the API documentation is at http://localhost:8000/docs. The Vite proxy expects the API on port 8000, and the SPA handles HTML navigation. For separate deployments, configure `VITE_API_BASE`. Deployment configuration is in `render.yaml` and `docker-compose.yaml`.

## Reproduce experiments

Python scripts in `server/experiments/` run the experiments. The root `justfile` defines the [just](https://github.com/casey/just) commands.

1. Install just with `winget install Casey.Just` on Windows or `brew install just` on macOS.
2. Set up the environment once with `just setup`. The first run downloads the `paraphrase-multilingual-MiniLM-L12-v2` SBERT model. Later runs use the local cache.
3. Reproduce the experiments with `just reproduce`.

`just reproduce` runs two commands.

- `just experiments` recomputes all measurements for the S, M, Rent, and Eng datasets, including threshold sweeps, bootstrapping, threshold transfer, ablation, change impact analysis, and timing. It takes a few minutes and writes to `server/experiments/results/demo/`.
- `just compare` compares the new tables with the snapshot in `server/experiments/results/final/`. The quality tables should match exactly because their calculations are deterministic. Runtime depends on the computer and appears alongside the reference values for comparison.

The `FROZEN` marker protects the `results/final/` snapshot from being overwritten by a routine rerun.

### File locations

**Input data** is in `server/experiments/data/`.

| File | Contents | Used by |
| --- | --- | --- |
| `dataset_s.json`, `dataset_m.json`, `dataset_rent.json` | Requirement texts, components, prepared AOC and RAE fields, and ground-truth pairs | S-prepared, M-prepared, Rent-prepared |
| `raw/requirements_m.txt`, `raw/requirements_rent.txt` | Source specifications grouped by section, with fields extracted automatically | M-auto, Rent-auto |
| `ground_truth/ground_truth_m.json`, `ground_truth/ground_truth_rent.json` | Ground-truth pairs for auto mode | M-auto, Rent-auto |
| `dataset_eng.json` | English-language dataset with ground-truth pairs and no prepared fields | Eng-auto |
| `dataset_l.json` | Up to 300 requirements without ground truth | Runtime benchmarks |
| `new_requirement.json`, `modified_requirement.json` | Change scenarios for the new requirement REQ-NEW-01 and the revised requirement REQ-S-13, with ground-truth dependencies | Change impact analysis |

The `split_raw_data.py` script generates `raw/` and `ground_truth/` from `dataset_*.json`. Auto mode receives the original text and specification sections with the prepared fields removed. The measurements do not read `raw/requirements_s.txt`, `raw/new_requirement.txt`, `ground_truth/ground_truth_s.json`, or `ground_truth/ground_truth_impact.json`.

**Scoring logic** is in `server/logic/` and is shared with the web application.

- `structuring.py` extracts AOC and RAE fields using rules.
- `core_tracing.py` implements TF-IDF, SBERT, AOC and RAE structural scores, component attenuation, hybrid scoring, and change impact scoring.
- `tracing.py` loads the SBERT model and adapts the scoring logic for the API.

**Experiment code** is in `server/experiments/`.

| File | Purpose |
| --- | --- |
| `datasets.py` | Loads datasets, change scenarios, and ground truth |
| `engine.py` | Runs tracing methods on a dataset and calculates metrics |
| `research_audit.py` | Runs threshold sweeps, bootstrapping, threshold transfer, ablation, change impact analysis, and timing. Writes the results and SHA-256 hashes of input data and code to `measurements.json`. |
| `render_audit.py` | Builds tables from `measurements.json` |
| `compare_snapshots.py` | Compares a rerun with the frozen snapshot |
| `verify_audit.py` | Checks the frozen snapshot's metrics and hashes |
| `test_audit_metrics.py` | Contains unit tests for the metrics |

**Experiment outputs** are in `server/experiments/results/`.

| Directory or file | Contents |
| --- | --- |
| `final/measurements.json` | Frozen snapshot of the original measurements |
| `final/tables.json`, `final/EXPERIMENT_RESULTS.md` | Results summary tables |
| `final/key_numbers.json`, `final/factor_grid.csv` | Key metrics and data for the F1(α, τ) surface |
| `demo/` | Output from `just experiments`, excluded from Git |

Run `just` for the full command list.

| Command | Purpose |
| --- | --- |
| `just test-metrics` | Run unit tests for P, R, F1, FDR, and threshold selection |
| `just test` | Run all server tests |
| `just show` | Display the rerun's tables as Markdown |
| `just verify` | Check snapshot metrics and the SHA-256 hashes of input data and core code |
| `just server`, `just client` | Start the API and the web interface |

You can also run the scripts directly. For example, run `server/venv/Scripts/python.exe server/experiments/research_audit.py` and set `AUDIT_OUT_DIR` to choose the output directory.

## Checks

- From `client`, run `npm run build` and `npm run lint`. The full lint run also covers older components.
- From `server`, run `python -m pytest tests -q`. The tests use a separate SQLite database.
- `client/tests/research-smoke.cjs` checks five routes in a browser with controlled API responses. Start Vite on port 5175, install Playwright and its Chromium browser, and run `node tests/research-smoke.cjs` from `client`. You can pass the Playwright module path as the first argument and set the browser path with `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH`.

## Documentation and data

- [GEMINI.md](GEMINI.md) describes the current architecture and how to work with the code.
- `server/experiments/data/` contains datasets and ground-truth links.
- `server/experiments/results/audit/measurements.json` contains research measurements. Interactive runs may differ due to data, parameters, and hardware.
- `server/experiments/run_all.py` builds tables, exports results for the interface, and verifies the `results/final/` snapshot. Use `just reproduce` to rerun the experiments.

The new run history uses `Run` and `runs`. The earlier project API uses `TracingRun` and `tracing_runs`. The automatic schema migration is in `server/migrations.py`.
