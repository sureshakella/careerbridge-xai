import sqlite3
from pathlib import Path
from typing import Any, Dict, Optional

from backend.app.core.security import hash_password

DB_PATH = Path("data/careerbridge.db")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def _ensure_resume_columns(conn: sqlite3.Connection):
    cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
    if "resume_filename" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN resume_filename TEXT DEFAULT ''")
    if "resume_path" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN resume_path TEXT DEFAULT ''")

def init_users_table():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                                                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                                                 email TEXT UNIQUE NOT NULL,
                                                 full_name TEXT NOT NULL,
                                                 password_hash TEXT NOT NULL,
                                                 role TEXT NOT NULL DEFAULT 'user', -- 'user' | 'admin'
                                                 saved_skills TEXT DEFAULT '',
                                                 created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        _ensure_resume_columns(conn)

        # Seed default admin once (hashed with bcrypt)
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?",
            ("admin@careerbridge.local",),
        ).fetchone()
        if not existing:
            conn.execute(
                """
                INSERT INTO users (email, full_name, password_hash, role)
                VALUES (?, ?, ?, 'admin')
                """,
                (
                    "admin@careerbridge.local",
                    "CareerBridge Admin",
                    hash_password("admin123"),
                ),
            )
        conn.commit()

def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email.strip().lower(),),
        ).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, email, full_name, role, saved_skills, resume_filename, resume_path, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def create_user(email: str, full_name: str, password_hash: str, role: str = "user") -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO users (email, full_name, password_hash, role)
            VALUES (?, ?, ?, ?)
            """,
            (email.strip().lower(), full_name.strip(), password_hash, role),
        )
        conn.commit()
    return int(cur.lastrowid)


def update_user_skills(user_id: int, skills_csv: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE users SET saved_skills = ? WHERE id = ?",
            (skills_csv.strip(), user_id),
        )
        conn.commit()
    return cur.rowcount > 0

def update_user_resume(user_id: int, filename: str, path: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE users SET resume_filename = ?, resume_path = ? WHERE id = ?",
            (filename.strip(), path.strip(), user_id),
        )
        conn.commit()
    return cur.rowcount > 0


def clear_user_resume(user_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE users SET resume_filename = '', resume_path = '' WHERE id = ?",
            (user_id,),
        )
        conn.commit()
    return cur.rowcount > 0