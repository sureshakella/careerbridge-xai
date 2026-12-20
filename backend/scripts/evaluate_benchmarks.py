import json
import math
import random
import sqlite3
from pathlib import Path
from typing import Dict, List

import faiss
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.app.ml.hybrid_ranker import HybridRanker

DB_PATH = Path("data/careerbridge.db")
INDEX_PATH = Path("models/jobs.faiss")
IDS_PATH = Path("models/job_ids.npy")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
OUTPUT_JSON = Path("docs/benchmarks.json")


def load_jobs() -> List[Dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT id, company, role, skills_required, location,
               experience_required, salary, description, apply_link
        FROM jobs
        ORDER BY id
        """
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def build_eval_queries(jobs: List[Dict], num_samples: int = 100, seed: int = 42):
    rng = random.Random(seed)
    eligible = [
        j for j in jobs
        if j.get("role") and j.get("skills_required")
    ]
    sampled = rng.sample(eligible, min(num_samples, len(eligible)))

    eval_set = []
    for job in sampled:
        # Simulate a realistic candidate profile/query with partial noise
        role_words = job["role"].split()
        desc_snippet = (job.get("description") or "")[:120]
        query = f"{' '.join(role_words[:3])} {job['skills_required']} {desc_snippet}"
        eval_set.append({"target_id": job["id"], "query": query.strip()})
    return eval_set


def compute_metrics(ranked_ids: List[int], target_id: int) -> Dict[str, float]:
    recall_10 = 1.0 if target_id in ranked_ids[:10] else 0.0

    mrr = 0.0
    if target_id in ranked_ids:
        rank = ranked_ids.index(target_id) + 1
        mrr = 1.0 / rank

    ndcg_5 = 0.0
    if target_id in ranked_ids[:5]:
        rank = ranked_ids.index(target_id) + 1
        ndcg_5 = 1.0 / math.log2(rank + 1)

    return {"recall@10": recall_10, "ndcg@5": ndcg_5, "mrr": mrr}


def average_metrics(rows: List[Dict[str, float]]) -> Dict[str, float]:
    n = len(rows)
    return {
        "recall@10": round(sum(r["recall@10"] for r in rows) / n, 4),
        "ndcg@5": round(sum(r["ndcg@5"] for r in rows) / n, 4),
        "mrr": round(sum(r["mrr"] for r in rows) / n, 4),
    }


def run_benchmarks():
    print("Loading database, model, and FAISS index...")
    jobs = load_jobs()
    job_ids = np.load(IDS_PATH)
    index = faiss.read_index(str(INDEX_PATH))
    model = SentenceTransformer(MODEL_NAME)
    ranker = HybridRanker(model, index, job_ids, jobs)

    eval_set = build_eval_queries(jobs, num_samples=100, seed=42)
    print(f"Evaluating 3 retrieval methods on {len(eval_set)} queries...")

    # Prepare TF-IDF baseline over the same corpus order as job_ids
    jobs_by_id = {j["id"]: j for j in jobs}
    corpus = [
        f"{jobs_by_id[int(jid)]['role']} {jobs_by_id[int(jid)]['skills_required']} "
        f"{jobs_by_id[int(jid)]['description'][:500]}"
        for jid in job_ids
    ]
    tfidf_vectorizer = TfidfVectorizer(stop_words="english")
    tfidf_matrix = tfidf_vectorizer.fit_transform(corpus)

    tfidf_scores = []
    dense_scores = []
    hybrid_scores = []

    for item in eval_set:
        query = item["query"]
        target_id = item["target_id"]

        # 1. Baseline: TF-IDF
        q_tfidf = tfidf_vectorizer.transform([query])
        sims = cosine_similarity(q_tfidf, tfidf_matrix).flatten()
        top_tfidf_idx = np.argsort(sims)[::-1][:10]
        ranked_tfidf = [int(job_ids[i]) for i in top_tfidf_idx]
        tfidf_scores.append(compute_metrics(ranked_tfidf, target_id))

        # 2. Dense: Sentence-BERT + FAISS
        q_vec = model.encode(
            [query], convert_to_numpy=True, normalize_embeddings=True
        ).astype("float32")
        _, d_idx = index.search(q_vec, 10)
        ranked_dense = [int(job_ids[i]) for i in d_idx[0] if i != -1]
        dense_scores.append(compute_metrics(ranked_dense, target_id))

        # 3. Hybrid: BM25 + FAISS RRF
        h_res = ranker.search(query, top_k=10)
        ranked_hybrid = [r["id"] for r in h_res]
        hybrid_scores.append(compute_metrics(ranked_hybrid, target_id))

    summary = {
        "num_queries": len(eval_set),
        "corpus_size": len(jobs),
        "models": [
            {"name": "TF-IDF (Baseline)", **average_metrics(tfidf_scores)},
            {"name": "Dense (MiniLM + FAISS)", **average_metrics(dense_scores)},
            {"name": "Hybrid (BM25 + FAISS RRF)", **average_metrics(hybrid_scores)},
        ],
    }

    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n=== Benchmark Results ===")
    for m in summary["models"]:
        print(
            f"{m['name']:<26} | Recall@10: {m['recall@10']:.4f} "
            f"| NDCG@5: {m['ndcg@5']:.4f} | MRR: {m['mrr']:.4f}"
        )
    print(f"\nSaved benchmark report to {OUTPUT_JSON}")


if __name__ == "__main__":
    run_benchmarks()