from __future__ import annotations

"""
Post-hoc insight + explanation layer.

This module intentionally does NOT change scoring logic.
It reads the engine output and produces:
  - faithful score breakdown (using the same model weights)
  - "why suggested" and "why lower" reasons
  - comparisons (preferred vs #1, and within top-5)
  - simple "preset" re-rankings (salary-first, visa-first, budget-first)

Designed for fast, safe integration under deadlines.
"""

from dataclasses import asdict
from typing import Any, Dict, List, Optional, Tuple

from ml_engine.recommend import RecommendWeights


def _norm(s: Any) -> str:
    return str(s or "").strip().lower()


def _title(s: Any) -> str:
    t = str(s or "").strip()
    return t.title() if t else t


def _f(x: Any, default: float = 0.0) -> float:
    try:
        if x is None or str(x).strip() == "":
            return default
        return float(x)
    except Exception:
        return default


def _median(vals: List[float]) -> float:
    vals = sorted([v for v in vals if v is not None])
    if not vals:
        return 0.0
    n = len(vals)
    mid = n // 2
    if n % 2 == 1:
        return float(vals[mid])
    return float((vals[mid - 1] + vals[mid]) / 2.0)


def _get_cost_index(rec: Dict[str, Any]) -> Optional[float]:
    lc = rec.get("living_cost")
    if not isinstance(lc, dict):
        return None
    idx = lc.get("cost_of_living_index")
    if idx is None:
        idx = lc.get("cost_index")
    try:
        return float(idx)
    except Exception:
        return None


def _estimate_annual_living_expense_usd(cost_index: Optional[float], multiplier: float = 50.0) -> Optional[float]:
    """Match ml_engine.recommend.calculate_annual_living_expense default multiplier."""
    if cost_index is None:
        return None
    return float(cost_index) * float(multiplier) * 12.0


def _visa_constrained(rec: Dict[str, Any]) -> bool:
    notes = rec.get("notes") or []
    if isinstance(notes, list) and any("visa constrained" in _norm(n) for n in notes):
        return True
    return False


def _matches_target(rec: Dict[str, Any]) -> bool:
    notes = rec.get("notes") or []
    if isinstance(notes, list) and any("matches preferred target country" in _norm(n) for n in notes):
        return True
    return False


def _score_breakdown(rec: Dict[str, Any], weights: RecommendWeights) -> Dict[str, Any]:
    idx = rec.get("indices") or {}
    salary_norm = _f(idx.get("salary_norm"), 0.0)
    cost_norm = _f(idx.get("cost_norm"), 0.5)
    visa_score = _f(idx.get("visa_score"), 0.3)
    model_final = _f(idx.get("model_final_score"), 0.0)
    profile_fit = _f(idx.get("profile_fit"), 0.0)

    # Faithful (model-only) contributions (scaled to the same 0..100 that engine uses)
    salary_contrib = weights.salary * salary_norm * 100.0
    cost_contrib = weights.cost * (1.0 - cost_norm) * 100.0
    visa_contrib = weights.visa * visa_score * 100.0
    model_total = model_final * 100.0

    # Engine adds profile-fit and bonuses on top of model score
    profile_contrib = profile_fit * 12.0
    target_contrib = 8.0 if _matches_target(rec) else 0.0
    visa_penalty = -25.0 if _visa_constrained(rec) else 0.0

    approx_total = model_total + profile_contrib + target_contrib + visa_penalty

    return {
        "engine_score": _f(idx.get("score"), 0.0),
        "approx_engine_score": round(approx_total, 2),
        "model": {
            "final_score": round(model_final, 6),
            "weights": asdict(weights),
            "components_0_to_100": {
                "salary": round(salary_contrib, 2),
                "cost": round(cost_contrib, 2),
                "visa": round(visa_contrib, 2),
            },
        },
        "engine_adjustments_0_to_100": {
            "profile_fit": round(profile_contrib, 2),
            "target_bonus": round(target_contrib, 2),
            "visa_penalty": round(visa_penalty, 2),
        },
        "raw_indices": {
            "salary_norm": round(salary_norm, 4),
            "cost_norm": round(cost_norm, 4),
            "visa_score": round(visa_score, 4),
            "profile_fit": round(profile_fit, 4),
        },
    }


