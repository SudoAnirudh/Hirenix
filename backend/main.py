from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
import sys

from config import settings
from routers import auth, resume, github, linkedin, job_match, interview, analytics, payments, roadmap, cover_letter, applications, jobs_board, agent

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("hirenix")
logger.info("Starting Hirenix API...")

app = FastAPI(
    title="Hirenix API",
    description="Full-stack SaaS career analytics platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(resume.router, prefix="/resume", tags=["Resume"])
app.include_router(github.router, prefix="/github", tags=["GitHub"])
app.include_router(linkedin.router, prefix="/linkedin", tags=["LinkedIn"])
app.include_router(job_match.router, prefix="/jobs", tags=["Job Matching"])
app.include_router(interview.router, prefix="/interview", tags=["Mock Interview"])
app.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
app.include_router(payments.router, prefix="/payments", tags=["Payments"])
app.include_router(roadmap.router, prefix="/roadmap", tags=["Roadmap"])
app.include_router(cover_letter.router, prefix="/cover-letter", tags=["Cover Letter"])
app.include_router(applications.router, prefix="/applications", tags=["Job Applications"])
app.include_router(jobs_board.router, prefix="/jobs-board", tags=["Jobs Board"])
app.include_router(agent.router, prefix="/agent", tags=["Agentic AI Foundation"])


@app.get("/", tags=["Health"])
async def root():
    return {"message": "Hirenix API is running", "status": "healthy"}


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}


@app.on_event("startup")
async def start_scheduler():
    import asyncio
    from dependencies import get_supabase

    existing_task = getattr(app.state, "keepalive_task", None)
    if existing_task is not None and not existing_task.done():
        logger.info("Database keep-alive task already running; skipping duplicate start.")
        return

    async def periodic_db_keepalive():
        logger.info("Starting periodic database keep-alive background task (12-hour interval)...")
        try:
            # Run shortly after startup
            await asyncio.sleep(15)
            while True:
                try:
                    logger.info("Executing database keep-alive query...")
                    supabase_client = get_supabase()
                    supabase_client.table("profiles").select("id").limit(1).execute()
                    logger.info("Database keep-alive query completed successfully.")
                except Exception as e:
                    logger.error(f"Error during database keep-alive query: {e}")
                # Wait for 12 hours (43200 seconds)
                await asyncio.sleep(43200)
        except asyncio.CancelledError:
            logger.info("Database keep-alive background task cancelled.")
            raise

    app.state.keepalive_task = asyncio.create_task(periodic_db_keepalive())


@app.on_event("shutdown")
async def shutdown_auth_client():
    import asyncio
    from dependencies import close_auth_http_client

    keepalive_task = getattr(app.state, "keepalive_task", None)
    if keepalive_task is not None and not keepalive_task.done():
        keepalive_task.cancel()
        try:
            await keepalive_task
        except asyncio.CancelledError:
            pass
    app.state.keepalive_task = None

    await close_auth_http_client()


# End of main.py
