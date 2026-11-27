from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from uuid import UUID


class ProfileBase(BaseModel):
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    target_company: Optional[str] = None
    target_role: Optional[str] = None
    resume_text: Optional[str] = None
    jd_text: Optional[str] = None
    experience_level: Optional[str] = Field(None, pattern=r"^(fresher|1-3|3-5|5\+)$")


class ProfileCreate(ProfileBase):
    pass


class ProfileUpdate(ProfileBase):
    pass


class Profile(ProfileBase):
    is_admin: bool = False
    id: UUID
    email: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
