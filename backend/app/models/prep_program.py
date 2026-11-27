from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID


class PrepProgramBase(BaseModel):
    company_id: Optional[UUID] = None
    role_id: Optional[UUID] = None
    total_weeks: int = 8
    focus_areas: Dict[str, Any] = Field(default_factory=dict)
    generated_by: str = "ai"
    # Optional free-text overrides used when resolving real-world targets
    company_name: Optional[str] = None
    role_title: Optional[str] = None


class PrepProgramCreate(PrepProgramBase):
    pass


class PrepProgram(PrepProgramBase):
    id: UUID
    user_id: UUID
    status: str
    current_week: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PrepModuleBase(BaseModel):
    week_number: int
    title: str
    description: Optional[str] = None
    topics: List[str] = Field(default_factory=list)
    learning_objectives: List[str] = Field(default_factory=list)
    estimated_hours: int = 10


class PrepModuleCreate(PrepModuleBase):
    program_id: UUID


class PrepModule(PrepModuleBase):
    id: UUID
    program_id: UUID
    status: str
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ModuleQuestionBase(BaseModel):
    order_index: int = 0
    is_required: bool = True


class ModuleQuestionCreate(ModuleQuestionBase):
    module_id: UUID
    question_id: UUID


class ModuleQuestion(ModuleQuestionBase):
    id: UUID
    module_id: UUID
    question_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True