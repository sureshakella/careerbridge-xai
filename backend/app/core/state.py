from pathlib import Path
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from backend.app.db.jobs_repo import fetch_all_jobs
from backend.app.ml.hybrid_ranker import HybridRanker
from backend.app.ml.skill_graph import SkillGraph

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
INDEX_PATH = Path("models/jobs.faiss")
IDS_PATH = Path("models/job_ids.npy")

state = {}


def init_ml_state():
    if not INDEX_PATH.exists() or not IDS_PATH.exists():
        raise RuntimeError("FAISS index not found. Run backend/scripts/build_index.py first.")
    model = SentenceTransformer(MODEL_NAME)
    index = faiss.read_index(str(INDEX_PATH))
    job_ids = np.load(IDS_PATH)
    jobs_data = fetch_all_jobs()

    state["ranker"] = HybridRanker(model, index, job_ids, jobs_data)
    state["skill_graph"] = SkillGraph(jobs_data)


def reload_ml_state():
    index = faiss.read_index(str(INDEX_PATH))
    job_ids = np.load(IDS_PATH)
    jobs_data = fetch_all_jobs()
    model = state["ranker"].model
    state["ranker"] = HybridRanker(model, index, job_ids, jobs_data)
    state["skill_graph"] = SkillGraph(jobs_data)