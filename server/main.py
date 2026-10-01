from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import auth, projects, tracing, export
from database import engine, Base
from dotenv import load_dotenv
import os
import os
from contextlib import asynccontextmanager

load_dotenv()

tags_metadata = [
    {
        "name": "auth",
        "description": "Operations with users. The **login** logic is also here.",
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
        "description": "Export traceability links to external formats (CSV, PDF).",
    },
]

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown

app = FastAPI(
    title="Requirements Traceability API",
    description="""
A research-grade API for automated software requirements traceability.

### Core Capabilities
* **Lexical & Semantic NLP:** TF-IDF, LSA, BERT (SentenceTransformers).
* **Structural Extractors:** AOC (Action-Object-Condition), RAE (Role-Action-Entity).
* **Hybrid Approach:** Seamlessly blend semantic meaning with structural exactness ($\alpha$ parameter).
* **Interactive Impact Analysis:** Simulate changes and evaluate search-space reduction in real-time.
    """,
    version="1.0.0",
    openapi_tags=tags_metadata,
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(tracing.router)
app.include_router(export.router)

@app.get("/")
async def root():
    return {"message": "Welcome to the Requirements Traceability API"}
