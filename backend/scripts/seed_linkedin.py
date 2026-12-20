import sqlite3
from pathlib import Path
import pandas as pd

LINKEDIN_CSV = Path("data/raw/linkedin/postings.csv")
DB_PATH = Path("data/careerbridge.db")


def format_salary(row) -> str:
    min_s = row.get("min_salary")
    max_s = row.get("max_salary")
    med_s = row.get("med_salary")
    period = str(row.get("pay_period") or "").strip().title()
    currency = str(row.get("currency") or "USD").strip()

    if pd.notna(min_s) and pd.notna(max_s):
        return f"{currency} {int(min_s):,} - {int(max_s):,} ({period})"
    if pd.notna(med_s):
        return f"{currency} {int(med_s):,} ({period})"
    return "Not Disclosed"


def ensure_source_column(conn: sqlite3.Connection):
    cols = [r[1] for r in conn.execute("PRAGMA table_info(jobs)").fetchall()]
    if "source" not in cols:
        conn.execute("ALTER TABLE jobs ADD COLUMN source TEXT DEFAULT 'naukri'")
        conn.commit()


def seed_linkedin(limit: int = 2000):
    if not LINKEDIN_CSV.exists():
        raise FileNotFoundError(
            f"LinkedIn CSV not found at {LINKEDIN_CSV}. Download it first."
        )

    usecols = [
        "company_name", "title", "description", "skills_desc",
        "location", "formatted_experience_level",
        "min_salary", "max_salary", "med_salary", "pay_period", "currency",
        "job_posting_url",
    ]
    # Read only what we need so we don't load the full 500+ MB CSV into RAM
    df = pd.read_csv(LINKEDIN_CSV, usecols=usecols, nrows=limit * 3)
    df = df.dropna(subset=["company_name", "title", "description"]).head(limit).copy()

    conn = sqlite3.connect(DB_PATH)
    ensure_source_column(conn)

    # Remove previous linkedin rows so re-running is idempotent
    conn.execute("DELETE FROM jobs WHERE source = 'linkedin'")
    max_id = conn.execute("SELECT COALESCE(MAX(id), -1) FROM jobs").fetchone()[0]

    records = []
    for offset, (_, row) in enumerate(df.iterrows(), start=1):
        skills = row.get("skills_desc")
        skills_str = str(skills).strip() if pd.notna(skills) and str(skills).strip() else str(row["title"]).strip()
        exp = row.get("formatted_experience_level")
        exp_str = str(exp).strip() if pd.notna(exp) else "Not Specified"
        url = row.get("job_posting_url")
        url_str = str(url).strip() if pd.notna(url) else "https://www.linkedin.com/jobs/"

        records.append((
            max_id + offset,
            str(row["company_name"]).strip(),
            str(row["title"]).strip(),
            skills_str[:300],
            str(row["location"] if pd.notna(row["location"]) else "Remote").strip(),
            exp_str,
            format_salary(row),
            str(row["description"]).strip(),
            url_str,
            "linkedin",
        ))

    conn.executemany(
        """
        INSERT INTO jobs (
            id, company, role, skills_required, location,
            experience_required, salary, description, apply_link, source
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        records,
    )
    conn.commit()
    total = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    conn.close()

    print(f"Added {len(records)} LinkedIn jobs. Total jobs in {DB_PATH}: {total}")


if __name__ == "__main__":
    seed_linkedin(limit=2000)