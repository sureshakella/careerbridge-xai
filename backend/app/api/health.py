import json
from pathlib import Path
from typing import Any, Dict
from fastapi import APIRouter, HTTPException

from backend.app.core.state import MODEL_NAME, state

router = APIRouter(tags=["System"])


@router.get("/health")
def health():
    ranker = state["ranker"]
    skill_graph = state["skill_graph"]
    return {
        "status": "ok",
        "indexed_jobs": int(ranker.index.ntotal),
        "model": MODEL_NAME,
        "retrieval": "hybrid_bm25_faiss_rrf",
        "skill_graph": skill_graph.stats(),
    }


@router.get("/benchmarks")
def get_benchmarks() -> Dict[str, Any]:
    path = Path("docs/benchmarks.json")
    if not path.exists():
        raise HTTPException(status_code=404, detail="docs/benchmarks.json not found.")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)