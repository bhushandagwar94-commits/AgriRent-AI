"""Main FastAPI application entry point for AgriRent AI."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import admin, assistant, auth, bookings, catalog, equipment, recommendations, reviews
from app.core.config import get_settings
from app.database.import_catalog import import_master_catalog
from app.database.seed import seed_initial_data
from app.database.seed_reference_data import seed_reference_tables
from app.database.session import Base, SessionLocal, engine, ensure_sqlite_schema

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database tables, upload directory, and demo seed data on startup."""
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema()
    upload_path = Path(settings.UPLOAD_DIR)
    upload_path.mkdir(parents=True, exist_ok=True)

    db = SessionLocal()
    try:
        seed_initial_data(db)
        import_master_catalog(db)
        seed_reference_tables(db)
    finally:
        db.close()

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
    """Simple health check endpoint."""
    return {"status": "ok", "service": "AgriRent AI API"}

