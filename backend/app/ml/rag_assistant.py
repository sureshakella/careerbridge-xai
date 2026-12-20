from collections import Counter
import json
import urllib.request
from typing import Any, Dict, List

from backend.app.ml.hybrid_ranker import HybridRanker
from backend.app.ml.skill_graph import SkillGraph, KNOWN_SKILLS, extract_skills_from_job

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"


def try_ollama(prompt: str, model: str = "llama3.2:3b", timeout: int = 8) -> str | None:
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("response", "").strip() or None
    except Exception:
        return None


def answer_career_question(
        question: str,
        resume_skills: List[str],
        ranker: HybridRanker,
        skill_graph: SkillGraph,
        top_k: int = 3,
        ollama_model: str = "llama3.2:3b",
) -> Dict[str, Any]:
    normalized_user_skills = {s.strip().lower() for s in resume_skills if s.strip()}
    query = f"{question} {' '.join(resume_skills)}".strip()
    retrieved_jobs = ranker.search(query=query, top_k=top_k)

    # Extract clean, vocabulary-verified skills from retrieved job descriptions
    # (filters out raw job titles like "sr python developer" from skills_required)
    known_set = set(KNOWN_SKILLS)
    gap_counter: Counter = Counter()
    matched_counter: Counter = Counter()
    sources = []

    for j in retrieved_jobs:
        full_job = ranker.jobs_by_id.get(j["id"], j)
        clean_skills = [
            s for s in extract_skills_from_job(full_job) if s in known_set
        ]
        matched = [s for s in clean_skills if s in normalized_user_skills]
        missing = [s for s in clean_skills if s not in normalized_user_skills]

        for s in matched:
            matched_counter[s] += 1
        for s in missing:
            gap_counter[s] += 1

        sources.append(
            {
                "job_id": j["id"],
                "role": j["role"],
                "company": j["company"],
                "location": j["location"],
                "matched_skills": matched,
                "missing_skills": missing,
            }
        )

    top_gaps = [s for s, _ in gap_counter.most_common(6)]
    top_matched = [s for s, _ in matched_counter.most_common(5)]
    adjacent = skill_graph.infer_adjacent_skills(resume_skills, top_k=5)
    adj_skills = [a["skill"] for a in adjacent if a["skill"] in known_set]

    prompt = (
        "You are CareerBridge XAI, a concise career coach.\n"
        f"Candidate skills: {', '.join(resume_skills) or 'Not specified'}\n"
        f"Matched skills in top roles: {', '.join(top_matched)}\n"
        f"Verified missing skill gaps: {', '.join(top_gaps)}\n"
        f"Top adjacent skills: {', '.join(adj_skills)}\n"
        f"Question: {question}\n"
        "Respond concisely with concrete prep steps grounded in the skills above."
    )

    llm_answer = try_ollama(prompt, model=ollama_model)
    if llm_answer:
        return {
            "mode": f"local_rag_ollama ({ollama_model})",
            "answer": llm_answer,
            "sources": sources,
            "suggested_adjacent_skills": adj_skills,
        }

    # Structured offline fallback using verified skills only
    lines = []
    if retrieved_jobs:
        lines.append(
            f"Top matching role: {retrieved_jobs[0]['role']} at {retrieved_jobs[0]['company']} "
            f"(analyzed {len(retrieved_jobs)} retrieved postings)."
        )
    if top_matched:
        lines.append(f"Your strongest overlapping skills: {', '.join(top_matched)}.")
    if top_gaps:
        lines.append(
            f"Highest-frequency missing skills to learn next: {', '.join(top_gaps)}."
        )
    if adj_skills:
        lines.append(
            f"Related skills commonly paired with yours: {', '.join(adj_skills)}."
        )

    return {
        "mode": "local_rag_deterministic_fallback",
        "answer": " ".join(lines) if lines else "No matching jobs found for your query.",
        "sources": sources,
        "suggested_adjacent_skills": adj_skills,
    }