from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api import auth, health, jobs, recommend
from backend.app.core.state import init_ml_state, state
from backend.app.db.users_repo import init_users_table
from backend.app.db.skills_repo import init_skills_vocab


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_users_table()
    init_skills_vocab()
    init_ml_state()
    yield
    state.clear()


app = FastAPI(
    title="CareerBridge XAI API",
    version="0.4.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(recommend.router)
app.include_router(jobs.router)

FRONTEND_DIST = Path("frontend/dist")
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))