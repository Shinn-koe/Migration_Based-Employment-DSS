from dataclasses import dataclass
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from .visa import build_visa_scores


@dataclass
class RecommendWeights:
    salary: float = 0.4
    cost: float = 0.3
    visa: float = 0.3


def calculate_annual_living_expense(
    cost_df: pd.DataFrame,
    country: str,
    cost_col: str = "cost_of_living_index",
    multiplier_usd_per_index: float = 50.0
) -> float:
    """
    If living_cost.csv is an index, we estimate:
      monthly_usd = cost_of_living_index * multiplier
      annual_usd = monthly_usd * 12
    """
    if "country" not in cost_df.columns:
        raise ValueError("living_cost.csv must include column: country")
    if cost_col not in cost_df.columns:
        raise ValueError(f"living_cost.csv must include column: {cost_col}")

    df = cost_df.copy()
    df["country"] = df["country"].astype(str).str.strip().str.lower()
    c = country.strip().lower()

    row = df[df["country"] == c]
    if len(row) == 0:
        return 0.0

    cost_index = float(row.iloc[0][cost_col])
    monthly = cost_index * float(multiplier_usd_per_index)
    return monthly * 12.0


def build_country_ranking(
    jobs_df: pd.DataFrame,
    cost_df: pd.DataFrame,
    visa_df: pd.DataFrame,
    passport: str,
    jobs_country_col: str,
    weights: RecommendWeights = RecommendWeights(),
    cost_col: str = "cost_of_living_index"
) -> pd.DataFrame:
    # Salary average by country from jobs
    salary_avg = jobs_df.groupby(jobs_country_col)["salary_usd"].mean().reset_index()
    salary_avg = salary_avg.rename(columns={jobs_country_col: "country", "salary_usd": "avg_salary"})
    salary_avg["country"] = salary_avg["country"].astype(str).str.strip()

    # Normalize salary
    scaler_salary = MinMaxScaler()
    salary_avg["salary_norm"] = scaler_salary.fit_transform(salary_avg[["avg_salary"]])

    # Normalize cost
    if "country" not in cost_df.columns:
        raise ValueError("living_cost.csv must include column: country")
    if cost_col not in cost_df.columns:
        raise ValueError(f"living_cost.csv must include column: {cost_col}")

    cost = cost_df.copy()
    cost["country"] = cost["country"].astype(str).str.strip()
    scaler_cost = MinMaxScaler()
    cost["cost_norm"] = scaler_cost.fit_transform(cost[[cost_col]])

    # Visa scores (passport-aware)
    visa_scores = build_visa_scores(visa_df, passport)
    visa_scores["country"] = visa_scores["country"].astype(str).str.strip()

    # Merge all
    rank = salary_avg.merge(cost[["country", "cost_norm", cost_col]], on="country", how="left")
    rank = rank.merge(visa_scores, on="country", how="left")

    # Fill missing
    rank["cost_norm"] = rank["cost_norm"].fillna(0.5)
    rank["visa_score"] = rank["visa_score"].fillna(0.3)

    # Final score
    rank["final_score"] = (
        weights.salary * rank["salary_norm"] +
        weights.cost * (1.0 - rank["cost_norm"]) +
        weights.visa * rank["visa_score"]
    )

    return rank.sort_values("final_score", ascending=False).reset_index(drop=True)