import pandas as pd

VISA_SCORE = {
    "visa free": 1.0,
    "visa-free": 1.0,
    "visa on arrival": 0.7,
    "visa-on-arrival": 0.7,
    "e-visa": 0.6,
    "e visa": 0.6,
    "eta": 0.6,
    "visa required": 0.2,
    "required": 0.2,
}

def build_visa_scores(visa_df: pd.DataFrame, passport: str) -> pd.DataFrame:
    required = {"Passport", "Destination", "Requirement"}
    missing = required - set(visa_df.columns)
    if missing:
        raise ValueError(f"visa_required.csv missing columns: {sorted(missing)}")

    df = visa_df.copy()
    df["Passport"] = df["Passport"].astype(str).str.strip().str.lower()
    df["Destination"] = df["Destination"].astype(str).str.strip()
    df["Requirement"] = df["Requirement"].astype(str).str.strip().str.lower()

    p = passport.strip().lower()
    df = df[df["Passport"] == p].copy()

    df["visa_score"] = df["Requirement"].map(VISA_SCORE).fillna(0.3)
    df["visa_requirement"] = df["Requirement"]

    return df.rename(columns={"Destination": "country"})[["country", "visa_score", "visa_requirement"]]