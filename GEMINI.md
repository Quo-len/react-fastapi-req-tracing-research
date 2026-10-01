# GEMINI.md: Project Context, Architecture & Future Sessions Planning

> **Project:** Requirements Traceability Tool (Master's Thesis Research)  
> **Author:** Vadym Kotenko (Group M-25, ChNU, 2026)  
> **Topic:** «Інструментальне середовище для автоматизованого трасування вимог до програмного застосунку»  
> **Supervisors/Standards:** Assoc. Prof. O. O. Suprunenko, DSTU 3008:2015

---

## 1. System Overview & Technology Stack

* **Backend:** Python 3.11+, FastAPI, Uvicorn, SQLAlchemy (Async), PostgreSQL (Docker) / SQLite, Pydantic v2.
* **NLP & Models:** SentenceTransformers (`paraphrase-multilingual-MiniLM-L12-v2`), Scikit-learn (TF-IDF, SVD), AOC / RAE structural extractors.
* **Frontend:** React 18, Vite, TypeScript, Tailwind CSS, React Flow (graph visualization), Recharts (data visualization), Axios.
* **Database Models:** `User`, `Project`, `Requirement`, `Link`, `Experiment`.

---

## 2. Recent Implementations & Fixes

1. **Experiments Suite (`server/experiments/`):**
   - Implemented 5 rigorous experimental series (`run_all.py`):
     - **Series 1:** A/B comparison (TF-IDF, BERT, Struct AOC, Struct RAE, Hybrid BERT+AOC).
     - **Series 2:** Hyperparameter sweeps ($\tau \in [0.10, 0.90]$, $\alpha \in [0.0, 1.0]$).
     - **Series 3:** Impact Analysis simulation ($IDA=100\%$, 50% candidate reduction).
     - **Series 4:** Subsystem clustering & cross-cutting requirements detection ($ARI=0.848$).
     - **Series 5:** Scalability & latency stress testing ($N \in [20, 300]$).
   - Dual-mode data loading: Calibrated benchmark (`dataset_m.json`) vs raw extractor (`--raw`).
   - Automated report generation conforming to DSTU 3008:2015: `server/experiments/results/EXPERIMENT_RESULTS.md`.

2. **Schema & Tracing Fixes:**
   - `schemas.ExperimentOut.link_count` set to `Optional[int] = 0` to prevent Pydantic v2 `ResponseValidationError` when DB column contains `None`.
   - `create_experiment` in `server/crud/experiments.py` and `server/routers/tracing.py` now accepts and persists `link_count=len(links_data)`.

3. **Academic Practice Report:**
   - Completed single unified report file: `docs-examples-works/Звіт-виробнича-науково-дослідницька-практика.md`.

---

## 3. Roadmapped Tasks for Future Sessions (UI & API Sync)

Currently, the standalone experiments module (`server/experiments/`) is more advanced than the live Web Application (`server/routers/` and `client/`). The following features are planned for synchronization:

### 🔹 Task 1: Integrate Advanced Models into Web API & Tracing
- [ ] **Two-Level AOC in API:** Upgrade `server/logic/tracing.py` to use the `TwoLevelAOCModel` (separating intra-component vs inter-component links).
- [ ] **RAE (Role-Action-Entity) Option:** Expose `Structural (RAE)` in `POST /tracing/{project_id}/run` and in the UI method dropdown.
- [ ] **Dynamic $\alpha$ Hyperparameter:**
  - Add query parameter `alpha: float = 0.60` to `POST /tracing/{project_id}/run`.
  - Add a slider in the React UI (`Scientific Control` card) to let users adjust the semantic vs structural weight $\alpha \in [0.0, 1.0]$.

### 🔹 Task 2: Ground Truth & Scientific Evaluation in Web UI
- [ ] **Ground Truth Upload/Attachment:** Allow users to upload or toggle benchmark Ground Truth for a project.
- [ ] **Full Scientific Metrics in UI:**
  - When Ground Truth is available, display $Precision$, $Recall$, $F_1$-score, and $FDR$ (noise rate) directly in the UI.
  - Upgrade `client/src/components/ResearchDashboard.tsx` to render:
    - Precision-Recall curves across thresholds.
    - $F_1$ comparison bar chart with relative percentage gain badges ($+73\%$ over TF-IDF).
    - Latency vs $N$ scaling curves.

### 🔹 Task 3: Interactive Impact Analysis Simulation
- [ ] **What-If Requirement Simulator:**
  - Create a modal/panel: "Simulate New Requirement Impact".
  - User enters draft requirement text $\rightarrow$ system runs hybrid tracing $\rightarrow$ highlights affected candidates and displays candidate search space reduction percentage (e.g. 50% savings).

### 🔹 Task 4: In-App Academic Report Viewer
- [ ] Add an endpoint `GET /experiments/report` and a dedicated UI tab or modal to view and download `EXPERIMENT_RESULTS.md` or export comparison tables to CSV/Word format.

---

## 4. Key CLI Commands & Workflows

```powershell
# Activate backend virtual environment (Windows)
.\venv\Scripts\activate

# Run FastAPI backend
uvicorn main:app --reload --port 8000

# Run React frontend
cd client
npm run dev

# Run scientific experiment benchmark suite (calibrated)
python -m server.experiments.run_all

# Run experiments purely on raw text files with dynamic extraction
python -m server.experiments.run_all --raw
```
