import argparse, os, asyncio
from datetime import datetime
import pandas as pd
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.settings import settings
from app.db.indexes import ensure_indexes

def normalize(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    return df

def to_docs(df: pd.DataFrame):
    docs = []
    for _, row in df.iterrows():
        d = {k: (None if pd.isna(v) else v) for k, v in row.to_dict().items()}
        d["loaded_at"] = datetime.utcnow()
        docs.append(d)
    return docs

async def load_one(db, collection: str, path: str):
    df = pd.read_csv(path)
    df = normalize(df)

    # ✅ Map real headers -> normalized keys in DB
    if collection == "jobs_it":
        # from: job_id,job_title,...,company_location,...,required_skills,...
        rename = {
            "job_title": "title",
            "company_location": "country",     # we'll treat location as country filter
            "required_skills": "skills",       # keep as string or later split to list
        }
        df = df.rename(columns=rename)

    elif collection == "visa_required":
        # from: Passport,Destination,Requirement (normalize() made them lower)
        rename = {
            "passport": "passport",
            "destination": "country",          # unify key name with "country"
            "requirement": "requirement",
        }
        df = df.rename(columns=rename)

    # living_cost already matches: country, cost_of_living_index, ...
    docs = to_docs(df)

    col = db[collection]
    await col.delete_many({})
    if docs:
        await col.insert_many(docs)

async def run(csv_dir: str, jobs: str, living: str, visa: str):
    client = AsyncIOMotorClient(settings.MONGODB_URI)
    db = client[settings.MONGODB_DB]
    await ensure_indexes(db)

    await load_one(db, "jobs_it", os.path.join(csv_dir, jobs))
    await load_one(db, "living_cost", os.path.join(csv_dir, living))
    await load_one(db, "visa_required", os.path.join(csv_dir, visa))

    print("✅ Loaded datasets into MongoDB:")
    print(" - jobs_it")
    print(" - living_cost")
    print(" - visa_required")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--csv-dir", required=True)
    p.add_argument("--jobs", default="final_combined_it_jobs.csv")
    p.add_argument("--living", default="living_cost.csv")
    p.add_argument("--visa", default="visa_required.csv")
    a = p.parse_args()

    for f in [a.jobs, a.living, a.visa]:
        fp = os.path.join(a.csv_dir, f)
        if not os.path.exists(fp):
            raise FileNotFoundError(f"Missing file: {fp}")

    asyncio.run(run(a.csv_dir, a.jobs, a.living, a.visa))

if __name__ == "__main__":
    main()