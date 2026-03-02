from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple, Dict
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, MinMaxScaler
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score


@dataclass
class SalaryModelArtifacts:
    pipeline: Pipeline
    country_col: str
    role_col: str
    feature_cols: List[str]


# ✅ Your dataset columns
COUNTRY_COL = "company_location"
ROLE_COL = "job_title"


def clean_jobs_df(df: pd.DataFrame) -> pd.DataFrame:
    required = {"salary_usd", "years_experience", COUNTRY_COL, ROLE_COL}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"jobs csv missing required columns: {sorted(missing)}")

    out = df.dropna(subset=["salary_usd", "years_experience", COUNTRY_COL, ROLE_COL]).copy()
    out = out[out["salary_usd"] > 0]
    out = out[out["salary_usd"] < 400000]
    out = out[out["years_experience"] >= 0]

    out[COUNTRY_COL] = out[COUNTRY_COL].astype(str).str.strip()
    out[ROLE_COL] = out[ROLE_COL].astype(str).str.strip()

    return out


def train_salary_model(jobs_df: pd.DataFrame) -> Tuple[SalaryModelArtifacts, Dict[str, float]]:
    df = clean_jobs_df(jobs_df)

    feature_cols = ["years_experience", COUNTRY_COL, ROLE_COL]
    X = df[feature_cols]
    y = df["salary_usd"]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", MinMaxScaler(), ["years_experience"]),
            ("cat", OneHotEncoder(handle_unknown="ignore"), [COUNTRY_COL, ROLE_COL]),
        ]
    )

    model = RandomForestRegressor(
        n_estimators=250,
        random_state=42,
        n_jobs=-1
    )

    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("model", model)
    ])

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)

    metrics = {
        "mae": float(mean_absolute_error(y_test, y_pred)),
        "r2": float(r2_score(y_test, y_pred)),
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
    }

    artifacts = SalaryModelArtifacts(
        pipeline=pipeline,
        country_col=COUNTRY_COL,
        role_col=ROLE_COL,
        feature_cols=feature_cols
    )
    return artifacts, metrics


def predict_salary(artifacts: SalaryModelArtifacts, years_experience: float, country: str, role: str) -> float:
    row = {
        "years_experience": float(years_experience),
        artifacts.country_col: str(country).strip(),
        artifacts.role_col: str(role).strip()
    }
    X = pd.DataFrame([row], columns=artifacts.feature_cols)
    return float(artifacts.pipeline.predict(X)[0])


def get_general_role_salary(jobs_df: pd.DataFrame, artifacts: SalaryModelArtifacts, country: str, role: str) -> float:
    df = jobs_df.dropna(subset=["salary_usd", artifacts.country_col, artifacts.role_col]).copy()

    df[artifacts.country_col] = df[artifacts.country_col].astype(str).str.strip().str.lower()
    df[artifacts.role_col] = df[artifacts.role_col].astype(str).str.strip().str.lower()

    c = str(country).strip().lower()
    r = str(role).strip().lower()

    filtered = df[(df[artifacts.country_col] == c) & (df[artifacts.role_col] == r)]
    return 0.0 if len(filtered) == 0 else float(filtered["salary_usd"].mean())