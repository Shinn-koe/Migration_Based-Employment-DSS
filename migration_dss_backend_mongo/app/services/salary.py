from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import joblib
import pandas as pd

from app.core.settings import settings


@dataclass
class SalaryPrediction:
    value_usd: float | None
    source: str
    error: str | None = None


@lru_cache(maxsize=1)
def _load_artifacts() -> Any | None:
    path = settings.SALARY_MODEL_PATH
    if not path:
        return None
    try:
        return joblib.load(path)
    except Exception:
        return None


def predict_salary_usd(job_title: str, country: str, years_experience: float | int | None) -> SalaryPrediction:
    artifacts = _load_artifacts()
    if artifacts is None:
        return SalaryPrediction(value_usd=None, source="model_unavailable", error="salary model not loadable")

    try:
        feature_cols = list(getattr(artifacts, "feature_cols", []))
        role_col = getattr(artifacts, "role_col", "job_title")
        country_col = getattr(artifacts, "country_col", "company_location")

        row = {c: "" for c in feature_cols}
        for c in feature_cols:
            lc = c.lower()
            if c == role_col or ("job" in lc and "title" in lc) or "role" in lc:
                row[c] = str(job_title or "")
            elif c == country_col or "country" in lc or "location" in lc:
                row[c] = str(country or "")
            elif "year" in lc and "experience" in lc:
                row[c] = float(years_experience or 0)
            elif "experience" in lc:
                row[c] = float(years_experience or 0)

        df = pd.DataFrame([row], columns=feature_cols)
        pred = artifacts.pipeline.predict(df)
        val = float(pred[0]) if len(pred) else None
        return SalaryPrediction(value_usd=val, source="salary_model")
    except Exception as e:
        return SalaryPrediction(value_usd=None, source="model_failed", error=str(e))
