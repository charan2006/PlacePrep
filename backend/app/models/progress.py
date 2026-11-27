from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID


class UserProgressBase(BaseModel):
    topic: str
    subtopic: Optional[str] = None


class UserProgress(UserProgressBase):
    id: UUID
    user_id: UUID
    questions_attempted: int
    questions_solved: int
    total_time_seconds: int
    avg_time_seconds: float
    mastery_level: str
    last_practiced: Optional[datetime] = None
    streak_days: int
    max_streak_days: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProgressSummary(BaseModel):
    total_questions_attempted: int
    total_questions_solved: int
    overall_mastery: str
    topics: List[Dict[str, Any]]
    weekly_activity: List[Dict[str, Any]]
    streak_days: int
    max_streak_days: int