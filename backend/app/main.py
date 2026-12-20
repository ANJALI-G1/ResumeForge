from contextlib import asynccontextmanager
from fastapi import FastAPI
from .config import settings
from .db import init_storage, get_db
from .uploads import router as uploads_router
from .profile import router as profile_router
from .generate import router as generate_router
from .jd import router as jd_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_storage()
    yield


app = FastAPI(title="ResumeForge", lifespan=lifespan)
app.include_router(uploads_router)
app.include_router(profile_router)
app.include_router(jd_router)
app.include_router(generate_router)

@app.get("/api/health")
def health():
    return {"status": "ok", "data_dir": str(settings.data_dir.resolve())}


@app.get("/api/dashboard")
def dashboard():
    with get_db() as db:
        uploads = db.execute("SELECT COUNT(*) c FROM uploads").fetchone()["c"]
        versions = db.execute("SELECT COUNT(*) c FROM versions").fetchone()["c"]
        profile = db.execute(
            "SELECT approved FROM profile ORDER BY id DESC LIMIT 1"
        ).fetchone()
        recent = db.execute(
            "SELECT id, company, role, created_at FROM versions "
            "ORDER BY id DESC LIMIT 5"
        ).fetchall()

    return {
        "profile_status": (
            "none" if profile is None
            else "approved" if profile["approved"] else "draft"
        ),
        "uploads_count": uploads,
        "versions_count": versions,
        "recent_versions": [dict(r) for r in recent],
    }