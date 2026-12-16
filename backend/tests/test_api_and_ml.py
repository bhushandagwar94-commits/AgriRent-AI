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


def test_hybrid_ml_and_catalog_import_workflow(async_db_override):
    from fastapi.testclient import TestClient
    from app.database.seed_reference_data import seed_reference_tables

    client = TestClient(app)
    if True:
        # Login as seeded admin
        login_res = client.post(
            "/api/auth/login",
            json={"email": "admin@test.com", "password": "Admin@123"},
        )
        assert login_res.status_code == 200
        admin_token = login_res.json()["access_token"]

        # Seed reference tables via get_db override
        gen = app.dependency_overrides[get_db]()
        db = next(gen)
        try:
            seed_reference_tables(db)
        finally:
            try:
                next(gen)
            except StopIteration:
                pass

        # Check 28 states + 8 UTs = 36 locations
        loc_res = client.get("/api/catalog/locations")
        assert loc_res.status_code == 200
        assert loc_res.json()["total_states_and_uts"] == 36

        # Check system status endpoint
        sys_res = client.get("/api/admin/system-status", headers=_auth_header(admin_token))
        assert sys_res.status_code == 200
        assert sys_res.json()["supabase"]["database_dialect"] == "sqlite"

        # Check ML evaluation endpoint
        eval_res = client.get("/api/recommendations/evaluation")
        assert eval_res.status_code == 200
        assert "synthetic_benchmark" in eval_res.json()
        assert eval_res.json()["classification_model"]["status"] == "trained"
        assert eval_res.json()["real_usage_telemetry"]["production_accuracy_status"] == "insufficient_real_labels"

        # Check trained classifier endpoint
        cls_res = client.post(
            "/api/recommendations/classify",
            params={"equipment_name": "Kirloskar 5 HP Electric Water Pump", "horsepower_hp": 5.0},
        )
        assert cls_res.status_code == 200
        assert cls_res.json()["predicted_category"]

        # Test CSV import preview -> commit -> rollback (must NOT create rental listings)
        csv_data = (
            "name,brand,model_variant,category,subcategory,source_attribution,hp_numeric\n"
            "Test Electric Pump 2HP,Kirloskar,KP-200,Water Pumps,Electric Water Pumps,Kirloskar Tech Manual,2.0\n"
        ).encode("utf-8")
        prev_res = client.post(
            "/api/admin/catalog/import-file-preview",
            files={"file": ("test.csv", csv_data, "text/csv")},
            headers=_auth_header(admin_token),
        )
        assert prev_res.status_code == 200
        assert prev_res.json()["ready_to_import"] == 1

        commit_res = client.post(
            "/api/admin/catalog/import-file-commit",
            files={"file": ("test.csv", csv_data, "text/csv")},
            headers=_auth_header(admin_token),
        )
        assert commit_res.status_code == 200
        batch_id = commit_res.json()["batch_id"]
        assert commit_res.json()["inserted"] == 1

        # Verify no rental listing was created from catalogue import
        eq_res = client.get("/api/equipment")
        assert eq_res.status_code == 200
        assert eq_res.json()["total"] == 0

        # Rollback batch
        rb_res = client.post(
            f"/api/admin/catalog/import-rollback/{batch_id}",
            headers=_auth_header(admin_token),
        )
        assert rb_res.status_code == 200
        assert rb_res.json()["rolled_back_records"] == 1


