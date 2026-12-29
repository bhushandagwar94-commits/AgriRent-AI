"""Main FastAPI application entry point for AgriRent AI."""

import logging
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api.routes import admin, assistant, auth, bookings, catalog, equipment, recommendations, reviews
from app.core.config import get_settings
from app.database.import_catalog import import_master_catalog
from app.database.seed import seed_initial_data
from app.database.seed_reference_data import seed_reference_tables
from app.database.seed_state_equipment import seed_minimum_per_state
from app.database.session import Base, SessionLocal, engine, ensure_sqlite_schema

settings = get_settings()
logger = logging.getLogger("agrirent")


def _run_startup_seeders(create_tables: bool = False) -> None:
    """Create tables (when deferred) and run idempotent seeders."""
    if create_tables:
        logger.info("Creating database tables if needed...")
        Base.metadata.create_all(bind=engine)
        ensure_sqlite_schema()
        logger.info("Database tables ready.")

    db = SessionLocal()
    try:
        logger.info("Running startup seeders...")
        seed_initial_data(db)
        import_master_catalog(db)
        seed_reference_tables(db)
        seed_minimum_per_state(db, min_per_state=50)
        logger.info("Startup seeders completed.")
    except Exception as exc:
        logger.exception("Startup seeding error: %s", exc)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database tables, upload directory, and demo seed data on startup."""
    if (
        settings.ENVIRONMENT.lower() == "production"
        and settings.SECRET_KEY == "change-me-in-production-agrirent-secret-key"
    ):
        logger.warning(
            "Default SECRET_KEY detected in production environment. Set a strong SECRET_KEY in environment variables."
        )
    upload_path = Path(settings.UPLOAD_DIR)
    upload_path.mkdir(parents=True, exist_ok=True)

    if (
        settings.ENVIRONMENT.lower() == "production"
        or not settings.DATABASE_URL.startswith("sqlite")
    ):
        # Run remote DB DDL + seeding in background so Uvicorn binds $PORT immediately on Render
        threading.Thread(
            target=_run_startup_seeders,
            kwargs={"create_tables": True},
            name="agrirent-init",
            daemon=True,
        ).start()
    else:
        Base.metadata.create_all(bind=engine)
        ensure_sqlite_schema()
        _run_startup_seeders(create_tables=False)

    yield


app = FastAPI(
    title="AgriRent AI API",
    description=(
        "Smart Agricultural Equipment Rental & Content-Based Recommendation System "
        "(B.Tech AI & Data Science Major Project)"
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Restrict CORS to configured frontend origin(s)
allowed_origins = [
    origin.strip()
    for origin in settings.FRONTEND_ORIGIN.split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve uploaded equipment images
upload_dir = Path(settings.UPLOAD_DIR)
upload_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(upload_dir)), name="uploads")

# Register API routers
app.include_router(auth.router)
app.include_router(equipment.router)
app.include_router(catalog.router)
app.include_router(recommendations.router)
app.include_router(bookings.router)
app.include_router(reviews.router)
app.include_router(admin.router)
app.include_router(assistant.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    """Health check endpoint verifying API and database connectivity."""
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        logger.error("Health check database failure: %s", exc)
        raise HTTPException(status_code=503, detail="Database connection unavailable") from exc
    finally:
        db.close()

    return {
        "status": "ok",
        "service": "AgriRent AI API",
        "database": "connected",
        "environment": settings.ENVIRONMENT,
    }

