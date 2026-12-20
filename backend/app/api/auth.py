from typing import Any, Dict
from pathlib import Path

from fastapi.responses import FileResponse
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from backend.app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from backend.app.db.users_repo import (
    create_user,
    get_user_by_email,
    get_user_by_id,
    update_user_skills,
    clear_user_resume,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, example="student@example.com")
    full_name: str = Field(..., min_length=2, example="Aarav Rao")
    password: str = Field(..., min_length=6, example="StrongPass123")


class LoginRequest(BaseModel):
    email: str = Field(..., example="admin@careerbridge.local")
    password: str = Field(..., example="admin123")


class UpdateSkillsRequest(BaseModel):
    saved_skills: str = Field(..., example="python, sql, fastapi")


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(req: RegisterRequest) -> Dict[str, Any]:
    if get_user_by_email(req.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )
    user_id = create_user(
        email=req.email,
        full_name=req.full_name,
        password_hash=hash_password(req.password),
        role="user",
    )
    token = create_access_token(user_id=user_id, email=req.email.strip().lower(), role="user")
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user_id,
            "email": req.email.strip().lower(),
            "full_name": req.full_name.strip(),
            "role": "user",
        },
    }


@router.post("/login")
def login(req: LoginRequest) -> Dict[str, Any]:
    user = get_user_by_email(req.email)
    if not user or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    token = create_access_token(
        user_id=user["id"],
        email=user["email"],
        role=user["role"],
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "email": user["email"],
            "full_name": user["full_name"],
            "role": user["role"],
            "saved_skills": user.get("saved_skills", ""),
            "resume_filename": user.get("resume_filename", ""),
        },
    }


@router.get("/me")
def get_me(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    user = get_user_by_id(int(current_user["sub"]))
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    return user


@router.put("/me/skills")
def save_my_skills(
        req: UpdateSkillsRequest,
        current_user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    update_user_skills(int(current_user["sub"]), req.saved_skills)
    return {"status": "updated", "saved_skills": req.saved_skills}


@router.get("/me/resume")
def download_my_resume(current_user: Dict[str, Any] = Depends(get_current_user)):
    user = get_user_by_id(int(current_user["sub"]))
    if not user or not user.get("resume_path"):
        raise HTTPException(status_code=404, detail="No saved resume found.")
    path = Path(user["resume_path"])
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Saved resume file is missing on disk.")
    return FileResponse(
        path=str(path),
        media_type="application/pdf",
        filename=user.get("resume_filename") or "resume.pdf",
    )


@router.delete("/me/resume")
def delete_my_resume(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    user_id = int(current_user["sub"])
    user = get_user_by_id(user_id)
    if user and user.get("resume_path"):
        path = Path(user["resume_path"])
        if path.is_file():
            path.unlink()
    clear_user_resume(user_id)
    return {"status": "deleted"}