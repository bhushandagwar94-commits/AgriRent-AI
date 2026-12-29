"""SQLAlchemy database engine, session factory, and Base model."""

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import get_settings

settings = get_settings()

def _normalize_database_url(raw_url: str) -> str:
    url = raw_url.strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url

DATABASE_URL = _normalize_database_url(settings.DATABASE_URL)

connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
elif DATABASE_URL.startswith("postgresql"):
    connect_args = {"connect_timeout": 10}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

# Enable foreign keys when running on SQLite in local dev/test mode
if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency that yields a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_sqlite_schema() -> None:
    """Safely add new India-edition columns to an existing SQLite dev database."""
    if not DATABASE_URL.startswith("sqlite"):
        return
    migrations = {
        "farmer_profiles": [
            ("taluka", "VARCHAR(100)"),
            ("pin_code", "VARCHAR(10)"),
        ],
        "owner_profiles": [
            ("is_chc", "BOOLEAN NOT NULL DEFAULT 0"),
            ("taluka", "VARCHAR(100)"),
            ("pin_code", "VARCHAR(10)"),
        ],
        "equipment": [
            ("name_hi", "VARCHAR(200)"),
            ("name_mr", "VARCHAR(200)"),
            ("description_hi", "TEXT"),
            ("description_mr", "TEXT"),
            ("category_group", "VARCHAR(80) NOT NULL DEFAULT 'Land Preparation'"),
            ("subcategory", "VARCHAR(100)"),
            ("brand_model", "VARCHAR(150)"),
            ("condition", "VARCHAR(50) NOT NULL DEFAULT 'Good'"),
            ("pricing_unit", "VARCHAR(30) NOT NULL DEFAULT 'per_day'"),
            ("security_deposit", "FLOAT"),
            ("operator_available", "BOOLEAN NOT NULL DEFAULT 0"),
            ("service_based", "BOOLEAN NOT NULL DEFAULT 0"),
            ("capacity_unit", "VARCHAR(40) NOT NULL DEFAULT 'acres/day'"),
            ("horsepower", "INTEGER"),
            ("tank_capacity_litres", "INTEGER"),
            ("taluka", "VARCHAR(100)"),
            ("pin_code", "VARCHAR(10)"),
            ("latitude", "FLOAT"),
            ("longitude", "FLOAT"),
            ("listing_status", "VARCHAR(30) NOT NULL DEFAULT 'unverified_owner'"),
            ("catalog_item_id", "INTEGER"),
        ],
        "bookings": [
            ("with_operator", "BOOLEAN NOT NULL DEFAULT 0"),
            ("booking_type", "VARCHAR(30) NOT NULL DEFAULT 'rental'"),
        ],
        "equipment_catalog": [
            ("engine_type", "VARCHAR(80)"),
            ("fuel_type", "VARCHAR(60)"),
            ("reference_price_inr", "FLOAT"),
            ("stock_status", "VARCHAR(40) NOT NULL DEFAULT 'available_reference'"),
            ("verification_status", "VARCHAR(40) NOT NULL DEFAULT 'verified_reference'"),
            ("is_published", "BOOLEAN NOT NULL DEFAULT 1"),
            ("is_archived", "BOOLEAN NOT NULL DEFAULT 0"),
        ],
    }
    with engine.begin() as conn:
        for table, cols in migrations.items():
            existing = {
                row[1]
                for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
            }
            for col_name, col_def in cols:
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"))

