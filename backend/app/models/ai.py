from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from uuid import UUID


class ResumeAnalysis(BaseModel):
    skills: List[str]
    experience_years: Optional[float] = None
    tech_stack: List[str]
    projects: List[Dict[str, Any]]
    education: List[Dict[str, Any]]
    keywords: List[str]
    gaps: List[str]


class JDAnalysis(BaseModel):
    required_skills: List[str]
    preferred_skills: List[str]
    experience_level: str
    role_type: str
    keywords: List[str]
    topics: List[str]


class QuestionGenerationRequest(BaseModel):
    company_id: Optional[UUID] = None
    role_id: Optional[UUID] = None
    topic: str
    subtopic: Optional[str] = None
    difficulty: str = Field(pattern="^(easy|medium|hard)$")
    type: str = Field(pattern="^(coding|system-design|behavioral|sql|mcq)$")
    count: int = 1
    context: Optional[Dict[str, Any]] = None


class CodeFeedbackRequest(BaseModel):
    question_id: UUID
    user_code: str
    language: str
    test_results: List[Dict[str, Any]]


class CodeFeedbackResponse(BaseModel):
    correctness: str
    time_complexity: Optional[str] = None
    space_complexity: Optional[str] = None
    suggestions: List[str]
    alternative_approach: Optional[str] = None
    edge_cases_missed: List[str]


class CompanyResolveRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class RoleSearchRequest(BaseModel):
    company_id: Optional[UUID] = None
    company_name: Optional[str] = None
    query: str = Field(default="", max_length=200)


class RoleResolveRequest(BaseModel):
    company_id: UUID
    title: str = Field(min_length=1, max_length=200)
    level: Optional[str] = Field(
        None, pattern="^(intern|junior|mid|senior|staff|principal)$"
    )
    focus_areas: Optional[List[str]] = None
