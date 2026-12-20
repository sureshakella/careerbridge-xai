import re
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Set

from backend.app.ml.skill_graph import KNOWN_SKILLS

DB_PATH = Path("data/careerbridge.db")

# Minimal noise filter so common words don't spam the pending queue
NOISE_WORDS = {
    "and", "the", "for", "with", "from", "that", "this", "have", "will", "your",
    "you", "are", "not", "all", "can", "our", "who", "has", "more", "but", "was",
    "were", "been", "being", "their", "them", "they", "into", "over", "such",
    "work", "working", "team", "years", "year", "experience", "strong", "good",
    "skills", "skill", "knowledge", "ability", "role", "job", "company",
    "degree", "bachelor", "master", "responsibilities", "requirements",
    "developer", "engineer", "senior", "junior", "lead", "manager", "analyst",
    "full", "time", "remote", "hybrid", "india", "united", "states", "salary",
}


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_skills_vocab():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS skills_vocab (
                                                        name TEXT PRIMARY KEY,
                                                        status TEXT NOT NULL DEFAULT 'approved', -- 'approved' | 'pending' | 'ignored'
                                                        source TEXT NOT NULL DEFAULT 'seed',     -- 'seed' | 'resume' | 'job' | 'admin'
                                                        seen_count INTEGER NOT NULL DEFAULT 1,
                                                        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.executemany(
            """
            INSERT OR IGNORE INTO skills_vocab (name, status, source, seen_count)
            VALUES (?, 'approved', 'seed', 1)
            """,
            [(s.strip().lower(),) for s in KNOWN_SKILLS],
        )
        conn.commit()


def get_approved_skills() -> Set[str]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT name FROM skills_vocab WHERE status = 'approved'"
        ).fetchall()
    return {r["name"] for r in rows}


def get_all_known_or_ignored() -> Set[str]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT name FROM skills_vocab WHERE status IN ('approved', 'ignored')"
        ).fetchall()
    return {r["name"] for r in rows}


def extract_candidate_terms(text: str, max_terms: int = 15) -> List[str]:
    """
    Lightweight heuristic to propose potential new technical terms:
    - Tokens with uppercase acronyms (e.g., RAG, MCP, LLM, GRPC)
    - Tokens containing digits/dots/plus/hash (e.g., vllm, k8s, c++, next.js)
    - CamelCase words (e.g., LangGraph, PyTorch, FastAPI)
    """
    existing = get_all_known_or_ignored()
    found: List[str] = []
    seen_local: Set[str] = set()

    for token in re.findall(r"\b[A-Za-z][A-Za-z0-9+#.\-]{1,24}\b", text):
        low = token.lower().strip(".-")
        if len(low) < 2 or low in NOISE_WORDS or low in existing or low in seen_local:
            continue

        is_acronym = token.isupper() and 2 <= len(token) <= 6
        is_camel = any(c.isupper() for c in token[1:]) and any(c.islower() for c in token)
        has_tech_char = any(c in token for c in ("+", "#", ".")) or any(c.isdigit() for c in token)

        if is_acronym or is_camel or has_tech_char:
            seen_local.add(low)
            found.append(low)
            if len(found) >= max_terms:
                break

    return found


def propose_pending_skills(candidates: List[str], source: str = "resume") -> int:
    if not candidates:
        return 0
    added = 0
    with get_conn() as conn:
        for term in candidates:
            clean = term.strip().lower()
            if len(clean) < 2 or len(clean) > 30 or clean in NOISE_WORDS:
                continue
            cur = conn.execute(
                "SELECT status FROM skills_vocab WHERE name = ?",
                (clean,),
            ).fetchone()
            if cur is None:
                conn.execute(
                    """
                    INSERT INTO skills_vocab (name, status, source, seen_count)
                    VALUES (?, 'pending', ?, 1)
                    """,
                    (clean, source),
                )
                added += 1
            elif cur["status"] == "pending":
                conn.execute(
                    """
                    UPDATE skills_vocab
                    SET seen_count = seen_count + 1, updated_at = CURRENT_TIMESTAMP
                    WHERE name = ?
                    """,
                    (clean,),
                )
        conn.commit()
    return added


def list_pending_skills(limit: int = 50) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT name, status, source, seen_count, updated_at
            FROM skills_vocab
            WHERE status = 'pending'
            ORDER BY seen_count DESC, updated_at DESC
                LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def set_skill_status(name: str, status: str) -> bool:
    if status not in ("approved", "ignored", "pending"):
        return False
    clean = name.strip().lower()
    with get_conn() as conn:
        cur = conn.execute(
            """
            UPDATE skills_vocab
            SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE name = ?
            """,
            (status, clean),
        )
        conn.commit()
    return cur.rowcount > 0