def _top_drivers(breakdown: Dict[str, Any], top_k: int = 2) -> List[Tuple[str, float]]:
    comps = breakdown.get("model", {}).get("components_0_to_100", {})
    adj = breakdown.get("engine_adjustments_0_to_100", {})
    parts = {
        "salary": _f(comps.get("salary")),
        "affordability": _f(comps.get("cost")),
        "visa": _f(comps.get("visa")),
        "profile_fit": _f(adj.get("profile_fit")),
        "target_bonus": _f(adj.get("target_bonus")),
    }
    items = [(k, v) for k, v in parts.items() if abs(v) > 0.01]
    items.sort(key=lambda x: x[1], reverse=True)
    return items[:top_k]


def _tags_for_country(rec: Dict[str, Any], breakdown: Dict[str, Any], top5_stats: Dict[str, float]) -> List[str]:
    tags: List[str] = []
    salary = _f(rec.get("expected_salary_usd"), 0.0)
    job_count = int(rec.get("sample_job_count") or 0)
    cost_idx = _get_cost_index(rec)
    visa_con = _visa_constrained(rec)
    visa_score = _f((rec.get("indices") or {}).get("visa_score"), 0.3)

    if salary >= top5_stats.get("salary_p75", 0.0):
        tags.append("High income")
    if cost_idx is not None and cost_idx <= top5_stats.get("cost_p25", 1e9):
        tags.append("More affordable")
    if job_count >= top5_stats.get("jobs_p75", 0):
        tags.append("More opportunities")
    if visa_score >= top5_stats.get("visa_p75", 1.0):
        tags.append("Visa-friendly")
    if visa_con:
        tags.append("Visa constrained")

    drivers = [d[0] for d in _top_drivers(breakdown, top_k=2)]
    if "profile_fit" in drivers:
        tags.append("Strong profile match")
    return tags[:5]


def _why_suggested(country: str, rec: Dict[str, Any], breakdown: Dict[str, Any]) -> List[str]:
    idx = rec.get("indices") or {}
    drivers = _top_drivers(breakdown, top_k=3)

    phr = {
        "salary": "high salary potential",
        "affordability": "good affordability (cost vs income)",
        "visa": "better visa accessibility",
        "profile_fit": "strong match to your profile",
        "target_bonus": "matches your preferred target country",
    }
    bullets = []
    for k, v in drivers:
        bullets.append(f"{phr.get(k, k)} (impact ~{round(v, 1)} points)")

    salary = rec.get("expected_salary_usd")
    jobs = rec.get("sample_job_count")
    visa_score = idx.get("visa_score")
    if salary is not None:
        bullets.append(f"estimated salary ~${int(float(salary)):,}/year")
    if jobs is not None:
        bullets.append(f"{int(jobs)} matching jobs in dataset")
    if visa_score is not None:
        bullets.append(f"visa score {round(_f(visa_score), 2)}")

    seen = set()
    out = []
    for b in bullets:
        k = b.strip().lower()
        if k and k not in seen:
            seen.add(k)
            out.append(b)
    return out[:5]


