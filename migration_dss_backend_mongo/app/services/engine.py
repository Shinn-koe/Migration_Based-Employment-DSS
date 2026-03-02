from __future__ import annotations

import re
from statistics import median
from typing import Any, Dict

import httpx
import pandas as pd

from app.core.settings import settings
from app.services.salary import predict_salary_usd
from ml_engine.recommend import RecommendWeights, build_country_ranking, calculate_annual_living_expense

ENGINE_VERSION = "1.1.0-model-ranking"


def _norm(s: Any) -> str:
    return str(s or "").strip().lower()


def _to_float(x: Any) -> float | None:
    try:
        if x is None or str(x).strip() == "":
            return None
        return float(x)
    except Exception:
        return None


def _explode_skills(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        out = []
        for x in raw:
            out.extend(_explode_skills(x))
        return out
    return [x.strip() for x in re.split(r"[,;/|]+", str(raw)) if str(x).strip()]


def _visa_allowed(requirement: Any) -> bool:
    s = _norm(requirement)
    if not s:
        return True
    if s in {"-1", "none", "n/a"}:
        return True
    if any(k in s for k in ["visa-free", "visa free", "on arrival", "eta", "e-visa", "evisa"]):
        return True
    n = _to_float(requirement)
    if n is not None and n >= -1:
        return True
    return False


def _visa_requirement_to_score(requirement: Any) -> float:
    s = _norm(requirement)
    if not s:
        return 0.3
    if any(k in s for k in ["visa-free", "visa free"]):
        return 1.0
    if any(k in s for k in ["on arrival", "visa on arrival", "visa-on-arrival"]):
        return 0.7
    if any(k in s for k in ["e-visa", "e visa", "evisa", "eta"]):
        return 0.6
    if "required" in s:
        return 0.2

    n = _to_float(requirement)
    if n is not None:
        if n <= -1:
            return 1.0
        if n == 0:
            return 0.6
        if n > 0:
            return 0.2
    return 0.3


def _median_salary(rows: list[dict]) -> float | None:
    vals = [_to_float(r.get("salary_usd")) for r in rows]
    vals = [v for v in vals if v is not None and v > 0]
    if not vals:
        return None
    return float(median(vals))


def _target_country_summary(
    profile: Dict[str, Any],
    target_country: str,
    jobs: list[dict],
    living: list[dict],
    visa: list[dict],
    global_salary_med: float,
) -> dict[str, Any]:
    if not target_country:
        return {
            "country": None,
            "expected_salary_usd": None,
            "living_expense_usd_year": None,
            "remaining_balance_usd_year": None,
            "notes": ["target country not provided"],
        }

    profile_job_title = _norm(profile.get("job_title"))
    profile_industry = _norm(profile.get("industry"))
    profile_experience = _norm(profile.get("experience_level"))
    profile_education = _norm(profile.get("education_level"))
    profile_skills = {_norm(s) for s in profile.get("skills", []) if _norm(s)}

    jobs_target = [j for j in jobs if str(j.get("country") or "").strip().lower() == target_country]
    pool = jobs_target

    # Stepwise fallback keeps data available even if strict filters find nothing.
    if profile_job_title:
        t = [j for j in pool if profile_job_title in _norm(j.get("title"))]
        if t:
            pool = t
    if profile_industry:
        t = [j for j in pool if profile_industry == _norm(j.get("industry"))]
        if t:
            pool = t
    if profile_experience:
        t = [j for j in pool if profile_experience == _norm(j.get("experience_level"))]
        if t:
            pool = t
    if profile_education:
        t = [j for j in pool if profile_education == _norm(j.get("education_required"))]
        if t:
            pool = t
    if profile_skills:
        t = []
        for j in pool:
            s = {_norm(x) for x in _explode_skills(j.get("skills")) if _norm(x)}
            if s.intersection(profile_skills):
                t.append(j)
        if t:
            pool = t

    # Model-first salary prediction with dataset fallback.
    title_for_prediction = str(profile.get("job_title") or "").strip()
    if not title_for_prediction and pool:
        title_for_prediction = str(pool[0].get("title") or "").strip()
    model_pred = predict_salary_usd(
        job_title=title_for_prediction,
        country=target_country.title(),
        years_experience=profile.get("experience_years"),
    )
    expected_salary = model_pred.value_usd
    notes = []
    if expected_salary is not None:
        notes.append("salary source: model prediction")

    if expected_salary is None:
        expected_salary = _median_salary(pool)
        if expected_salary is not None:
            notes.append("salary fallback: filtered target-country median")
    if expected_salary is None:
        # Country-only fallback
        expected_salary = _median_salary(jobs_target)
        if expected_salary is not None:
            notes.append("salary fallback: target-country dataset average")
    if expected_salary is None and profile_job_title:
        # Job-title global fallback
        title_global = [j for j in jobs if profile_job_title in _norm(j.get("title"))]
        expected_salary = _median_salary(title_global)
        if expected_salary is not None:
            notes.append("salary fallback: global job-title average")
    if expected_salary is None:
        expected_salary = global_salary_med
        notes.append("salary fallback: global dataset average")

    lc = next((x for x in living if str(x.get("country") or "").strip().lower() == target_country), None)
    cost_idx = None
    if lc:
        cost_idx = _to_float(lc.get("cost_of_living_index") or lc.get("cost_index"))
    living_expense = 0.0
    if living:
        try:
            living_df = pd.DataFrame(living)
            living_expense = float(calculate_annual_living_expense(living_df, target_country))
        except Exception:
            living_expense = 0.0
    remaining = (expected_salary - living_expense) if expected_salary is not None else None
    visa_row = next(
        (
            v
            for v in visa
            if str(v.get("country") or "").strip().lower() == target_country
            and str(v.get("passport") or "").strip().lower() == _norm(profile.get("current_location"))
        ),
        None,
    )
    visa_req = visa_row.get("requirement") if visa_row else None
    visa_score = _visa_requirement_to_score(visa_req)

    return {
        "country": target_country.title(),
        "expected_salary_usd": round(expected_salary, 2) if expected_salary is not None else None,
        "living_expense_usd_year": round(living_expense, 2),
        "remaining_balance_usd_year": round(remaining, 2) if remaining is not None else None,
        "cost_of_living_index": round(cost_idx, 2) if cost_idx is not None else None,
        "visa_requirement": visa_req,
        "visa_score": round(visa_score, 4),
        "source_pool_size": len(pool),
        "notes": notes,
    }


def evaluate_local(profile: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
    jobs = context.get("jobs", [])
    living = context.get("living_cost", [])
    visa = context.get("visa_required", [])

    profile_country = profile.get("current_location")
    profile_job_title = _norm(profile.get("job_title"))
    profile_industry = _norm(profile.get("industry"))
    profile_experience = _norm(profile.get("experience_level"))
    profile_education = _norm(profile.get("education_level"))
    profile_skills = {_norm(s) for s in profile.get("skills", []) if _norm(s)}
    target_country = _norm(profile.get("target_country"))

    countries = sorted({str(j.get("country")).strip() for j in jobs if str(j.get("country") or "").strip()})
    global_salary_med = _median_salary(jobs) or 50000.0

    jobs_df = pd.DataFrame(jobs)
    living_df = pd.DataFrame(living)
    visa_df = pd.DataFrame(
        [
            {
                "Passport": v.get("passport"),
                "Destination": v.get("country"),
                "Requirement": v.get("requirement"),
            }
            for v in visa
        ]
    )
    ranking_map: dict[str, dict[str, Any]] = {}
    try:
        rank_df = build_country_ranking(
            jobs_df=jobs_df,
            cost_df=living_df,
            visa_df=visa_df,
            passport=str(profile_country or ""),
            jobs_country_col="country",
            weights=RecommendWeights(),
            cost_col="cost_of_living_index",
        )
        ranking_map = {
            str(r.get("country") or "").strip(): r
            for r in rank_df.to_dict(orient="records")
            if str(r.get("country") or "").strip()
        }
    except Exception:
        ranking_map = {}

    viable: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for country in countries:
        jobs_country = [j for j in jobs if str(j.get("country") or "").strip() == country]
        if not jobs_country:
            continue

        visa_row = next(
            (
                v
                for v in visa
                if str(v.get("country") or "").strip() == country
                and str(v.get("passport") or "").strip() == str(profile_country or "").strip()
            ),
            None,
        )
        visa_req = visa_row.get("requirement") if visa_row else None
        visa_blocked = bool(visa_row and not _visa_allowed(visa_req))

        title_pool = jobs_country
        if profile_job_title:
            title_pool = [j for j in jobs_country if profile_job_title in _norm(j.get("title"))]
        if not title_pool:
            title_pool = jobs_country

        match_title = 0
        match_industry = 0
        match_experience = 0
        match_education = 0
        match_skill = 0

        skill_hits = 0
        for row in title_pool:
            row_title = _norm(row.get("title"))
            row_ind = _norm(row.get("industry"))
            row_exp = _norm(row.get("experience_level"))
            row_edu = _norm(row.get("education_required"))
            row_skills = {_norm(s) for s in _explode_skills(row.get("skills")) if _norm(s)}

            if profile_job_title and profile_job_title in row_title:
                match_title += 1
            if profile_industry and profile_industry == row_ind:
                match_industry += 1
            if profile_experience and profile_experience == row_exp:
                match_experience += 1
            if profile_education and profile_education == row_edu:
                match_education += 1
            if profile_skills and row_skills:
                inter = row_skills.intersection(profile_skills)
                if inter:
                    match_skill += 1
                    skill_hits += len(inter)

        denom = max(len(title_pool), 1)
        title_ratio = match_title / denom if profile_job_title else 0
        industry_ratio = match_industry / denom if profile_industry else 0
        experience_ratio = match_experience / denom if profile_experience else 0
        education_ratio = match_education / denom if profile_education else 0
        skill_ratio = match_skill / denom if profile_skills else 0
        skill_density = min(1.0, (skill_hits / (denom * max(len(profile_skills), 1)))) if profile_skills else 0

        title_for_prediction = str(profile.get("job_title") or "").strip()
        if not title_for_prediction and title_pool:
            title_for_prediction = str(title_pool[0].get("title") or "").strip()
        model_pred = predict_salary_usd(
            job_title=title_for_prediction,
            country=country,
            years_experience=profile.get("experience_years"),
        )

        expected_salary = model_pred.value_usd
        salary_source = "salary model"
        if expected_salary is None:
            expected_salary = _median_salary(title_pool) or _median_salary(jobs_country) or global_salary_med
            salary_source = "dataset fallback"
        salary_norm = min(2.0, expected_salary / global_salary_med)

        lc = next((x for x in living if str(x.get("country") or "").strip() == country), None)
        cost_idx = None
        if lc:
            cost_idx = _to_float(lc.get("cost_of_living_index") or lc.get("cost_index"))
        cost_norm = 1.0 if cost_idx is None else max(0.0, min(1.2, cost_idx / 100))
        affordability = max(0.2, salary_norm / max(cost_norm, 0.2))

        target_bonus = 0.25 if target_country and target_country == _norm(country) else 0.0
        profile_signal_count = sum(
            [1 if profile_job_title else 0, 1 if profile_industry else 0, 1 if profile_experience else 0, 1 if profile_education else 0, 1 if profile_skills else 0]
        )
        profile_fit = (
            (title_ratio * 0.38)
            + (industry_ratio * 0.12)
            + (experience_ratio * 0.12)
            + (education_ratio * 0.08)
            + (skill_ratio * 0.22)
            + (skill_density * 0.08)
        )
        if profile_signal_count == 0:
            profile_fit = 0.4

        rank_row = ranking_map.get(country, {})
        model_final_score = _to_float(rank_row.get("final_score")) or 0.0
        model_visa_score = _to_float(rank_row.get("visa_score")) or (0.2 if visa_blocked else 0.3)
        model_salary_norm = _to_float(rank_row.get("salary_norm")) or 0.0
        model_cost_norm = _to_float(rank_row.get("cost_norm")) or 0.5

        score = (
            (model_final_score * 100.0)
            + (profile_fit * 12.0)
            + (target_bonus * 8.0)
        )
        if visa_blocked:
            score -= 25.0

        edus = [_norm(r.get("education_required")) for r in title_pool if _norm(r.get("education_required"))]
        common_edu = max(edus, key=edus.count) if edus else None
        all_skills = []
        for r in title_pool:
            all_skills.extend([_norm(s) for s in _explode_skills(r.get("skills")) if _norm(s)])
        top_skills = []
        if all_skills:
            counts: dict[str, int] = {}
            for s in all_skills:
                counts[s] = counts.get(s, 0) + 1
            top_skills = [k for k, _ in sorted(counts.items(), key=lambda x: x[1], reverse=True)[:6]]

        reasons = [
            f"profile fit {round(profile_fit * 100, 1)}%",
            f"expected salary ~${int(expected_salary):,}/year",
            f"cost-of-living index {round(cost_idx, 1) if cost_idx is not None else 'N/A'}",
            f"{len(title_pool)} matching jobs",
            f"salary source: {salary_source}",
            f"model score {round(model_final_score, 4)}",
        ]
        if target_bonus > 0:
            reasons.append("matches preferred target country")
        if visa_req not in (None, ""):
            reasons.append(f"visa: {visa_req}")
        if visa_blocked:
            reasons.append("visa constrained")

        sorted_by_salary = sorted(title_pool, key=lambda r: _to_float(r.get("salary_usd")) or 0)
        qn = max(1, len(sorted_by_salary) // 4)
        low_slice = sorted_by_salary[:qn]
        high_slice = sorted_by_salary[-qn:]
        low_med = _median_salary(low_slice) or expected_salary
        high_med = _median_salary(high_slice) or expected_salary

        rec = {
            "country": country,
            "sample_job_count": len(title_pool),
            "expected_salary_usd": round(expected_salary, 2),
            "salary_range_usd": {
                "min": round(low_med, 2),
                "max": round(high_med, 2),
            },
            "living_cost": lc,
            "visa_requirement": visa_req,
            "requirements": {
                "education": common_edu,
                "top_skills": top_skills,
                "experience_level": profile.get("experience_level") or None,
            },
            "indices": {
                "score": round(score, 2),
                "profile_fit": round(profile_fit, 4),
                "model_final_score": round(model_final_score, 6),
                "visa_score": round(model_visa_score, 4),
                "salary_norm": round(model_salary_norm, 4),
                "cost_norm": round(model_cost_norm, 4),
            },
            "notes": reasons,
            "reasoning": "; ".join(reasons[:3]),
        }
        viable.append(rec)

    viable_sorted = sorted(
        viable,
        key=lambda x: (float((x.get("indices") or {}).get("score", 0)), float(x.get("expected_salary_usd") or 0)),
        reverse=True,
    )
    top_5 = viable_sorted[:5]
    target_summary = _target_country_summary(profile, target_country, jobs, living, visa, global_salary_med)

    return {
        "profile_summary": {
            "age": profile.get("age"),
            "current_location": profile.get("current_location"),
            "target_country": profile.get("target_country"),
            "job_title": profile.get("job_title"),
            "industry": profile.get("industry"),
            "education_level": profile.get("education_level"),
            "skills_count": len(profile.get("skills", [])),
            "experience_years": profile.get("experience_years"),
            "experience_level": profile.get("experience_level"),
            "language_proficiency": profile.get("language_proficiency"),
        },
        "viable": viable_sorted,
        "rejected": rejected,
        "top_recommendations": top_5,
        "target_country_summary": target_summary,
        "engine_meta": {
            "version": ENGINE_VERSION,
            "mode": "local_recommendation_v1",
            "total_countries_considered": len(countries),
            "viable_count": len(viable_sorted),
        },
    }


async def evaluate_http(profile: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
    if not settings.ENGINE_HTTP_URL:
        raise RuntimeError("ENGINE_HTTP_URL must be set when ENGINE_MODE=http")
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(settings.ENGINE_HTTP_URL, json={"profile": profile, "context": context})
        response.raise_for_status()
        return response.json()


async def evaluate(profile: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
    mode = (settings.ENGINE_MODE or "local").lower()
    if mode == "http":
        return await evaluate_http(profile, context)
    return evaluate_local(profile, context)
