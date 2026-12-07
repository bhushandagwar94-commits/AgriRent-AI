"""Comprehensive backend API and ML recommendation tests for AgriRent AI."""

import asyncio
from datetime import date, timedelta
from pathlib import Path
import sys

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import hash_password
from app.database.session import Base, get_db
from app.main import app
from app.ml.recommendation import recommend_equipment
from app.models.models import User


@pytest.fixture()
def async_db_override(tmp_path):
    db_file = tmp_path / "test_agrirent.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    db.add(
        User(
            full_name="Test Admin",
            email="admin@test.com",
            password_hash=hash_password("Admin@123"),
            role="admin",
            is_active=True,
        )
    )
    db.commit()
    db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_full_farmer_owner_admin_workflow(async_db_override):
    async def _run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. Register Owner
            res = await client.post(
                "/api/auth/register",
                json={
                    "full_name": "Suresh Owner",
                    "email": "owner@test.com",
                    "phone": "9876543210",
                    "password": "Password123",
                    "role": "owner",
                    "business_name": "Suresh Agro",
                    "village": "Seloo",
                    "district": "Wardha",
                    "state": "Maharashtra",
                },
            )
            assert res.status_code == 201
            owner_token = res.json()["access_token"]

            # 2. Register Farmer
            res = await client.post(
                "/api/auth/register",
                json={
                    "full_name": "Mahesh Farmer",
                    "email": "farmer@test.com",
                    "phone": "9876543211",
                    "password": "Password123",
                    "role": "farmer",
                    "village": "Seloo",
                    "district": "Wardha",
                    "state": "Maharashtra",
                    "farm_size_acres": 3.0,
                    "primary_crops": "Cotton",
                },
            )
            assert res.status_code == 201
            farmer_token = res.json()["access_token"]

            # 3. Farmer cannot create equipment
            eq_payload = {
                "name": "Test Tractor with Rotavator",
                "category": "Tractor with Rotavator",
                "description": "45 HP tractor with 6ft rotavator for cotton land preparation.",
                "rental_price_per_day": 1800,
                "min_land_size": 1.0,
                "max_land_capacity": 6.0,
                "village": "Seloo",
                "district": "Wardha",
                "state": "Maharashtra",
                "is_available": True,
                "supported_crops": ["Cotton", "Soybean"],
                "supported_activities": ["Land Preparation", "Soil Preparation"],
            }
            res = await client.post(
                "/api/equipment", json=eq_payload, headers=_auth_header(farmer_token)
            )
            assert res.status_code == 403

            # 4. Owner creates equipment
            res = await client.post(
                "/api/equipment", json=eq_payload, headers=_auth_header(owner_token)
            )
            assert res.status_code == 201
            eq_id = res.json()["id"]

            # 5. Recommendation API returns matching equipment
            start = date.today() + timedelta(days=5)
            end = start + timedelta(days=2)
            res = await client.post(
                "/api/recommendations",
                json={
                    "crop_type": "Cotton",
                    "land_size_acres": 3.0,
                    "farming_activity": "Land Preparation",
                    "max_daily_budget": 2000,
                    "district": "Wardha",
                    "start_date": start.isoformat(),
                    "end_date": end.isoformat(),
                },
            )
            assert res.status_code == 200
            recs = res.json()["recommendations"]
            assert len(recs) == 1
            assert recs[0]["equipment"]["id"] == eq_id
            assert recs[0]["match_score"] > 0

            # 6. Farmer submits booking
            res = await client.post(
                "/api/bookings",
                json={
                    "equipment_id": eq_id,
                    "start_date": start.isoformat(),
                    "end_date": end.isoformat(),
                    "notes": "Need for 3 acres cotton plot.",
                },
                headers=_auth_header(farmer_token),
            )
            assert res.status_code == 201
            booking = res.json()
            assert booking["total_days"] == 3
            assert booking["total_cost"] == 5400.0
            booking_id = booking["id"]

            # 7. Owner approves booking
            res = await client.patch(
                f"/api/bookings/{booking_id}/status",
                json={"status": "approved", "owner_response_note": "Confirmed!"},
                headers=_auth_header(owner_token),
            )
            assert res.status_code == 200
            assert res.json()["status"] == "approved"

            # 8. Overlapping booking must be rejected with 409 Conflict
            res = await client.post(
                "/api/bookings",
                json={
                    "equipment_id": eq_id,
                    "start_date": (start + timedelta(days=1)).isoformat(),
                    "end_date": (end + timedelta(days=1)).isoformat(),
                },
                headers=_auth_header(farmer_token),
            )
            assert res.status_code == 409

            # 9. Review before completion must fail (400)
            res = await client.post(
                "/api/reviews",
                json={"booking_id": booking_id, "rating": 5, "comment": "Great tractor!"},
                headers=_auth_header(farmer_token),
            )
            assert res.status_code == 400

            # 10. Owner marks booking completed, then farmer submits review
            res = await client.patch(
                f"/api/bookings/{booking_id}/status",
                json={"status": "completed"},
                headers=_auth_header(owner_token),
            )
            assert res.status_code == 200

            res = await client.post(
                "/api/reviews",
                json={"booking_id": booking_id, "rating": 5, "comment": "Very smooth operation."},
                headers=_auth_header(farmer_token),
            )
            assert res.status_code == 201
            assert res.json()["rating"] == 5

            # 11. Non-admin cannot access admin dashboard
            res = await client.get("/api/admin/dashboard", headers=_auth_header(farmer_token))
            assert res.status_code == 403

            # 12. Admin logs in and views dashboard
            res = await client.post(
                "/api/auth/login",
                json={"email": "admin@test.com", "password": "Admin@123"},
            )
            assert res.status_code == 200
            admin_token = res.json()["access_token"]

            res = await client.get("/api/admin/dashboard", headers=_auth_header(admin_token))
            assert res.status_code == 200
            stats = res.json()
            assert stats["total_farmers"] == 1
            assert stats["total_owners"] == 1
            assert stats["total_equipment"] == 1
            assert stats["completed_bookings"] == 1
            assert stats["total_reviews"] == 1

    asyncio.run(_run())