def test_chatbot_assistant_and_booking(async_db_override):
    from fastapi.testclient import TestClient

    client = TestClient(app)

    # Register owner + create 2 equipment listings, and register farmer
    owner_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Ramesh Owner",
            "email": "ramesh@test.com",
            "password": "Password123",
            "role": "owner",
            "district": "Wardha",
            "state": "Maharashtra",
        },
    )
    assert owner_res.status_code == 201
    owner_token = owner_res.json()["access_token"]

    farmer_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Kiran Farmer",
            "email": "kiran@test.com",
            "password": "Password123",
            "role": "farmer",
            "district": "Wardha",
            "state": "Maharashtra",
            "farm_size_acres": 3.0,
        },
    )
    assert farmer_res.status_code == 201
    farmer_token = farmer_res.json()["access_token"]

    eq1 = client.post(
        "/api/equipment",
        json={
            "name": "Kirloskar 3 HP Water Pump",
            "category_group": "Irrigation",
            "category": "Water Pump",
            "description": "3 HP electric water pump for open well irrigation.",
            "rental_price_per_day": 450,
            "min_land_size": 0.5,
            "max_land_capacity": 5.0,
            "horsepower": 3,
            "village": "Seloo",
            "district": "Wardha",
            "state": "Maharashtra",
            "is_available": True,
            "supported_crops": ["Cotton", "Soybean"],
            "supported_activities": ["Irrigation"],
        },
        headers=_auth_header(owner_token),
    )
    assert eq1.status_code == 201
    eq1_id = eq1.json()["id"]

    eq2 = client.post(
        "/api/equipment",
        json={
            "name": "Jain 5 HP Submersible Pump",
            "category_group": "Irrigation",
            "category": "Water Pump",
            "description": "5 HP submersible pump for borewell and large farms.",
            "rental_price_per_day": 700,
            "min_land_size": 1.0,
            "max_land_capacity": 8.0,
            "horsepower": 5,
            "village": "Hinganghat",
            "district": "Wardha",
            "state": "Maharashtra",
            "is_available": True,
            "supported_crops": ["Cotton", "Wheat"],
            "supported_activities": ["Irrigation"],
        },
        headers=_auth_header(owner_token),
    )
    assert eq2.status_code == 201
    eq2_id = eq2.json()["id"]

    # 1. Contextual multi-turn water pump flow
    r1 = client.post("/api/assistant/chat", json={"message": "I need a water pump", "lang": "en"})
    assert r1.status_code == 200
    assert "acres" in r1.json()["reply"].lower()
    ctx = r1.json()["context"]

    r2 = client.post("/api/assistant/chat", json={"message": "2 acres", "lang": "en", "context": ctx})
    assert r2.status_code == 200
    assert "borewell" in r2.json()["reply"].lower()
    ctx = r2.json()["context"]

    r3 = client.post("/api/assistant/chat", json={"message": "well", "lang": "en", "context": ctx})
    assert r3.status_code == 200
    assert "budget" in r3.json()["reply"].lower()
    ctx = r3.json()["context"]

    r4 = client.post("/api/assistant/chat", json={"message": "500", "lang": "en", "context": ctx})
    assert r4.status_code == 200
    assert len(r4.json()["results"]) >= 1

    # 2. Hindi & Marathi multilingual detection
    r_hi = client.post("/api/assistant/chat", json={"message": "कपास के लिए सिंचाई पंप दिखाइए", "lang": "en"})
    assert r_hi.status_code == 200
    assert r_hi.json()["lang"] == "hi"

    r_mr = client.post("/api/assistant/chat", json={"message": "मला फवारणी यंत्र हवे आहे", "lang": "en"})
    assert r_mr.status_code == 200
    assert r_mr.json()["lang"] == "mr"

    # 3. Price calculation & comparison
    r_calc = client.post(
        "/api/assistant/chat",
        json={"message": f"Calculate rental cost for #{eq1_id} for 4 days", "lang": "en"},
    )
    assert r_calc.status_code == 200
    assert "1,800" in r_calc.json()["reply"]

    r_cmp = client.post(
        "/api/assistant/chat",
        json={"message": f"Compare #{eq1_id} and #{eq2_id}", "lang": "en"},
    )
    assert r_cmp.status_code == 200
    assert len(r_cmp.json()["comparison"]) == 2

    # 4. Unauthorized booking rejected politely
    r_unauth = client.post("/api/assistant/chat", json={"message": f"Book #{eq1_id}", "lang": "en"})
    assert r_unauth.status_code == 200
    assert "log in" in r_unauth.json()["reply"].lower()

    # 5. Authenticated farmer booking flow + status check
    b1 = client.post(
        "/api/assistant/chat",
        json={"message": f"Book #{eq1_id}", "lang": "en"},
        headers=_auth_header(farmer_token),
    )
    assert b1.status_code == 200
    b_ctx = b1.json()["context"]

    start_d = (date.today() + timedelta(days=3)).isoformat()
    end_d = (date.today() + timedelta(days=4)).isoformat()
    b2 = client.post(
        "/api/assistant/chat",
        json={"message": f"{start_d} to {end_d}", "lang": "en", "context": b_ctx},
        headers=_auth_header(farmer_token),
    )
    assert b2.status_code == 200
    assert "confirm booking" in b2.json()["reply"].lower()
    b_ctx = b2.json()["context"]

    b3 = client.post(
        "/api/assistant/chat",
        json={"message": "Confirm Booking", "lang": "en", "context": b_ctx},
        headers=_auth_header(farmer_token),
    )
    assert b3.status_code == 200
    assert "pending" in b3.json()["reply"].lower()

    b_status = client.post(
        "/api/assistant/chat",
        json={"message": "my bookings", "lang": "en"},
        headers=_auth_header(farmer_token),
    )
    assert b_status.status_code == 200
    assert "Booking #" in b_status.json()["reply"]

    # 6. Image upload honest limitation check
    img_res = client.post(
        "/api/assistant/identify-image?lang=en",
        files={"file": ("pump.jpg", b"fakejpegbytes", "image/jpeg")},
    )
    assert img_res.status_code == 200
    assert img_res.json()["recognized"] is False


