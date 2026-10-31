import uuid
from datetime import datetime
from sqlalchemy import (
    Column,
    String,
    Float,
    Boolean,
    DateTime,
    Text,
    Integer,
    ForeignKey,
)
from database import Base


def generate_uuid():
    return str(uuid.uuid4())


class Project(Base):
    __tablename__ = "projects"

    id = Column(String, primary_key=True, index=True, default=generate_uuid)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Requirement(Base):
    __tablename__ = "requirements"

    id = Column(String, primary_key=True, index=True, default=generate_uuid)
    custom_id = Column(String, nullable=False)
    text = Column(Text, nullable=False)
    project_id = Column(
        String,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    file_name = Column(String, nullable=False)
    component = Column(String, default="Загальні", nullable=True)

    category = Column(String, default="Functional")
    priority = Column(String, default="Medium")
    structured_data = Column(Text, nullable=True)
    version = Column(String, default="1.0.0")
    previous_snapshot = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Link(Base):
    __tablename__ = "links"

    id = Column(String, primary_key=True, index=True, default=generate_uuid)
    source_id = Column(
        String,
        ForeignKey("requirements.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    target_id = Column(
        String,
        ForeignKey("requirements.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    similarity_score = Column(Float, nullable=False)
    method = Column(String, nullable=False)
    is_manual = Column(Boolean, default=False)
    is_applied = Column(Boolean, default=False)
    tracing_run_id = Column(
        String,
        ForeignKey("tracing_runs.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    project_id = Column(
        String,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )


class TracingRun(Base):
    __tablename__ = "tracing_runs"

    id = Column(String, primary_key=True, index=True, default=generate_uuid)
    project_id = Column(
        String,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String, nullable=True)
    method = Column(String, nullable=False)
    threshold = Column(Float, nullable=False)
    alpha = Column(Float, nullable=True, default=0.60)
    is_outdated = Column(Boolean, default=False)
    link_count = Column(Integer, nullable=True)
    execution_time = Column(Float, nullable=False)
    precision = Column(Float, nullable=True)
    recall = Column(Float, nullable=True)
    f1 = Column(Float, nullable=True)
    fdr = Column(Float, nullable=True)
    tp = Column(Integer, nullable=True)
    fp = Column(Integer, nullable=True)
    fn = Column(Integer, nullable=True)
    tn = Column(Integer, nullable=True)
    feedback = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Run(Base):
    __tablename__ = "runs"

    id = Column(String, primary_key=True, index=True, default=generate_uuid)
    batch_id = Column(String, nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    dataset = Column(String, nullable=False)
    mode = Column(String, nullable=False)
    method = Column(String, nullable=False)
    alpha = Column(Float, nullable=True)
    tau = Column(Float, nullable=False)
    tau_source = Column(String, default="manual")
    model_name = Column(String, default="paraphrase-multilingual-MiniLM-L12-v2")
    metrics = Column(Text, nullable=False)
    runtime_ms = Column(Float, nullable=False)
    n_links = Column(Integer, nullable=False)