def test_ml_filtering_budget_capacity_availability():
    records = [
        {
            "id": 1,
            "name": "Expensive Harvester",
            "category": "Combine Harvester",
            "rental_price_per_day": 4500,
            "min_land_size": 1.0,
            "max_land_capacity": 15.0,
            "district": "Wardha",
            "state": "Maharashtra",
            "is_active": True,
            "is_available": True,
            "supported_crops": ["Cotton", "Wheat"],
            "supported_activities": ["Land Preparation"],
        },
        {
            "id": 2,
            "name": "Unavailable Rotavator",
            "category": "Rotavator",
            "rental_price_per_day": 1500,
            "min_land_size": 0.5,
            "max_land_capacity": 5.0,
            "district": "Wardha",
            "state": "Maharashtra",
            "is_active": True,
            "is_available": False,
            "supported_crops": ["Cotton"],
            "supported_activities": ["Land Preparation"],
        },
        {
            "id": 3,
            "name": "Small Power Tiller",
            "category": "Power Tiller",
            "rental_price_per_day": 900,
            "min_land_size": 0.5,
            "max_land_capacity": 2.0,
            "district": "Wardha",
            "state": "Maharashtra",
            "is_active": True,
            "is_available": True,
            "supported_crops": ["Cotton"],
            "supported_activities": ["Land Preparation"],
        },
        {
            "id": 4,
            "name": "Suitable Tractor with Rotavator",
            "category": "Tractor with Rotavator",
            "rental_price_per_day": 1800,
            "min_land_size": 1.0,
            "max_land_capacity": 6.0,
            "district": "Wardha",
            "state": "Maharashtra",
            "is_active": True,
            "is_available": True,
            "supported_crops": ["Cotton", "Soybean"],
            "supported_activities": ["Land Preparation"],
        },
    ]

    out = recommend_equipment(
        equipment_records=records,
        crop_type="Cotton",
        land_size_acres=3.0,
        farming_activity="Land Preparation",
        max_daily_budget=2000,
        district="Wardha",
    )
    assert out["total_evaluated"] == 4
    assert out["total_eligible"] == 1
    assert out["results"][0]["equipment_id"] == 4

    out_empty = recommend_equipment(
        equipment_records=records,
        crop_type="Cotton",
        land_size_acres=3.0,
        farming_activity="Land Preparation",
        max_daily_budget=500,
    )
    assert out_empty["total_eligible"] == 0
    assert out_empty["results"] == []
