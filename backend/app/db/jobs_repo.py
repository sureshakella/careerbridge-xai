from pathlib import Path
import sqlite3
from typing import Any, Dict, List, Tuple

DB_PATH = Path("data/careerbridge.db")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def fetch_all_jobs() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, company, role, skills_required, location,
                   experience_required, salary, description, apply_link
            FROM jobs
            ORDER BY id
            """
        ).fetchall()
    return [dict(r) for r in rows]


def search_jobs(search: str = "", limit: int = 50, offset: int = 0) -> Tuple[int, List[Dict[str, Any]]]:
    q = f"%{search.strip()}%"
    with get_conn() as conn:
        if search.strip():
            rows = conn.execute(
                """
                SELECT id, company, role, skills_required, location,
                       experience_required, salary, description, apply_link, source
                FROM jobs
                WHERE company LIKE ? OR role LIKE ? OR location LIKE ?
                ORDER BY id DESC
                    LIMIT ? OFFSET ?
                """,
                (q, q, q, limit, offset),
            ).fetchall()
            total = conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE company LIKE ? OR role LIKE ? OR location LIKE ?",
                (q, q, q),
            ).fetchone()[0]
        else:
            rows = conn.execute(
                """
                SELECT id, company, role, skills_required, location,
                       experience_required, salary, description, apply_link, source
                FROM jobs
                ORDER BY id DESC
                    LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
            total = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    return total, [dict(r) for r in rows]


def insert_job(data: Dict[str, Any], source: str = "admin") -> int:
    with get_conn() as conn:
        next_id = conn.execute("SELECT COALESCE(MAX(id), -1) + 1 FROM jobs").fetchone()[0]
        conn.execute(
            """
            INSERT INTO jobs (
                id, company, role, skills_required, location,
                experience_required, salary, description, apply_link, source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                next_id,
                data["company"].strip(),
                data["role"].strip(),
                data["skills_required"].strip(),
                data["location"].strip(),
                data["experience_required"].strip(),
                data["salary"].strip(),
                data["description"].strip(),
                data["apply_link"].strip(),
                source,
            ),
        )
        conn.commit()
    return next_id


def update_job_by_id(job_id: int, data: Dict[str, Any]) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            """
            UPDATE jobs
            SET company = ?, role = ?, skills_required = ?, location = ?,
                experience_required = ?, salary = ?, description = ?, apply_link = ?
            WHERE id = ?
            """,
            (
                data["company"].strip(),
                data["role"].strip(),
                data["skills_required"].strip(),
                data["location"].strip(),
                data["experience_required"].strip(),
                data["salary"].strip(),
                data["description"].strip(),
                data["apply_link"].strip(),
                job_id,
            ),
        )
        conn.commit()
    return cur.rowcount > 0


def delete_job_by_id(job_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        conn.commit()
    return cur.rowcount > 0