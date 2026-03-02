from pydantic import BaseModel, Field
from typing import Any, Dict, Optional, Literal
from app.schemas.common import MongoOut

class RunCreate(BaseModel):
    profile_id: str
    overrides: Dict[str, Any] = Field(default_factory=dict)

class RunOut(MongoOut):
    profile_id: str
    engine_version: str
    status: str
    error_message: Optional[str] = None
    input_snapshot: Dict[str, Any]
    result: Optional[Dict[str, Any]] = None


class RunUpdate(BaseModel):
    status: Optional[Literal["success", "failed"]] = None
    error_message: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
