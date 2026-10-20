from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import projects, tracing, export, lab
from database import engine, Base
from migrations import migrate_schema
from contextlib import asynccontextmanager
from services.cache import warm_up_cache

tags_metadata = [
    {
        "name": "lab",
        "description": "Live thesis laboratory testbed: datasets, methods benchmark, sweep, transfer, impact analysis, runs.",
    },
    {
        "name": "projects",
        "description": "Manage traceability projects and bulk-upload software requirements.",
    },
    {
        "name": "tracing",
        "description": "Core NLP and Structural tracing algorithms. Run **Hybrid BERT+AOC** or standard TF-IDF.",
    },
    {
        "name": "export",
        "description": "Export traceability links as CSV and research datasets as JSON.",
    },
]

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Database schema and tables initialization
    async with engine.begin() as conn:
        await conn.run_sync(migrate_schema)
        await conn.run_sync(Base.metadata.create_all)
    
    # 2. Pre-warm SentenceTransformer and pre-cache benchmark matrices
    warm_up_cache()
    
    yield
    await engine.dispose()

app = FastAPI(
    title="Requirements Traceability API",
    description="""
A research-grade API for automated software requirements traceability.

### Core Capabilities
* **Lexical & Semantic NLP:** TF-IDF, BERT (SentenceTransformers MiniLM).
* **Structural Extractors:** AOC (Action-Object-Condition), RAE (Role-Action-Entity).
* **Hybrid Approach:** Seamlessly blend semantic meaning with structural exactness ($\alpha$ parameter).
* **Interactive Impact Analysis:** Simulate changes and evaluate search-space reduction in real-time.
* **Sensitivity Sweep & Benchmarking:** Real-time hyperparameter exploration and runtime measurement.
    """,
    version="2.0.0",
    openapi_tags=tags_metadata,
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(lab.router)
app.include_router(projects.router)
app.include_router(tracing.router)
app.include_router(export.router)

@app.get("/")
async def root():
    return {"message": "Welcome to the Requirements Traceability API", "docs": "/docs"}
