from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from datetime import datetime
from app.db.deps import db_dep
from app.utils.bson import oid_str, str_oid
from app.schemas.run import RunCreate, RunOut, RunUpdate
from app.services.engine import evaluate, ENGINE_VERSION
from app.services.insights import build_insights

router = APIRouter(prefix="/runs", tags=["runs"])

@router.post("", response_model=RunOut)
async def create_run(payload: RunCreate, db: AsyncIOMotorDatabase = Depends(db_dep)):
    # 1) Load profile
    try:
        profile_oid = str_oid(payload.profile_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid profile id")

    profile = await db.profiles.find_one({"_id": profile_oid})
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    profile_out = dict(profile)
    profile_out["id"] = oid_str(profile_out.pop("_id"))

    # 2) Load dataset context (limits to keep it fast)
    jobs, living, visa = [], [], []
    async for d in db.jobs_it.find({}).limit(3000):
        d["id"] = oid_str(d.pop("_id"))
        jobs.append(d)
    async for d in db.living_cost.find({}).limit(2000):
        d["id"] = oid_str(d.pop("_id"))
        living.append(d)
    async for d in db.visa_required.find({}).limit(2000):
        d["id"] = oid_str(d.pop("_id"))
        visa.append(d)

    input_snapshot = {
        "profile": profile_out,
        "overrides": payload.overrides,
        "context_counts": {"jobs": len(jobs), "living_cost": len(living), "visa": len(visa)},
    }

    # 3) Create run
    run_doc = {
        "created_at": datetime.utcnow(),
        "profile_id": payload.profile_id,
        "engine_version": ENGINE_VERSION,
        "status": "success",
        "error_message": None,
        "input_snapshot": input_snapshot,
        "result": None,
    }
    res = await db.runs.insert_one(run_doc)
    run_id = res.inserted_id

    # 4) Evaluate and store
    try:
        result = await evaluate(profile_out, {"jobs": jobs, "living_cost": living, "visa_required": visa})
        preferred = profile_out.get("target_country")
        result["insights"] = build_insights(result, preferred_country=preferred)
        await db.runs.update_one({"_id": run_id}, {"$set": {"result": result, "status": "success"}})
        run_doc["result"] = result
    except Exception as e:
        await db.runs.update_one({"_id": run_id}, {"$set": {"status": "failed", "error_message": str(e)}})
        run_doc["status"] = "failed"
        run_doc["error_message"] = str(e)

    run_doc["id"] = oid_str(run_id)
    return run_doc


@router.get("", response_model=list[RunOut])
async def list_runs(
    db: AsyncIOMotorDatabase = Depends(db_dep),
    profile_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    skip: int = Query(default=0, ge=0),
):
    filt = {"profile_id": profile_id} if profile_id else {}
    cursor = db.runs.find(filt).sort("created_at", -1).skip(skip).limit(limit)
    out = []
    async for doc in cursor:
        doc["id"] = oid_str(doc.pop("_id"))
        out.append(doc)
    return out


@router.get("/{run_id}", response_model=RunOut)
async def get_run(run_id: str, db: AsyncIOMotorDatabase = Depends(db_dep)):
    try:
        oid = str_oid(run_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid run id")

    doc = await db.runs.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Run not found")

    doc["id"] = oid_str(doc.pop("_id"))
    return doc


@router.patch("/{run_id}", response_model=RunOut)
async def update_run(run_id: str, payload: RunUpdate, db: AsyncIOMotorDatabase = Depends(db_dep)):
    try:
        oid = str_oid(run_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid run id")

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    res = await db.runs.update_one({"_id": oid}, {"$set": updates})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Run not found")

    doc = await db.runs.find_one({"_id": oid})
    doc["id"] = oid_str(doc.pop("_id"))
    return doc


@router.delete("/{run_id}")
async def delete_run(run_id: str, db: AsyncIOMotorDatabase = Depends(db_dep)):
    try:
        oid = str_oid(run_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid run id")

    res = await db.runs.delete_one({"_id": oid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Run not found")

    return {"status": "deleted", "id": run_id}
