from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import Optional, Any
import re
from app.db.deps import db_dep
from app.utils.bson import oid_str

def format_job(doc: dict) -> dict:
    # doc keys are already lower-case because loader normalizes headers
    # and we renamed job_title->title, company_location->country, required_skills->skills

    skills_raw = doc.get("skills")

    # Convert skills to list if it's a string like "SQL, Excel, Python"
    skills_list = []
    if isinstance(skills_raw, str):
        skills_list = [s.strip() for s in skills_raw.split(",") if s.strip()]
    elif isinstance(skills_raw, list):
        skills_list = skills_raw
    else:
        skills_list = []

    return {
        "job_id": doc.get("job_id"),
        "title": doc.get("title"),
        "country": doc.get("country"),
        "salary_usd": doc.get("salary_usd"),
        "skills": skills_list,

        # keep useful extra fields (optional)
        "experience_level": doc.get("experience_level"),
        "employment_type": doc.get("employment_type"),
        "education_required": doc.get("education_required"),
        "years_experience": doc.get("years_experience"),
        "industry": doc.get("industry"),
        "posting_date": doc.get("posting_date"),
        "salary_currency": doc.get("salary_currency"),
        "company_size": doc.get("company_size"),
    }

router = APIRouter(tags=["datasets"])

@router.get("/datasets/summary")
async def dataset_summary(db: AsyncIOMotorDatabase = Depends(db_dep)):
    return {
        "jobs_it": await db.jobs_it.count_documents({}),
        "living_cost": await db.living_cost.count_documents({}),
        "visa_required": await db.visa_required.count_documents({}),
    }

@router.get("/jobs/it")
async def list_it_jobs(
    db: AsyncIOMotorDatabase = Depends(db_dep),
    country: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    skip: int = Query(default=0, ge=0),
):
    filt: dict[str, Any] = {}
    if country:
        filt["country"] = country
    if q:
        filt["$or"] = [
            {"title": {"$regex": q, "$options": "i"}},
            {"skills": {"$regex": q, "$options": "i"}},
            {"industry": {"$regex": q, "$options": "i"}},
        ]
    cursor = db.jobs_it.find(filt).skip(skip).limit(limit)
    out = []
    async for doc in cursor:
        doc.pop("_id", None)          # remove mongo internal id
        out.append(format_job(doc))   # return clean shape
    return out


@router.get("/jobs/it/titles")
async def list_it_job_titles(db: AsyncIOMotorDatabase = Depends(db_dep)):
    titles = await db.jobs_it.distinct("title")
    clean = sorted({str(t).strip() for t in titles if t and str(t).strip()})
    return clean


@router.get("/jobs/it/industries")
async def list_it_industries(db: AsyncIOMotorDatabase = Depends(db_dep)):
    industries = await db.jobs_it.distinct("industry")
    clean = sorted({str(i).strip() for i in industries if i and str(i).strip()})
    return clean


@router.get("/jobs/it/experience-levels")
async def list_it_experience_levels(db: AsyncIOMotorDatabase = Depends(db_dep)):
    levels = await db.jobs_it.distinct("experience_level")
    clean = sorted({str(l).strip() for l in levels if l and str(l).strip()})
    return clean


@router.get("/jobs/it/education-levels")
async def list_it_education_levels(db: AsyncIOMotorDatabase = Depends(db_dep)):
    raw_levels = await db.jobs_it.distinct("education_required")
    clean = sorted({str(x).strip() for x in raw_levels if x and str(x).strip()})
    return clean


@router.get("/jobs/it/skills")
async def list_it_skills(db: AsyncIOMotorDatabase = Depends(db_dep)):
    raw_values = await db.jobs_it.distinct("skills")
    unique = set()

    for raw in raw_values:
        if raw is None:
            continue
        if isinstance(raw, list):
            items = raw
        else:
            items = re.split(r"[,;/|]+", str(raw))
        for item in items:
            s = str(item).strip()
            if s:
                unique.add(s)

    return sorted(unique)

@router.get("/living-cost")
async def list_living_cost(
    db: AsyncIOMotorDatabase = Depends(db_dep),
    country: Optional[str] = Query(default=None),
    limit: int = Query(default=200, ge=1, le=500),
):
    filt = {"country": country} if country else {}
    cursor = db.living_cost.find(filt).limit(limit)
    out = []
    async for doc in cursor:
        doc["id"] = oid_str(doc.pop("_id"))
        out.append(doc)
    return out

@router.get("/visa")
async def list_visa(
    db: AsyncIOMotorDatabase = Depends(db_dep),
    passport: Optional[str] = Query(default=None),
    destination: Optional[str] = Query(default=None),
    limit: int = Query(default=200, ge=1, le=500),
):
    filt: dict[str, Any] = {}
    if passport:
        filt["passport"] = passport
    if destination:
        filt["country"] = destination  # because we renamed destination -> country

    cursor = db.visa_required.find(filt).limit(limit)
    out = []
    async for doc in cursor:
        doc["id"] = oid_str(doc.pop("_id"))
        out.append(doc)
    return out