def _why_lower_than_top1(rec: Dict[str, Any], top1: Dict[str, Any]) -> List[str]:
    if not rec or not top1:
        return []
    if _norm(rec.get("country")) == _norm(top1.get("country")):
        return []

    w = RecommendWeights()
    b = _score_breakdown(rec, w)
    t = _score_breakdown(top1, w)

    diffs = {
        "salary": _f(t["model"]["components_0_to_100"]["salary"]) - _f(b["model"]["components_0_to_100"]["salary"]),
        "affordability": _f(t["model"]["components_0_to_100"]["cost"]) - _f(b["model"]["components_0_to_100"]["cost"]),
        "visa": _f(t["model"]["components_0_to_100"]["visa"]) - _f(b["model"]["components_0_to_100"]["visa"]),
        "profile_fit": _f(t["engine_adjustments_0_to_100"]["profile_fit"]) - _f(b["engine_adjustments_0_to_100"]["profile_fit"]),
        "visa_penalty": _f(t["engine_adjustments_0_to_100"]["visa_penalty"]) - _f(b["engine_adjustments_0_to_100"]["visa_penalty"]),
    }
    ranked = sorted(diffs.items(), key=lambda x: x[1], reverse=True)
    phr = {
        "salary": "lower salary signal",
        "affordability": "weaker affordability (higher cost relative to income)",
        "visa": "lower visa accessibility",
        "profile_fit": "weaker match to your profile",
        "visa_penalty": "visa constraint penalty",
    }
    out = []
    for k, d in ranked:
        if d > 1.0:
            out.append(f"{phr.get(k, k)} vs #1 (≈{round(d, 1)} points)")
        if len(out) >= 3:
            break
    return out


def _top5_stats(top5: List[Dict[str, Any]]) -> Dict[str, float]:
    salaries = [_f(r.get("expected_salary_usd"), 0.0) for r in top5]
    visas = [_f((r.get("indices") or {}).get("visa_score"), 0.0) for r in top5]
    jobs = [float(int(r.get("sample_job_count") or 0)) for r in top5]
    costs = []
    for r in top5:
        c = _get_cost_index(r)
        if c is not None:
            costs.append(float(c))

    salaries_sorted = sorted(salaries)
    visas_sorted = sorted(visas)
    jobs_sorted = sorted(jobs)
    costs_sorted = sorted(costs) if costs else []

    def pct(vals: List[float], p: float) -> float:
        if not vals:
            return 0.0
        i = int(round((len(vals) - 1) * p))
        return float(vals[max(0, min(len(vals) - 1, i))])

    return {
        "salary_p75": pct(salaries_sorted, 0.75),
        "cost_p25": pct(costs_sorted, 0.25) if costs_sorted else 0.0,
        "visa_p75": pct(visas_sorted, 0.75),
        "jobs_p75": pct(jobs_sorted, 0.75),
        "salary_median": _median(salaries),
        "visa_median": _median(visas),
        "jobs_median": _median(jobs),
        "cost_median": _median(costs) if costs else 0.0,
    }


def _rank_in_list(country: str, recs: List[Dict[str, Any]]) -> Optional[int]:
    c = _norm(country)
    for i, r in enumerate(recs, start=1):
        if _norm(r.get("country")) == c:
            return i
    return None


def _find_country(result: Dict[str, Any], country: str) -> Optional[Dict[str, Any]]:
    c = _norm(country)
    for r in (result.get("viable") or []):
        if _norm(r.get("country")) == c:
            return r
    for r in (result.get("top_recommendations") or []):
        if _norm(r.get("country")) == c:
            return r
    return None


