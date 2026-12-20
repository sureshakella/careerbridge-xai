import re
from typing import List, Dict, Any, Tuple
import numpy as np
import faiss
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer


def tokenize(text: str) -> List[str]:
    """Simple lowercase alphanumeric tokenizer for BM25."""
    return re.findall(r"[a-zA-Z0-9+#.]+", text.lower())


def parse_skills(skills_str: str) -> List[str]:
    """Splits comma/pipe/slash-delimited skill strings into clean normalized tokens."""
    if not skills_str:
        return []
    raw_items = re.split(r"[,|/;\n]+", skills_str)
    cleaned = []
    seen = set()
    for item in raw_items:
        s = item.strip().lower()
        if s and s not in seen:
            seen.add(s)
            cleaned.append(s)
    return cleaned


class HybridRanker:
    def __init__(
            self,
            model: SentenceTransformer,
            index: faiss.Index,
            job_ids: np.ndarray,
            jobs_data: List[Dict[str, Any]],
    ):
        self.model = model
        self.index = index
        self.job_ids = job_ids
        self.jobs_by_id = {row["id"]: row for row in jobs_data}

        # Build BM25 corpus aligned with self.job_ids order
        self.corpus_tokens = []
        for jid in self.job_ids:
            job = self.jobs_by_id[int(jid)]
            text = f"{job['role']} {job['skills_required']} {job['description'][:500]}"
            self.corpus_tokens.append(tokenize(text))

        self.bm25 = BM25Okapi(self.corpus_tokens)

    def _compute_skill_gap(
            self, query_text: str, job_skills_str: str
    ) -> Tuple[List[str], List[str], float]:
        query_lower = query_text.lower()
        required_skills = parse_skills(job_skills_str)

        if not required_skills:
            return [], [], 0.0

        matched = []
        missing = []
        for skill in required_skills:
            # Word-boundary match where possible, fallback to substring for terms like c++ / .net
            if re.search(rf"(?<!\w){re.escape(skill)}(?!\w)", query_lower):
                matched.append(skill)
            else:
                missing.append(skill)

        coverage = len(matched) / len(required_skills)
        return matched, missing, round(coverage, 4)

    def search(
            self,
            query: str,
            top_k: int = 5,
            candidate_pool: int = 50,
            rrf_k: int = 60,
    ) -> List[Dict[str, Any]]:
        # 1. Dense Semantic Search (FAISS)
        query_vec = self.model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True,
        ).astype("float32")
        dense_scores, dense_indices = self.index.search(
            query_vec, min(candidate_pool, len(self.job_ids))
        )

        dense_rank_map: Dict[int, int] = {}
        dense_score_map: Dict[int, float] = {}
        for rank, (idx, score) in enumerate(zip(dense_indices[0], dense_scores[0])):
            if idx == -1:
                continue
            jid = int(self.job_ids[idx])
            dense_rank_map[jid] = rank + 1
            dense_score_map[jid] = float(score)

        # 2. Lexical Search (BM25)
        q_tokens = tokenize(query)
        bm25_raw_scores = self.bm25.get_scores(q_tokens)
        bm25_top_indices = np.argsort(bm25_raw_scores)[::-1][:candidate_pool]

        bm25_rank_map: Dict[int, int] = {}
        bm25_score_map: Dict[int, float] = {}
        for rank, idx in enumerate(bm25_top_indices):
            jid = int(self.job_ids[idx])
            bm25_rank_map[jid] = rank + 1
            bm25_score_map[jid] = float(bm25_raw_scores[idx])

        # 3. Reciprocal Rank Fusion (RRF)
        candidate_ids = set(dense_rank_map.keys()) | set(bm25_rank_map.keys())
        scored_candidates = []

        for jid in candidate_ids:
            rrf_score = 0.0
            if jid in dense_rank_map:
                rrf_score += 1.0 / (rrf_k + dense_rank_map[jid])
            if jid in bm25_rank_map:
                rrf_score += 1.0 / (rrf_k + bm25_rank_map[jid])

            job = self.jobs_by_id[jid]
            matched, missing, coverage = self._compute_skill_gap(
                query, job["skills_required"]
            )

            scored_candidates.append(
                {
                    "id": jid,
                    "company": job["company"],
                    "role": job["role"],
                    "skills_required": job["skills_required"],
                    "location": job["location"],
                    "experience_required": job["experience_required"],
                    "salary": job["salary"],
                    "apply_link": job["apply_link"],
                    "hybrid_rrf_score": round(rrf_score, 5),
                    "dense_score": round(dense_score_map.get(jid, 0.0), 4),
                    "bm25_score": round(bm25_score_map.get(jid, 0.0), 4),
                    "skill_coverage": coverage,
                    "matched_skills": matched,
                    "missing_skills": missing,
                }
            )

        scored_candidates.sort(key=lambda x: x["hybrid_rrf_score"], reverse=True)
        return scored_candidates[:top_k]