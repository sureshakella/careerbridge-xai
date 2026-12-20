from typing import Any, Dict
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from backend.app.core.state import reload_ml_state, state
from backend.app.core.security import require_admin
from backend.app.db.jobs_repo import (
    delete_job_by_id,
    insert_job,
    search_jobs,
    update_job_by_id,
)
from backend.app.db.skills_repo import (
    extract_candidate_terms,
    list_pending_skills,
    propose_pending_skills,
    set_skill_status,
)
from backend.scripts.build_index import build_faiss_index

router = APIRouter(tags=["Jobs & Admin"])


class JobCreateUpdate(BaseModel):
    company: str = Field(..., min_length=1)
    role: str = Field(..., min_length=1)
    skills_required: str = Field(default="")
    location: str = Field(default="Remote")
    experience_required: str = Field(default="Not Specified")
    salary: str = Field(default="Not Disclosed")
    description: str = Field(default="")
    apply_link: str = Field(default="https://www.linkedin.com/jobs/")


class SkillDecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(approved|ignored)$")


@router.get("/jobs")
def list_jobs(search: str = "", limit: int = 50, offset: int = 0) -> Dict[str, Any]:
    total, jobs = search_jobs(search=search, limit=limit, offset=offset)
    return {"total": total, "jobs": jobs}


@router.post("/jobs")
def create_job(
        job: JobCreateUpdate,
        _: Dict[str, Any] = Depends(require_admin),
) -> Dict[str, Any]:
    job_id = insert_job(job.model_dump())
    raw_skills = [s.strip() for s in job.skills_required.split(",") if s.strip()]
    candidates = raw_skills + extract_candidate_terms(job.description)
    propose_pending_skills(candidates, source="job")
    return {"status": "created", "id": job_id}


@router.put("/jobs/{job_id}")
def update_job(job_id: int, job: JobCreateUpdate, _: Dict[str, Any] = Depends(require_admin)):
    if not update_job_by_id(job_id, job.model_dump()):
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found.")
    return {"status": "updated", "id": job_id}


@router.delete("/jobs/{job_id}")
def delete_job(job_id: int, _: Dict[str, Any] = Depends(require_admin)):
    if not delete_job_by_id(job_id):
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found.")
    return {"status": "deleted", "id": job_id}


@router.post("/admin/rebuild-index")
def rebuild_index(_: Dict[str, Any] = Depends(require_admin)):
    build_faiss_index()
    reload_ml_state()
    return {
        "status": "rebuilt",
        "indexed_jobs": int(state["ranker"].index.ntotal),
        "skill_graph": state["skill_graph"].stats(),
    }


@router.get("/admin/skills/pending")
def get_pending_skills(
        limit: int = 50,
        _: Dict[str, Any] = Depends(require_admin),
) -> Dict[str, Any]:
    return {"pending_skills": list_pending_skills(limit=limit)}


@router.post("/admin/skills/{skill_name}/decision")
def decide_pending_skill(
        skill_name: str,
        req: SkillDecisionRequest,
        _: Dict[str, Any] = Depends(require_admin),
) -> Dict[str, Any]:
    if not set_skill_status(skill_name, req.decision):
        raise HTTPException(status_code=404, detail=f"Skill '{skill_name}' not found.")
    return {"status": "updated", "skill": skill_name.lower(), "decision": req.decision}