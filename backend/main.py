import logging
import asyncio
from contextlib import suppress
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings, DEFAULT_DEVELOPMENT_JWT_SECRET
from app.core.database import init_db
from app.api import auth, documents, chat, resume, jobs, skill_gap, interview, recommendations, admin, career

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("careerpath")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing CareerPath Backend Application...")
    await init_db()
    # Restore vector index from persisted chunks (vector store is in-memory and does
    # not survive restarts; document chunks are persisted, so we re-index them here).
    try:
        from app.api.documents import reindex_all_documents
        await reindex_all_documents()
    except Exception as e:
        logger.warning(f"Vector re-index on startup failed (non-fatal): {e}")
    async def reminder_loop():
        from app.services.notification_service import dispatch_due_reminders
        while True:
            try:
                await dispatch_due_reminders()
            except Exception as exc:
                logger.warning("Reminder scheduler cycle failed: %s", exc)
            await asyncio.sleep(max(30, settings.REMINDER_POLL_SECONDS))
    reminder_task = asyncio.create_task(reminder_loop())
    yield
    reminder_task.cancel()
    with suppress(asyncio.CancelledError):
        await reminder_task
    logger.info("Shutting down CareerPath Backend Application...")

app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered Placement & Career Knowledge Assistant based on RAG",
    version="1.0.0",
    lifespan=lifespan
)

if not settings.JWT_SECRET:
    raise RuntimeError("JWT_SECRET must be configured before starting the backend.")
if not settings.DEBUG and settings.JWT_SECRET == DEFAULT_DEVELOPMENT_JWT_SECRET:
    raise RuntimeError("Set a unique JWT_SECRET when DEBUG is disabled.")

cors_origins = [origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin.strip()]
if not cors_origins:
    cors_origins = ["http://localhost:5173"]

# CORS Setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(resume.router)
app.include_router(jobs.router)
app.include_router(skill_gap.router)
app.include_router(interview.router)
app.include_router(recommendations.router)
app.include_router(admin.router)
app.include_router(career.router)

@app.get("/")
async def root():
    return {
        "status": "online",
        "app": settings.APP_NAME,
        "docs_url": "/docs"
    }

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=settings.PORT, reload=settings.DEBUG)
