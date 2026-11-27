from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
from datetime import datetime
from uuid import UUID


class CompanyBase(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    interview_process: dict = Field(default_factory=dict)
    known_topics: List[str] = Field(default_factory=list)
    difficulty_calibration: dict = Field(default_factory=dict)
    website_url: Optional[str] = None
    logo_url: Optional[str] = None
    is_active: bool = True


class CompanyCreate(CompanyBase):
    pass


class Company(CompanyBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CompanyResearch(BaseModel):
    """Real-world company facts resolved via web search + LLM."""

    is_real: bool = True
    canonical_name: str
    industry: Optional[str] = None
    hq: Optional[str] = None
    website_url: Optional[str] = None
    description: Optional[str] = None
    interview_process: Dict[str, Any] = Field(default_factory=dict)
    known_topics: List[str] = Field(default_factory=list)
    difficulty_calibration: Dict[str, Any] = Field(default_factory=dict)
    sources: List[str] = Field(default_factory=list)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class CompanySearchResult(BaseModel):
    company: Company
    research: CompanyResearch
    is_new: bool = False


class RoleBase(BaseModel):
    title: str
    level: str = Field(pattern="^(intern|junior|mid|senior|staff|principal)$")
    focus_areas: List[str] = Field(default_factory=list)
    description: Optional[str] = None


class RoleCreate(RoleBase):
    company_id: UUID


class Role(RoleBase):
    id: UUID
    company_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RoleSuggestion(BaseModel):
    title: str
    level: str = Field(default="mid", pattern="^(intern|junior|mid|senior|staff|principal)$")
    focus_areas: List[str] = Field(default_factory=list)
    description: Optional[str] = None
