from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from datetime import datetime
from app.db.deps import db_dep
from app.schemas.profile import ProfileCreate, ProfileOut, ProfileUpdate
from app.services.profile_validation import validate_and_normalize_profile
from app.utils.bson import oid_str, str_oid

router = APIRouter(prefix="/profiles", tags=["profiles"])

@router.post("", response_model=ProfileOut)
async def create_profile(payload: ProfileCreate, db: AsyncIOMotorDatabase = Depends(db_dep)):
    doc = await validate_and_normalize_profile(db, payload.model_dump(), partial=False)
    doc["created_at"] = datetime.utcnow()
    res = await db.profiles.insert_one(doc)
    doc["id"] = oid_str(res.inserted_id)
    return doc

@router.get("", response_model=list[ProfileOut])
async def list_profiles(
    db: AsyncIOMotorDatabase = Depends(db_dep),
    limit: int = Query(default=50, ge=1, le=200),
    skip: int = Query(default=0, ge=0),
):
    cursor = db.profiles.find({}).sort("created_at", -1).skip(skip).limit(limit)
    out = []
    async for doc in cursor:
        doc["id"] = oid_str(doc.pop("_id"))
        out.append(doc)
    return out

@router.get("/{profile_id}", response_model=ProfileOut)
async def get_profile(profile_id: str, db: AsyncIOMotorDatabase = Depends(db_dep)):
    try:
        oid = str_oid(profile_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid profile id")

    doc = await db.profiles.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Profile not found")

    doc["id"] = oid_str(doc.pop("_id"))
    return doc


@router.patch("/{profile_id}", response_model=ProfileOut)
async def update_profile(profile_id: str, payload: ProfileUpdate, db: AsyncIOMotorDatabase = Depends(db_dep)):
    try:
        oid = str_oid(profile_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid profile id")

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    updates = await validate_and_normalize_profile(db, updates, partial=True)

    res = await db.profiles.update_one({"_id": oid}, {"$set": updates})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Profile not found")

    doc = await db.profiles.find_one({"_id": oid})
    doc["id"] = oid_str(doc.pop("_id"))
    return doc


@router.delete("/{profile_id}")
async def delete_profile(profile_id: str, db: AsyncIOMotorDatabase = Depends(db_dep)):
    try:
        oid = str_oid(profile_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid profile id")

    res = await db.profiles.delete_one({"_id": oid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Profile not found")

    return {"status": "deleted", "id": profile_id}
