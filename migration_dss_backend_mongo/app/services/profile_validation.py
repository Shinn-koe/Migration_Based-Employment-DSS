from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase


def _norm(s: Any) -> str:
    return str(s or "").strip().lower()


def _explode_skills(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        out = []
        for x in raw:
            out.extend(_explode_skills(x))
        return out
    return [x.strip() for x in re.split(r"[,;/|]+", str(raw)) if x and str(x).strip()]


@dataclass
class ValidationCatalog:
    passports: dict[str, str]
    destinations: dict[str, str]
    job_titles: dict[str, str]
    industries: dict[str, str]
    experience_levels: dict[str, str]
    education_levels: dict[str, str]
    skills: dict[str, str]


async def _build_catalog(db: AsyncIOMotorDatabase) -> ValidationCatalog:
    passports = { _norm(x): str(x).strip() for x in await db.visa_required.distinct("passport") if str(x or "").strip() }
    destinations = { _norm(x): str(x).strip() for x in await db.jobs_it.distinct("country") if str(x or "").strip() }
    for x in await db.visa_required.distinct("country"):
        if str(x or "").strip():
            destinations[_norm(x)] = str(x).strip()
    for x in await db.living_cost.distinct("country"):
        if str(x or "").strip():
            destinations[_norm(x)] = str(x).strip()

    job_titles = { _norm(x): str(x).strip() for x in await db.jobs_it.distinct("title") if str(x or "").strip() }
    industries = { _norm(x): str(x).strip() for x in await db.jobs_it.distinct("industry") if str(x or "").strip() }
    experience_levels = { _norm(x): str(x).strip() for x in await db.jobs_it.distinct("experience_level") if str(x or "").strip() }
    education_levels = { _norm(x): str(x).strip() for x in await db.jobs_it.distinct("education_required") if str(x or "").strip() }

    skills: dict[str, str] = {}
    for raw in await db.jobs_it.distinct("skills"):
        for s in _explode_skills(raw):
            skills[_norm(s)] = s

    return ValidationCatalog(
        passports=passports,
        destinations=destinations,
        job_titles=job_titles,
        industries=industries,
        experience_levels=experience_levels,
        education_levels=education_levels,
        skills=skills,
    )


def _validate_choice(
    value: str | None,
    catalog: dict[str, str],
    field: str,
    *,
    required: bool = False,
) -> str | None:
    if value is None:
        if required:
            raise HTTPException(status_code=422, detail=f"{field} is required")
        return None
    v = str(value).strip()
    if not v:
        if required:
            raise HTTPException(status_code=422, detail=f"{field} is required")
        return None
    key = _norm(v)
    if key not in catalog:
        sample = ", ".join(sorted(list(catalog.values()))[:8])
        raise HTTPException(
            status_code=422,
            detail=f"Invalid {field}: '{value}'. Choose a value from dataset records. Sample values: {sample}",
        )
    return catalog[key]


def _match_optional_choice(value: str | None, catalog: dict[str, str]) -> str | None:
    if value is None:
        return None
    v = str(value).strip()
    if not v:
        return None
    k = _norm(v)
    if k in catalog:
        return catalog[k]

    # Soft matching for better UX: allow partial phrase mapping.
    candidates = [orig for key, orig in catalog.items() if (k in key or key in k)]
    if len(candidates) == 1:
        return candidates[0]
    return v


async def validate_and_normalize_profile(
    db: AsyncIOMotorDatabase, payload: dict[str, Any], *, partial: bool = False
) -> dict[str, Any]:
    catalog = await _build_catalog(db)
    out = dict(payload)

    if "current_location" in out or not partial:
        out["current_location"] = _validate_choice(
            out.get("current_location"),
            catalog.passports,
            "current_location",
            required=not partial,
        )
    if "target_country" in out or not partial:
        out["target_country"] = _validate_choice(
            out.get("target_country"),
            catalog.destinations,
            "target_country",
            required=not partial,
        )
    elif "target_country" in out:
        out["target_country"] = _match_optional_choice(out.get("target_country"), catalog.destinations)

    if "job_title" in out or not partial:
        out["job_title"] = _validate_choice(
            out.get("job_title"),
            catalog.job_titles,
            "job_title",
            required=not partial,
        )
    elif "job_title" in out:
        out["job_title"] = _match_optional_choice(out.get("job_title"), catalog.job_titles)

    if "industry" in out or not partial:
        out["industry"] = _validate_choice(
            out.get("industry"),
            catalog.industries,
            "industry",
            required=not partial,
        )
    elif "industry" in out:
        out["industry"] = _match_optional_choice(out.get("industry"), catalog.industries)

    if "experience_level" in out or not partial:
        out["experience_level"] = _validate_choice(
            out.get("experience_level"),
            catalog.experience_levels,
            "experience_level",
            required=not partial,
        )
    elif "experience_level" in out:
        out["experience_level"] = _match_optional_choice(out.get("experience_level"), catalog.experience_levels)
    if "education_level" in out or not partial:
        out["education_level"] = _validate_choice(
            out.get("education_level"), catalog.education_levels, "education_level", required=not partial
        )

    if "skills" in out:
        raw_skills = out.get("skills") or []
        normalized_skills = []
        for s in raw_skills:
            k = _norm(s)
            if k not in catalog.skills:
                sample = ", ".join(sorted(list(catalog.skills.values()))[:12])
                raise HTTPException(
                    status_code=422,
                    detail=f"Invalid skill: '{s}'. Choose skills from dataset records. Sample values: {sample}",
                )
            normalized_skills.append(catalog.skills[k])
        out["skills"] = normalized_skills

    if ("languages" in out) and out.get("languages") is None:
        out["languages"] = []

    return out
