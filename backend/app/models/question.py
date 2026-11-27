from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID


class QuestionBase(BaseModel):
    company_id: Optional[UUID] = None
    role_id: Optional[UUID] = None
    topic: str
    subtopic: Optional[str] = None
    difficulty: str = Field(pattern="^(easy|medium|hard)$")
    type: str = Field(pattern="^(coding|system-design|behavioral|sql|mcq)$")
    title: str
    description: str
    constraints: Optional[str] = None
    examples: List[Dict[str, Any]] = Field(default_factory=list)
    starter_code: Dict[str, str] = Field(default_factory=dict)
    solution: Optional[str] = None
    explanation: Optional[str] = None
    time_limit_minutes: int = 30
    tags: List[str] = Field(default_factory=list)
    source: str = Field(default="seeded", pattern="^(seeded|ai-generated|community)$")
    verified: bool = False


class QuestionCreate(QuestionBase):
    pass


class Question(QuestionBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class QuestionSubmit(BaseModel):
    code: str
    language: str = "python"


class QuestionResponse(BaseModel):
    passed: bool
    passed_testcases: int
    total_testcases: int
    test_results: List[Dict[str, Any]]
    execution_time_ms: int
    memory_used_mb: float
    ai_feedback: Optional[str] = None