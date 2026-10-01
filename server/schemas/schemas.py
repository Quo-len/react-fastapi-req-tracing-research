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
    file_name: str
    category: Optional[str] = "Functional"
    priority: Optional[str] = "Medium"
    structured_data: Optional[str] = None
    parent_id: Optional[str] = None
    version: Optional[str] = "1.0.0"

class RequirementCreate(RequirementBase):
    project_id: str

class RequirementOut(RequirementBase):
    id: str = Field(alias="_id")
    project_id: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

class LinkBase(BaseModel):
    source_id: str
    target_id: str
    similarity_score: float
    method: str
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

class ExperimentCreate(ExperimentBase):
    project_id: str
    execution_time: float

class ExperimentOut(ExperimentBase):
    id: str = Field(alias="_id")
    project_id: str
    method: str
    threshold: float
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
