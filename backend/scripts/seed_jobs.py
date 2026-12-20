import sqlite3
import pandas as pd
from pathlib import Path

RAW_CSV = Path("data/raw/naukri_com-job_sample.csv")
DB_PATH = Path("data/careerbridge.db")


def seed_database(limit: int = 1000):
    if not RAW_CSV.exists():
        raise FileNotFoundError(
            f"Dataset not found at {RAW_CSV}. "
            "Download and extract it into data/raw/ first."
        )

    df = pd.read_csv(RAW_CSV)

    # Keep only rows that have the core matching fields
    df = df.dropna(subset=["company", "jobtitle", "skills", "jobdescription"]).copy()

    # Standardize columns to match the CareerBridge XAI schema
    clean_df = pd.DataFrame({
        "company": df["company"].astype(str).str.strip(),
        "role": df["jobtitle"].astype(str).str.strip(),
        "skills_required": df["skills"].astype(str).str.strip(),
        "location": df["joblocation_address"].fillna("Remote").astype(str).str.strip(),
        "experience_required": df["experience"].fillna("Not Specified").astype(str).str.strip(),
        "salary": df["payrate"].fillna("Not Disclosed").astype(str).str.strip(),
        "description": df["jobdescription"].astype(str).str.strip(),
        "apply_link": "https://www.naukri.com/"
    }).head(limit)

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    clean_df.to_sql("jobs", conn, if_exists="replace", index=True, index_label="id")
    conn.close()

    print(f"Seeded {len(clean_df)} clean jobs into {DB_PATH}")


if __name__ == "__main__":
    seed_database(limit=1000)