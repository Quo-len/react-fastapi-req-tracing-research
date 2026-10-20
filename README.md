# Requirements Traceability Tool

## 📌 Project Overview
The **Requirements Traceability Tool** is an automated environment designed to track the lifecycle of software requirements. It helps bridge the gap between initial user needs, architectural decisions, source code, and test cases by establishing semantic links between project artifacts.

This project implements various Natural Language Processing (NLP) and Information Retrieval (IR) techniques to automate the generation of Requirements Traceability Matrices (RTM) and dependency graphs.

The application is a single-user research workspace: projects open directly without registration, login, or tokens. All projects are available to anyone with access to this instance; run it locally or in a trusted environment. Saved calculations are **tracing runs** (`TracingRun`, `tracing_runs`), distinct from the scientific experiments in Chapter 4.

## 🚀 Key Features
- **Requirement Upload & Segmentation:** Supports `.txt` files, breaking them into atomic requirements.
- **Automated Tracing Algorithms:**
  - **TF-IDF:** Frequency-based analysis using character n-grams.
  - **BERT:** Contextual semantic understanding using multilingual transformer models.
  - **Structural AOC / RAE:** Comparison of explicit requirement fields.
  - **Hybrid (BERT+AOC):** Weighted semantic and structural comparison.
- **Interactive Visualizations:**
  - **Matrix View:** Classic cross-table representation with detailed hover tooltips.
  - **Graph View:** Interactive node-edge graph with various layouts (Vertical, Horizontal, Balanced).
- **Project Management:** Create and save projects, track tracing metrics, and export results.
- **Analytics:** Comparative analysis of tracing methods and coverage statistics.

## 🛠 Tech Stack
- **Frontend:** React (TypeScript), Vite, Tailwind CSS, React Flow, Axios.
- **Backend:** FastAPI (Python), PostgreSQL (SQLAlchemy), Scikit-learn, Sentence-Transformers.
- **Infrastructure:** Docker (PostgreSQL & pgAdmin).

## 📂 Project Structure
```text
├── client/          # React frontend application
├── server/          # FastAPI backend (Routers, CRUD, Logic, Models)
│   └── experiments/ # Empirical research suite (Datasets, Engine, Runner)
├── GEMINI.md        # Comprehensive architecture & research knowledge base
└── docker-compose.yaml # Infrastructure (PostgreSQL & pgAdmin)
```

## 🏁 Getting Started

### Prerequisites
- Node.js (v18+)
- Python (v3.10+)
- Docker Desktop

### 1. Database Setup
Start the PostgreSQL and pgAdmin containers:
```bash
docker-compose up -d
```
- **PostgreSQL:** localhost:5432
- **pgAdmin:** http://localhost:5050 (Admin: admin@admin.com / admin)

### 2. Backend Setup
```bash
cd server
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env      # Configure database and secrets
uvicorn main:app --reload
```

### 3. Frontend Setup
```bash
cd client
npm install
cp .env.example .env      # Configure backend API URL
npm run dev
```

### 4. Quick Start (Run Concurrently)
To run both the FastAPI backend and React frontend concurrently in a single terminal:
```bash
npm run dev
```
- **Backend API:** http://localhost:8000 (Swagger docs: http://localhost:8000/docs)
- **Frontend App:** http://localhost:5173
- Press `Ctrl+C` in the terminal to gracefully stop both servers.

### 5. Running Experimental Evaluation Suite (Chapter 4)
The project includes an empirical research suite to evaluate and benchmark requirements tracing algorithms against Ground Truth datasets.

To execute all 5 experimental series (A/B testing, $\tau$ & $\alpha$ sensitivity, Change Impact Analysis, component grouping, and scalability stress testing):

```bash
# 1. Запуск на каліброваному бенчмарку (результати Розділу 4 дипломної роботи):
python -m server.experiments.run_all

# 2. Запуск з нуля суто на сирих текстових файлах (з каталогу server/experiments/data/raw/):
python -m server.experiments.run_all --raw
```

**Структура експериментальних даних:**
- `server/experiments/data/raw/` — повністю сирі текстові вимоги (`.txt`) без будь-якої ручної структури.
- `server/experiments/data/ground_truth/` — експертна еталонна розмітка для оцінки точності та повноти.

**Згенеровані артефакти:**
- Підсумковий звіт за ДСТУ 3008:2015 з таблицями, коментарями та графіками:
  [`server/experiments/results/EXPERIMENT_RESULTS.md`](server/experiments/results/EXPERIMENT_RESULTS.md)

## 📄 License & Academic Attribution
This project is developed as part of Master's Thesis research at Bohdan Khmelnytsky National University of Cherkasy (Department of Software for Automated Systems, 2026).
This project is developed as part of Master's Thesis research at Bohdan Khmelnytsky National University of Cherkasy (Department of Software for Automated Systems, 2026).
