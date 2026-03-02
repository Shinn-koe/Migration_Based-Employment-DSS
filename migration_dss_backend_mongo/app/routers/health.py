from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.db.deps import db_dep

router = APIRouter(tags=["health"])

@router.get("/health")
async def health(db: AsyncIOMotorDatabase = Depends(db_dep)):
    try:
        await db.command("ping")
        return {"status": "ok", "db": "ok"}
    except Exception:
        return {"status": "degraded", "db": "error"}