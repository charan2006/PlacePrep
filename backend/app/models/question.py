from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID


def clean_starter_code(value: Any) -> Dict[str, str]:
    """Drop unfilled languages from AI-authored starter code.

    The prompts ask for {"python": "...", "javascript": "..."} and models emit
    null for every language they skip, which made Dict[str, str] reject the
    whole question.
    """
    if not isinstance(value, dict):
        return {}
    cleaned: Dict[str, str] = {}
    for key, code in value.items():
        if code is None:
            continue
        if isinstance(code, str):
            text = code
        elif isinstance(code, (int, float, bool)):
            text = str(code)
        else:
            # Nested structures are not usable as source code.
            continue
        if text.strip():
            cleaned[str(key)] = text
    return cleaned


def _as_optional_str(value: Any) -> Optional[str]:
    """AI returns lists/dicts for fields documented as 'string or null'."""
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        parts = [str(v).strip() for v in value if str(v).strip()]
        return "\n".join(parts) or None
    if isinstance(value, dict):
        return str(value)
    return str(value)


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

    @field_validator("starter_code", mode="before")
    @classmethod
    def _coerce_starter_code(cls, value: Any) -> Dict[str, str]:
        return clean_starter_code(value)

    @field_validator("constraints", "solution", "explanation", mode="before")
    @classmethod
    def _coerce_optional_text(cls, value: Any) -> Optional[str]:
        return _as_optional_str(value)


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