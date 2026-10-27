from typing import List, Dict, Optional, Any, Literal
from pydantic import BaseModel, Field

class HealthResponse(BaseModel):
    status: str = "ok"
    model_loaded: bool = True
    model_name: str = "paraphrase-multilingual-MiniLM-L12-v2"

class ConfigDefaultsResponse(BaseModel):
    alpha: float = 0.60
    tau: float = 0.42
    methods: List[str] = ["tfidf", "bert", "aoc", "rae", "hybrid"]
    default_dataset: str = "M"
    default_mode: str = "prepared"

class DatasetMetaOut(BaseModel):
    id: str
    name: str
    description: str
    n_requirements: int
    n_components: int
    n_pairs: int
    n_ground_truth: int
    modes: List[str]
    is_benchmark_only: bool

class RequirementDetailOut(BaseModel):
    id: str
    custom_id: str
    component: str
    text: str
    aoc: Optional[Dict[str, Any]] = None
    rae: Optional[Dict[str, Any]] = None
    is_auto_extracted: bool = False

class RequirementPatchIn(BaseModel):
    text: Optional[str] = None
    component: Optional[str] = None
    aoc: Optional[Dict[str, Any]] = None
    rae: Optional[Dict[str, Any]] = None

class TraceLinkOut(BaseModel):
    source_id: str
    target_id: str
    score: float
    semantic_score: Optional[float] = None
    struct_score: Optional[float] = None
    in_ground_truth: bool = False

class MethodRunResult(BaseModel):
    method: str
    tau: float
    tau_source: str  # 'manual' | 'calibrated' | 'transferred'
    tp: int
    fp: int
    fn: int
    precision: float
    recall: float
    f1: float
    fdr: float
    runtime_ms: float
    n_links: int
    cache_hit: bool = False

class LabRunRequest(BaseModel):
    dataset: str = "M"
    mode: str = "prepared"
    methods: List[Literal["tfidf", "bert", "aoc", "rae", "hybrid", "hybrid_rae"]] = Field(default=["tfidf", "bert", "aoc", "rae", "hybrid"], min_length=1)
    alpha: float = Field(default=0.60, ge=0, le=1)
    tau: float = Field(default=0.42, ge=0, le=1)
    tau_mode: Literal["manual", "calibrated"] = "manual"

class LabRunResponse(BaseModel):
    run_id: str
    dataset: str
    mode: str
    tau_mode: str
    results: List[MethodRunResult]
    links: List[TraceLinkOut]
    matrix: Optional[Dict[str, Any]] = None
    candidate_method: str = "hybrid"
    runtime_ms: float = 0.0

class CalibrateCurvePoint(BaseModel):
    tau: float
    precision: float
    recall: float
    f1: float
    fdr: float
    n_links: int

class CalibrateResponse(BaseModel):
    dataset: str
    mode: str
    method: str
    alpha: float
    optimal_tau: float
    optimal_f1: float
    points: List[CalibrateCurvePoint]

class SweepRequest(BaseModel):
    dataset: str = "M"
    mode: str = "prepared"
    alphas: Optional[List[float]] = None
    taus: Optional[List[float]] = None

class TransferRequest(BaseModel):
    source_dataset: str = "M"
    source_mode: str = "auto"
    target_mode: str = "auto"
    target_datasets: List[str] = ["S", "Rent", "Eng"]
    methods: List[str] = ["tfidf", "bert", "aoc", "rae", "hybrid"]
    alpha: float = 0.60

class ImpactScenarioOut(BaseModel):
    id: str
    dataset: str = "M"  # the scenario and its ground truth belong to this dataset
    type: str  # 'add' | 'modify'
    title: str
    description: str
    target_requirement_id: str
    component: str
    text: str
    has_ground_truth: bool
    expected_impact_count: int

class ImpactCandidateOut(BaseModel):
    id: str
    custom_id: str
    component: str
    text: str
    score: float
    semantic_score: float
    struct_score: float
    reasons: List[str]
    status: str  # 'tp' | 'fp' | 'fn' | 'unlabeled'

class ImpactMethodResult(BaseModel):
    method: str
    candidates_count: int
    total_requirements: int
    ida: Optional[float] = None
    ssr: float
    precision: Optional[float] = None
    tp: Optional[int] = None
    fp: Optional[int] = None
    fn: Optional[int] = None

class AOCFields(BaseModel):
    action: str = ""
    object: str = ""
    condition: str = ""


class ImpactRunRequest(BaseModel):
    scenario_id: Optional[str] = None
    type: str = "add"  # 'add' | 'modify'
    target_requirement_id: Optional[str] = None
    component: str = "Автентифікація та доступ"
    text: str
    dataset: str = "M"
    mode: str = "prepared"
    methods: List[str] = ["bert", "hybrid"]
    alpha: float = Field(default=0.60, ge=0, le=1)
    tau: float = Field(default=0.42, ge=0, le=1)
    aoc: Optional[AOCFields] = None
    guard_link_enabled: bool = True
    guard_link_threshold: float = Field(default=0.0, ge=0.0, le=1.0)

class ImpactRunResponse(BaseModel):
    type: str
    target_text: str
    extracted_aoc: Optional[Dict[str, Any]] = None
    extracted_rae: Optional[Dict[str, Any]] = None
    has_ground_truth: bool
    methods: List[ImpactMethodResult]
    candidates: List[ImpactCandidateOut]
    runtime_ms: float = 0.0
    candidate_method: str = "hybrid"

class BenchmarkRequest(BaseModel):
    sizes: List[int] = [20, 60, 100, 150, 200, 300]
    repeats: int = 5
    methods: List[str] = ["tfidf", "bert", "aoc", "rae", "hybrid"]

class SweepCell(BaseModel):
    alpha: float
    tau: float
    f1: float
    precision: float
    recall: float
    fdr: Optional[float] = None

class SweepResult(BaseModel):
    dataset: str
    mode: str
    alphas: List[float]
    taus: List[float]
    heatmap: List[List[SweepCell]]
    max_f1: float
    max_cell: Optional[List[float]] = None

class TransferTarget(BaseModel):
    mode: str
    f1: float
    precision: float
    recall: float

class TransferRow(BaseModel):
    method: str
    source_tau: float
    source_f1: float
    targets: Dict[str, TransferTarget]

class TransferResult(BaseModel):
    source: str
    rows: List[TransferRow]

class BenchmarkStats(BaseModel):
    mean_ms: float
    std_ms: float
    min_ms: float
    max_ms: float

class BenchmarkRow(BaseModel):
    n: int
    pairs: int
    stats: Dict[str, BenchmarkStats]

class BenchmarkResult(BaseModel):
    sizes: List[int]
    repeats: int
    table: List[BenchmarkRow]

class RunMetrics(BaseModel):
    tp: Optional[int] = None
    fp: Optional[int] = None
    fn: Optional[int] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1: Optional[float] = None
    fdr: Optional[float] = None

class JobResponse(BaseModel):
    id: str
    type: str
    status: str
    progress: float
    result: Optional[SweepResult | TransferResult | BenchmarkResult] = None
    error: Optional[str] = None
    created_at: str

class RunOut(BaseModel):
    id: str
    batch_id: Optional[str] = None
    created_at: str
    dataset: str
    mode: str
    method: str
    alpha: Optional[float] = None
    tau: float
    tau_source: str
    model_name: str
    metrics: RunMetrics
    runtime_ms: float
    n_links: int
