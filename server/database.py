import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from migrations import configure_sqlite_transactions

load_dotenv(Path(__file__).with_name(".env"))
POSTGRES_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/traceability_db",
)
if POSTGRES_URL.startswith(("postgresql://", "postgres://")):
    POSTGRES_URL = "postgresql+asyncpg://" + POSTGRES_URL.split("://", 1)[1]

engine = create_async_engine(POSTGRES_URL, echo=False)
configure_sqlite_transactions(engine.sync_engine)
AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

Base = declarative_base()


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
