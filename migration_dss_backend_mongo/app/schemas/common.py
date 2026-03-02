from pydantic import BaseModel, Field
from datetime import datetime

class MongoOut(BaseModel):
    id: str = Field(..., description="MongoDB ObjectId string")
    created_at: datetime