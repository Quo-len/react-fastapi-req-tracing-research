# Project Context

A single-user research environment for requirements traceability and change impact analysis, developed for a master's project. It has no user accounts or authentication. The interface is in Ukrainian.

## Architecture

- `client/` uses React 19, TypeScript, Vite, Tailwind CSS, TanStack Query, React Router, React Flow, and Recharts. See `package-lock.json` for exact versions.
- `client/src/api/client.ts` contains the fetch client and re-exports types from `generated.ts`. FastAPI defines the API schema. Use the API types directly in components.
- `client/src/components/layout/Shell.tsx` handles navigation and stores the dataset and mode in the URL. Available datasets are S, M, Eng, Rent, and L. Eng supports auto mode, and L is used for benchmarking.
- `client/src/features/` contains lab, data, impact, sweep, transfer, benchmark, and runs. Shared job state and formatting live in `shared/researchState.ts`, and shared components live in `shared/ResearchUI.tsx`.
- `server/routers/lab.py` exposes the lab, parameter sweeps, threshold transfer, impact analysis, benchmarking, and run history.
- `server/services/jobs.py` holds background jobs in process memory. A server restart clears them. The client polls `/jobs/{id}` until the job status is `completed` or `failed`.
- `server/logic/core_tracing.py` contains the shared scoring logic. AOC stands for Action–Object–Condition and RAE for Role–Action–Entity. Structured extraction uses rules from `server/logic/structuring.py`.
- The backend uses FastAPI and async SQLAlchemy with SQLite or PostgreSQL. The SentenceTransformers model is `paraphrase-multilingual-MiniLM-L12-v2`.

## Interface behavior

- `/lab` shows the matrix, graph, and method comparison. `/data` lets users view and edit requirements.
- `/sweep` shows the α×τ grid, F1 score, FDR, and sensitivity. The maximum comes from the API response. The τ grid uses a step of 0.05, so it excludes 0.42.
- `/transfer` follows a fixed protocol from M-auto to Eng-auto and Rent-auto. Each method calibrates its own threshold on the source and applies that threshold to the target datasets.
- `/impact` supports addition and modification, custom AOC fields, and GuardLink controls. Ground truth is available only for the corresponding unmodified M scenario. Custom text has no IDA or precision score. In modification scenarios, the requirement itself is excluded from the candidate list and the SSR denominator.
- `/benchmark` uses dataset L at sizes from 20 to 300 requirements. It reports mean runtime and standard deviation (SD).
- `/runs` provides filters, details, deletion with confirmation, and CSV export of the full history. Run filters are independent of the global dataset.
- React Query handles asynchronous requests. The current toast API is `showToast(message, type)`.
- Shared CSS variables include `--panel`, `--line`, `--ink`, `--muted`, `--accent`, `--ok`, and `--bad`.

## Persistence and compatibility

`Run` and the `runs` table store calculations from the new lab API. The earlier project API uses `TracingRun`, `tracing_runs`, and `links.tracing_run_id`. Renaming or merging these contracts requires a data migration. Use “experiment” for research and “run” for a saved calculation. At startup, `server/migrations.py` migrates the old `experiments` schema and removes `users` and `owner_id`.

## Research materials

- Datasets are in `server/experiments/data/`. Reproducible measurements are in `server/experiments/results/audit/measurements.json`.
- Research scripts include `server/experiments/run_all.py`, `research_audit.py`, and related modules.
- The API calculates interactive run results. SSR measures the reduction in candidates considered. Conclusions about the effect of language require controlling for domain and other factors.
- Regenerate research artifacts only when the research inputs or methods require it. Preserve measurement provenance and hash checks.

## Run and verify

From `server/`, activate the virtual environment, install `requirements.txt`, configure `DATABASE_URL`, and run `uvicorn main:app --reload`.
From `client/`, run `npm ci` and `npm run dev`. Node.js 22.12+ is recommended. Vite proxies API requests to localhost:8000, and the SPA handles HTML navigation.

Run `npm run build`, ESLint on changed files, and `python -m pytest tests -q` from `server`. Tests use a separate SQLite database. If the standard pytest temp directory is inaccessible on Windows, pass a fresh, writable directory with `--basetemp`.
