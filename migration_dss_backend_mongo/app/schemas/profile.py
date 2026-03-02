from pydantic import BaseModel, Field
from typing import List, Optional
from app.schemas.common import MongoOut

class ProfileCreate(BaseModel):
    age: int = Field(ge=10, le=100)
    gender: Optional[str] = Field(default=None, max_length=32)
    current_location: str = Field(min_length=2, max_length=128)
    target_country: str = Field(min_length=2, max_length=128)

    job_title: str = Field(min_length=2, max_length=128)
    industry: str = Field(min_length=2, max_length=128)
    experience_level: str = Field(min_length=2, max_length=64)
    language_proficiency: Optional[str] = Field(default=None, max_length=64)

    education_level: str = Field(min_length=1, max_length=128)

    skills: List[str] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=list)

    experience_years: int = Field(default=0, ge=0, le=60)

class ProfileOut(ProfileCreate, MongoOut):
    pass


class ProfileUpdate(BaseModel):
    age: Optional[int] = Field(default=None, ge=10, le=100)
    gender: Optional[str] = Field(default=None, max_length=32)
    current_location: Optional[str] = Field(default=None, min_length=2, max_length=128)
    target_country: Optional[str] = Field(default=None, max_length=128)

    job_title: Optional[str] = Field(default=None, max_length=128)
    industry: Optional[str] = Field(default=None, max_length=128)
    experience_level: Optional[str] = Field(default=None, max_length=64)
    language_proficiency: Optional[str] = Field(default=None, max_length=64)

    education_level: Optional[str] = Field(default=None, min_length=1, max_length=128)

    skills: Optional[List[str]] = None
    languages: Optional[List[str]] = None

    experience_years: Optional[int] = Field(default=None, ge=0, le=60)
