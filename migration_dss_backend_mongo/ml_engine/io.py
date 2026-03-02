import pandas as pd

def load_jobs_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(path)

def load_cost_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(path)

def load_visa_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(path)