def test_phase2_availability_and_estimate(async_db_override):
    from fastapi.testclient import TestClient

    client = TestClient(app)

    owner_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "P2 Owner",
            "email": "p2owner@test.com",
            "password": "Password123",
            "role": "owner",
            "district": "Wardha",
            "state": "Maharashtra",
        },
    )
    assert owner_res.status_code == 201
    owner_token = owner_res.json()["access_token"]

    farmer_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "P2 Farmer",
            "email": "p2farmer@test.com",
            "password": "Password123",
            "role": "farmer",
            "district": "Wardha",
            "state": "Maharashtra",
        },
    )
    assert farmer_res.status_code == 201
    farmer_token = farmer_res.json()["access_token"]

    eq_res = client.post(
        "/api/equipment",
        json={
            "name": "P2 Rotavator 6ft",
            "category_group": "Land Preparation",
            "category": "Rotavator",
            "description": "6ft heavy rotavator for soil preparation.",
            "rental_price_per_day": 1400,
            "min_land_size": 0.5,
            "max_land_capacity": 6.0,
            "village": "Seloo",
            "district": "Wardha",
            "state": "Maharashtra",
            "is_available": True,
            "supported_crops": ["Cotton"],
            "supported_activities": ["Land Preparation"],
        },
        headers=_auth_header(owner_token),
    )
    assert eq_res.status_code == 201
    eq_id = eq_res.json()["id"]

    sd = (date.today() + timedelta(days=5)).isoformat()
    ed = (date.today() + timedelta(days=7)).isoformat()

    est = client.get(
        "/api/bookings/estimate",
        params={"equipment_id": eq_id, "start_date": sd, "end_date": ed},
    )
    assert est.status_code == 200
    assert est.json()["total_days"] == 3
    assert est.json()["estimated_total"] == 4200.0
    assert est.json()["is_available_for_dates"] is True

    # Past date rejected
    past = (date.today() - timedelta(days=2)).isoformat()
    past_res = client.post(
        "/api/bookings",
        json={"equipment_id": eq_id, "start_date": past, "end_date": ed},
        headers=_auth_header(farmer_token),
    )
    assert past_res.status_code == 400

    # Create + approve booking -> availability calendar reflects booked range
    b_res = client.post(
        "/api/bookings",
        json={"equipment_id": eq_id, "start_date": sd, "end_date": ed},
        headers=_auth_header(farmer_token),
    )
    assert b_res.status_code == 201
    b_id = b_res.json()["id"]

    avail_pending = client.get(f"/api/equipment/{eq_id}/availability")
    assert avail_pending.status_code == 200
    assert len(avail_pending.json()["pending_ranges"]) == 1

    app_res = client.patch(
        f"/api/bookings/{b_id}/status",
        json={"status": "approved"},
        headers=_auth_header(owner_token),
    )
    assert app_res.status_code == 200

    avail_booked = client.get(f"/api/equipment/{eq_id}/availability")
    assert avail_booked.status_code == 200
    assert len(avail_booked.json()["booked_ranges"]) == 1

    # Estimate now shows dates unavailable
    est_after = client.get(
        "/api/bookings/estimate",
        params={"equipment_id": eq_id, "start_date": sd, "end_date": ed},
    )
    assert est_after.status_code == 200
    assert est_after.json()["is_available_for_dates"] is False


def test_phase3_india_availability_and_image_guard(async_db_override):
    from fastapi.testclient import TestClient

    client = TestClient(app)

    res = client.get("/api/equipment/india-availability")
    assert res.status_code == 200
    data = res.json()
    assert data["total_states_and_uts"] == 36
    assert data["listings_with_coordinates"] == 0
    assert "catalog_reference_count" in data

    bad_img = client.post(
        "/api/assistant/identify-image",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad_img.status_code == 400
