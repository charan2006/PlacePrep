from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID


class MockExamBase(BaseModel):
    program_id: Optional[UUID] = None
    time_limit_minutes: int = 120


class MockExamCreate(MockExamBase):
    # Unbounded before: 0/negative produced a zero-sized range in
    # list_questions (an empty exam), and absurd values silently created a
    # short exam.
    question_count: int = Field(default=10, ge=1, le=50)


class ExamAnswerSubmit(BaseModel):
    question_id: UUID
    user_code: str
    language: str = "python"
    time_spent_seconds: int = 0


class MockExam(MockExamBase):
    id: UUID
    user_id: UUID
    status: str
    questions: List[UUID]
    question_order: List[UUID]
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    score: Dict[str, Any]
    overall_score: Optional[float] = None
    feedback: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ExamAttemptBase(BaseModel):
    question_id: UUID
    language: str = "python"


class ExamAttemptCreate(ExamAttemptBase):
    exam_id: UUID
    user_code: str


class ExamAttempt(ExamAttemptBase):
    id: UUID
    exam_id: UUID
    user_code: str
    passed: bool
    passed_testcases: int
    total_testcases: int
    test_results: List[Dict[str, Any]]
    time_spent_seconds: int
    submitted_at: datetime

    class Config:
        from_attributes = True


class ExamResults(BaseModel):
    exam_id: UUID
    overall_score: float
    topic_scores: Dict[str, float]
    total_questions: int
    passed_questions: int
    time_taken_minutes: float
    feedback: str
    strengths: List[str]
    weaknesses: List[str]
    recommendations: List[str]