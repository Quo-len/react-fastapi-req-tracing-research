from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from datetime import datetime

class UserBase(BaseModel):
    username: str

class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=72)

class UserOut(UserBase):
    id: str = Field(alias="_id")
    is_active: bool

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None

class ProjectCreate(ProjectBase):
    pass

class ProjectOut(ProjectBase):
    id: str = Field(alias="_id")
    owner_id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

class RequirementBase(BaseModel):
    custom_id: str
    text: str
    file_name: Optional[str] = "manual"
    component: Optional[str] = "Загальні"
    category: Optional[str] = "Functional"
    priority: Optional[str] = "Medium"
    structured_data: Optional[str] = None
    parent_id: Optional[str] = None
    version: Optional[str] = "1.0.0"

class RequirementCreate(RequirementBase):
    project_id: str

class RequirementUpdate(BaseModel):
    custom_id: Optional[str] = None
    text: Optional[str] = None
    component: Optional[str] = None
    structured_data: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[str] = None

class RequirementOut(RequirementBase):
    id: str = Field(alias="_id")
    project_id: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

class LinkBase(BaseModel):
    source_id: str
    target_id: str
    similarity_score: float = 1.0
    method: Optional[str] = "Manual"
    is_manual: bool = False
    is_applied: bool = False
    experiment_id: Optional[str] = None
    project_id: Optional[str] = None

class LinkCreate(LinkBase):
    pass

class LinkOut(LinkBase):
    id: str = Field(alias="_id")
    source_id: str
    target_id: str
    similarity_score: float
    method: str
    is_manual: bool
    is_applied: bool
    experiment_id: Optional[str]
    project_id: str

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

class ExperimentBase(BaseModel):
    method: str
    threshold: float
    alpha: Optional[float] = 0.60

class ExperimentCreate(ExperimentBase):
    project_id: str
    execution_time: float

class ExperimentOut(ExperimentBase):
    id: str = Field(alias="_id")
    project_id: str
    method: str
    threshold: float
    alpha: Optional[float] = 0.60
    is_outdated: Optional[bool] = False
    execution_time: float
    precision: Optional[float] = 0.0
    recall: Optional[float] = 0.0
    f1: Optional[float] = 0.0
    fdr: Optional[float] = 0.0
    tp: Optional[int] = 0
    fp: Optional[int] = 0
    fn: Optional[int] = 0
    tn: Optional[int] = 0
    created_at: datetime
    link_count: Optional[int] = 0
    links: Optional[List[LinkOut]] = None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class SimulateCandidateOut(BaseModel):
    requirement_id: str
    id: Optional[str] = None
    custom_id: str
    text: str
    component: Optional[str] = "Загальні"
    similarity_score: float
    bert_score: float = 0.0
    struct_score: float = 0.0
    direct_ent: float = 0.0
    guard_link: float = 0.0
    details: Optional[dict] = None

    def model_post_init(self, __context: Any) -> None:
        if not self.id:
            self.id = self.requirement_id

class SimulateRequest(BaseModel):
    text: str
    threshold: float = 0.42
    alpha: float = 0.60
    mode: Optional[str] = "add"  # "add" | "modify"
    target_requirement_id: Optional[str] = None
    component: Optional[str] = "Загальні"
    method: Optional[str] = "hybrid_bert_aoc"

class SimulateResponse(BaseModel):
    affected_requirements: List[str]
    candidates: List[SimulateCandidateOut] = []
    affected_count: int
    total_requirements: int
    reduction_percentage: float
    mode: str = "add"
    target_requirement_id: Optional[str] = None
    method: str = "hybrid_bert_aoc"
    threshold: float = 0.42
    alpha: float = 0.60