def build_insights(result: Dict[str, Any], preferred_country: Optional[str] = None) -> Dict[str, Any]:
    top5: List[Dict[str, Any]] = result.get("top_recommendations") or []
    if not top5:
        return {
            "summary": "No recommendations available to explain.",
            "countries": {},
            "comparisons": {},
            "presets": {},
        }

    weights = RecommendWeights()
    stats = _top5_stats(top5)
    top1 = top5[0]

    if not preferred_country:
        preferred_country = (result.get("profile_summary") or {}).get("target_country")
    preferred_country = _title(preferred_country) if preferred_country else None

    countries: Dict[str, Any] = {}
    for r in top5:
        b = _score_breakdown(r, weights)
        c = _title(r.get("country"))
        countries[c] = {
            "rank": _rank_in_list(c, top5),
            "score": _f((r.get("indices") or {}).get("score"), 0.0),
            "tags": _tags_for_country(r, b, stats),
            "score_breakdown": b,
            "why_suggested": _why_suggested(c, r, b),
            "watchouts": ["visa may be constrained" if _visa_constrained(r) else ""],
            "why_lower_than_top1": _why_lower_than_top1(r, top1),
        }
        countries[c]["watchouts"] = [x for x in countries[c]["watchouts"] if x]

        cost_idx = _get_cost_index(r)
        annual_cost = _estimate_annual_living_expense_usd(cost_idx)
        salary = _f(r.get("expected_salary_usd"), 0.0)
        if annual_cost is not None:
            countries[c]["estimated_living_expense_usd_year"] = round(annual_cost, 2)
            countries[c]["estimated_remaining_usd_year"] = round(salary - annual_cost, 2)

    preferred = _find_country(result, preferred_country) if preferred_country else None
    preferred_title = _title(preferred_country) if preferred_country else None
    pref_pack: Dict[str, Any] = {}
    if preferred and preferred_title:
        pref_b = _score_breakdown(preferred, weights)
        pref_rank = _rank_in_list(preferred_title, top5)
        pref_pack = {
            "country": preferred_title,
            "rank_in_top5": pref_rank,
            "score": _f((preferred.get("indices") or {}).get("score"), 0.0),
            "score_breakdown": pref_b,
            "why_suggested": _why_suggested(preferred_title, preferred, pref_b),
            "why_lower_than_top1": _why_lower_than_top1(preferred, top1),
        }
        cost_idx = _get_cost_index(preferred)
        annual_cost = _estimate_annual_living_expense_usd(cost_idx)
        salary = _f(preferred.get("expected_salary_usd"), 0.0)
        if annual_cost is not None:
            pref_pack["estimated_living_expense_usd_year"] = round(annual_cost, 2)
            pref_pack["estimated_remaining_usd_year"] = round(salary - annual_cost, 2)

    comparisons: Dict[str, Any] = {}
    if preferred and preferred_title:
        comparisons["preferred_vs_top1"] = {
            "preferred": preferred_title,
            "top1": _title(top1.get("country")),
            "score_gap": round(
                _f((top1.get("indices") or {}).get("score"), 0.0)
                - _f((preferred.get("indices") or {}).get("score"), 0.0),
                2,
            ),
            "main_reasons_preferred_lower": _why_lower_than_top1(preferred, top1),
        }

    if len(top5) > 1:
        runner = top5[1]
        comparisons["top1_vs_runner_up"] = {
            "top1": _title(top1.get("country")),
            "runner_up": _title(runner.get("country")),
            "score_gap": round(
                _f((top1.get("indices") or {}).get("score"), 0.0)
                - _f((runner.get("indices") or {}).get("score"), 0.0),
                2,
            ),
            "why_runner_up_lower": _why_lower_than_top1(runner, top1),
        }

    def sort_key_salary(r: Dict[str, Any]) -> float:
        return _f(r.get("expected_salary_usd"), 0.0)

    def sort_key_visa(r: Dict[str, Any]) -> float:
        return _f((r.get("indices") or {}).get("visa_score"), 0.0)

    def sort_key_budget(r: Dict[str, Any]) -> float:
        salary = _f(r.get("expected_salary_usd"), 0.0)
        annual_cost = _estimate_annual_living_expense_usd(_get_cost_index(r))
        if annual_cost is None:
            b = _score_breakdown(r, weights)
            return _f(b["model"]["components_0_to_100"]["cost"], 0.0)
        return salary - annual_cost

    salary_first = sorted(top5, key=sort_key_salary, reverse=True)
    visa_first = sorted(top5, key=sort_key_visa, reverse=True)
    budget_first = sorted(top5, key=sort_key_budget, reverse=True)

    presets = {
        "salary_first": [_title(r.get("country")) for r in salary_first],
        "visa_first": [_title(r.get("country")) for r in visa_first],
        "budget_first": [_title(r.get("country")) for r in budget_first],
        "balanced": [_title(r.get("country")) for r in top5],
    }

    top1_name = _title(top1.get("country"))
    top1_score = _f((top1.get("indices") or {}).get("score"), 0.0)
    top1_b = _score_breakdown(top1, weights)
    top1_drivers = ", ".join([k for k, _ in _top_drivers(top1_b, top_k=2)])

    profile = result.get("profile_summary") or {}
    job_title = profile.get("job_title")
    exp_years = profile.get("experience_years")
    skills_count = profile.get("skills_count")

    pref_line = ""
    if preferred_title and preferred:
        pref_score = _f((preferred.get("indices") or {}).get("score"), 0.0)
        pref_rank = _rank_in_list(preferred_title, top5)
        if pref_rank:
            pref_line = f" Your preferred country **{preferred_title}** is ranked **#{pref_rank}** in the Top-5 (score {pref_score})."
        else:
            pref_line = f" Your preferred country **{preferred_title}** is not in the Top-5 under the current weights (score {pref_score})."

    summary = (
        f"Top recommendation is **{top1_name}** (score {top1_score}). "
        f"Main drivers: {top1_drivers}."
        f"{pref_line}"
    ).strip()

    cards = [
        {"type": "summary", "title": "Overall summary", "content": summary},
        {
            "type": "top1",
            "title": f"Why {top1_name} is #1",
            "bullets": countries.get(top1_name, {}).get("why_suggested", []),
        },
        {
            "type": "presets",
            "title": "What-if presets (within Top-5)",
            "content": (
                "If you prioritize **salary**, consider: " + ", ".join(presets["salary_first"]) + "\n"
                "If you prioritize **visa**, consider: " + ", ".join(presets["visa_first"]) + "\n"
                "If you prioritize **budget/remaining**, consider: " + ", ".join(presets["budget_first"]) + "\n"
            ),
        },
    ]
    if pref_pack:
        cards.insert(
            2,
            {
                "type": "preferred",
                "title": f"Why {preferred_title} ranks where it does",
                "bullets": (pref_pack.get("why_suggested") or [])[:3] + (pref_pack.get("why_lower_than_top1") or [])[:3],
            },
        )

    personalization_bits = []
    if job_title:
        personalization_bits.append(f"job title: {job_title}")
    if exp_years is not None:
        personalization_bits.append(f"experience: {exp_years} years")
    if skills_count is not None:
        personalization_bits.append(f"skills provided: {skills_count}")
    if personalization_bits:
        cards.insert(
            1,
            {"type": "profile_context", "title": "Your profile context used in scoring", "content": ", ".join(personalization_bits)},
        )

    # ---- Confidence calculation ----
    top1_score = _f((top1.get("indices") or {}).get("score"), 0.0)

    runner_score = 0.0
    if len(top5) > 1:
        runner_score = _f((top5[1].get("indices") or {}).get("score"), 0.0)

    gap = max(0.0, top1_score - runner_score)
    gap_factor = min(1.0, gap / 20.0)

    top1_jobs = int(top1.get("sample_job_count") or 0)
    jobs_factor = min(1.0, top1_jobs / 200.0)

    confidence = 0.6 + (0.3 * gap_factor) + (0.1 * jobs_factor)
    confidence = max(0.0, min(1.0, confidence))

    if confidence >= 0.8:
        confidence_label = "High"
    elif confidence >= 0.65:
        confidence_label = "Medium"
    else:
        confidence_label = "Low"


    return {
    "preferred_country": preferred_title,
    "summary": summary,
    "confidence": {
        "score": round(confidence, 2),
        "label": confidence_label,
        "score_gap_top1_vs_2": round(gap, 2)
    },
    "cards": cards,
    "countries": countries,
    "preferred": pref_pack,
    "comparisons": comparisons,
    "presets": presets,
    }