# Requirements Traceability - Server

## ⚙️ Overview

The backend is a high-performance API built with FastAPI that handles data persistence, tracing run history, and the core tracing logic using various NLP algorithms.

## 🛠 Tech Stack

- **Framework:** [FastAPI](https://fastapi.tiangolo.com/)
- **Database:** [PostgreSQL](https://www.postgresql.org/) with [SQLAlchemy](https://www.sqlalchemy.org/) and [asyncpg](https://magicstack.github.io/asyncpg/)
- **NLP & ML:**
  - [Scikit-learn](https://scikit-learn.org/) (TF-IDF, Cosine Similarity)
  - [Sentence-Transformers](https://www.sbert.net/) (BERT/Transformer models)
  - [NumPy](https://numpy.org/)

## 🏗 Project Architecture

The server follows a modular architecture for better maintainability:

- `routers/`: API endpoints and request handling.
- `crud/`: Modular database operations (Projects, Requirements, Links, Tracing Runs).
- `logic/`: Core tracing algorithms and NLP processing.
- `models/`: SQLAlchemy database models.
- `schemas/`: Pydantic validation schemas.
- `database.py`: Database connection and session management.

## 🧠 Tracing Algorithms

The server implements several methods to identify links between requirements:

1. **TF-IDF:** Character n-gram similarity of requirement texts.
2. **BERT:** Semantic similarity using multilingual sentence embeddings.
3. **Structural (AOC):** Action-object-condition comparison with component attenuation.
4. **Structural (RAE):** Role-action-entity comparison with component attenuation.
5. **Hybrid (BERT+AOC):** Weighted combination of semantic and AOC scores.

The API and research suite use the shared `logic/core_tracing.py` scoring engine.

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- PostgreSQL instance (running via Docker or locally)

### Installation

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate # On Windows: venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Server

```bash
uvicorn main:app --reload
```

## 📖 API Documentation

The API has no user accounts or authentication. Project IDs separate datasets, not access rights. Tracing history uses `/tracing/{project_id}/runs` and the `tracing_run_id` field/query parameter. The `/run` and `/batch-run` calculation endpoints are unchanged.

### Upgrading an existing database

Back up the database before the first start of this version. Startup runs the transactional, repeatable migration in `migrations.py` before creating any missing tables. You can also run `python migrations.py` from `server/`.

The migration renames `experiments` to `tracing_runs` and `links.experiment_id` to `links.tracing_run_id`, preserving IDs, parameters, metrics and links. It removes `projects.owner_id` and the `users` table; all existing projects become part of the same workspace. Account records are intentionally deleted. A database containing both old and new tables is rejected rather than merged automatically. PostgreSQL and SQLite (with DROP COLUMN support) are supported.

Clients must use the new history routes and field names. Rollback to the previous authenticated application requires restoring the pre-upgrade backup.

Once the server is running, you can access the interactive API docs:

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

## ⚙️ Environment Variables

Create a `.env` file in the `server` directory (or copy `.env.example`):

```bash
cp .env.example .env
```

```env
# Database connection string (PostgreSQL with asyncpg)
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/traceability_db


# Hugging Face Access Token (optional, for gated models or higher rate limits)
HF_TOKEN=your_huggingface_token_here
```

| Variable | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `DATABASE_URL` | Yes | `postgresql+asyncpg://postgres:password@localhost:5432/traceability_db` | Async PostgreSQL database connection URL |
| `HF_TOKEN` | No | _None_ | Hugging Face token for downloading transformer models |
