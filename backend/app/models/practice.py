from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID


class PracticeSessionBase(BaseModel):
    question_id: UUID
    module_id: Optional[UUID] = None
    language: str = "python"


class PracticeSessionCreate(PracticeSessionBase):
    pass


class PracticeSessionUpdate(BaseModel):
    user_code: Optional[str] = None
    language: Optional[str] = None
    status: Optional[str] = Field(None, pattern="^(attempted|solved|skipped|in-progress)$")
    time_spent_seconds: Optional[int] = None
    passed_testcases: Optional[int] = None
    total_testcases: Optional[int] = None
    test_results: Optional[List[Dict[str, Any]]] = None
    ai_feedback: Optional[str] = None


class PracticeSubmit(BaseModel):
    code: str
    language: str = "python"
    time_spent_seconds: int = 0


class PracticeSession(PracticeSessionBase):
    id: UUID
    user_id: UUID
    status: str
    user_code: Optional[str] = None
    time_spent_seconds: int
    passed_testcases: int
    total_testcases: int
    test_results: List[Dict[str, Any]]
    ai_feedback: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True