import io
import re
from typing import Any, Dict, List

from pathlib import Path
from typing import Optional
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials
from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from pypdf import PdfReader

from backend.app.core.state import state
from backend.app.core.security import bearer_scheme, decode_access_token
from backend.app.db.users_repo import update_user_resume
from backend.app.ml.fairness import audit_counterfactual
from backend.app.ml.rag_assistant import answer_career_question
from backend.app.ml.skill_graph import KNOWN_SKILLS
from backend.app.db.skills_repo import (
    extract_candidate_terms,
    get_approved_skills,
    propose_pending_skills,
)

RESUMES_DIR = Path("data/resumes")

router = APIRouter(tags=["ML & XAI"])


class RecommendRequest(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=50)


class AdjacentSkillsRequest(BaseModel):
    skills: List[str]
    top_k: int = Field(default=8, ge=1, le=25)


class CareerPivotRequest(BaseModel):
    current_skills: List[str]
    target_role: str
    top_k_skills: int = Field(default=6, ge=1, le=20)


class FairnessAuditRequest(BaseModel):
    original_text: str
    perturbed_text: str = Field(default="")
    apply_blind_redaction: bool = Field(default=True)
    top_k: int = Field(default=5, ge=1, le=20)


class AssistantRequest(BaseModel):
    question: str
    skills: List[str] = Field(default=[])
    top_k: int = Field(default=3, ge=1, le=10)


def get_optional_user(
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[Dict[str, Any]]:
    if not credentials or not credentials.credentials:
        return None
    try:
        return decode_access_token(credentials.credentials)
    except HTTPException:
        return None

@router.post("/recommend")
def recommend_jobs(req: RecommendRequest):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query text cannot be empty.")
    return state["ranker"].search(query=req.query, top_k=req.top_k)


@router.post("/skills/adjacent")
def get_adjacent_skills(req: AdjacentSkillsRequest) -> Dict[str, Any]:
    return {
        "input_skills": req.skills,
        "inferred_adjacent_skills": state["skill_graph"].infer_adjacent_skills(
            req.skills, top_k=req.top_k
        ),
    }


@router.post("/skills/pivot")
def get_career_pivot(req: CareerPivotRequest) -> Dict[str, Any]:
    if not req.target_role.strip():
        raise HTTPException(status_code=400, detail="target_role cannot be empty.")
    return state["skill_graph"].suggest_pivots(
        current_skills=req.current_skills,
        target_role=req.target_role,
        top_k_skills=req.top_k_skills,
    )


@router.post("/fairness/audit")
def run_fairness_audit(req: FairnessAuditRequest) -> Dict[str, Any]:
    if not req.original_text.strip():
        raise HTTPException(status_code=400, detail="original_text cannot be empty.")
    return audit_counterfactual(
        ranker=state["ranker"],
        original_text=req.original_text,
        perturbed_text=req.perturbed_text,
        apply_blind_redaction=req.apply_blind_redaction,
        top_k=req.top_k,
    )


@router.post("/assistant/ask")
def ask_career_assistant(req: AssistantRequest) -> Dict[str, Any]:
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="question cannot be empty.")
    return answer_career_question(
        question=req.question,
        resume_skills=req.skills,
        ranker=state["ranker"],
        skill_graph=state["skill_graph"],
        top_k=req.top_k,
    )


@router.post("/resume/upload")
async def upload_resume(
        file: UploadFile = File(...),
        current_user: Optional[Dict[str, Any]] = Depends(get_optional_user),
) -> Dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    raw_bytes = await file.read()
    try:
        reader = PdfReader(io.BytesIO(raw_bytes))
        full_text = re.sub(
            r"\s+", " ", " ".join(p.extract_text() or "" for p in reader.pages)
        ).strip()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse PDF: {exc}")
    if not full_text:
        raise HTTPException(status_code=400, detail="No selectable text found in PDF.")

    lower_text = full_text.lower()
    active_skills = get_approved_skills() or set(KNOWN_SKILLS)
    extracted_skills = sorted(
        skill
        for skill in active_skills
        if re.search(rf"(?<!\w){re.escape(skill)}(?!\w)", lower_text)
    )
    candidates = extract_candidate_terms(full_text)
    propose_pending_skills(candidates, source="resume")

    saved = False
    if current_user:
        user_id = int(current_user["sub"])
        RESUMES_DIR.mkdir(parents=True, exist_ok=True)
        dest_path = RESUMES_DIR / f"{user_id}.pdf"
        # Overwriting the user-scoped file replaces any previous resume on disk
        dest_path.write_bytes(raw_bytes)
        update_user_resume(user_id, file.filename, str(dest_path))
        saved = True

    return {
        "filename": file.filename,
        "pages": len(reader.pages),
        "char_count": len(full_text),
        "extracted_skills": extracted_skills,
        "text_preview": full_text[:2000],
        "saved_to_profile": saved,
    }