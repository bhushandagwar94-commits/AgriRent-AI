"""Supabase PostgreSQL, Auth JWT, and Storage integration service."""

from __future__ import annotations

import uuid
from typing import Any

import httpx
import jwt
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings


def is_supabase_db_configured() -> bool:
    settings = get_settings()
    url = (settings.DATABASE_URL or "").lower()
    return url.startswith("postgres://") or url.startswith("postgresql")


def is_supabase_api_configured() -> bool:
    settings = get_settings()
    return bool(settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY)


def get_supabase_status(db: Session | None = None) -> dict[str, Any]:
    """Return honest, real-time status of database and Supabase integration."""
    settings = get_settings()
    db_is_postgres = is_supabase_db_configured()
    api_configured = is_supabase_api_configured()
    db_connected = False
    db_dialect = "postgresql" if db_is_postgres else "sqlite"

    if db is not None:
        try:
            db.execute(text("SELECT 1"))
            db_connected = True
        except Exception:
            db_connected = False

    return {
        "database_dialect": db_dialect,
        "database_connected": db_connected,
        "supabase_postgresql_configured": db_is_postgres,
        "supabase_api_configured": api_configured,
        "supabase_auth_jwt_configured": bool(settings.SUPABASE_JWT_SECRET),
        "storage_backend": settings.STORAGE_BACKEND if api_configured else "local",
        "storage_bucket": settings.SUPABASE_STORAGE_BUCKET,
        "connection_status": (
            "connected_supabase_postgres"
            if (db_is_postgres and db_connected)
            else "local_sqlite_fallback"
            if db_connected
            else "disconnected"
        ),
    }


def decode_supabase_jwt(token: str) -> dict[str, Any] | None:
    """Verify a Supabase Auth JWT if SUPABASE_JWT_SECRET is configured."""
    settings = get_settings()
    if not settings.SUPABASE_JWT_SECRET:
        return None
    try:
        return jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated",
        )
    except jwt.PyJWTError:
        return None


def upload_to_supabase_storage(
    file_bytes: bytes,
    original_filename: str,
    content_type: str = "image/jpeg",
) -> str | None:
    """Upload equipment photo to Supabase Storage bucket and return public URL.

    Returns None if Supabase Storage is not configured or upload fails,
    allowing callers to fall back to local /uploads storage.
    """
    settings = get_settings()
    if settings.STORAGE_BACKEND != "supabase" or not is_supabase_api_configured():
        return None

    ext = "jpg"
    if "." in original_filename:
        ext = original_filename.rsplit(".", 1)[-1].lower()
    object_path = f"equipment/{uuid.uuid4().hex}.{ext}"
    base_url = settings.SUPABASE_URL.rstrip("/")
    bucket = settings.SUPABASE_STORAGE_BUCKET
    upload_url = f"{base_url}/storage/v1/object/{bucket}/{object_path}"

    headers = {
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
        "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
        "Content-Type": content_type,
        "x-upsert": "true",
    }

    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(upload_url, content=file_bytes, headers=headers)
            if resp.status_code in (200, 201):
                return f"{base_url}/storage/v1/object/public/{bucket}/{object_path}"
    except httpx.HTTPError:
        return None
    return None
