# Testing Report – AgriRent AI

## 1. Automated Backend Tests (`backend/tests/test_api_and_ml.py`)
Executed with `python -m pytest -p no:anyio`:
- `test_ml_filtering_budget_capacity_availability` — Verifies Stage 1 hard eligibility filtering (budget, land capacity, availability) and Cosine Similarity ranking.
- `test_hybrid_ml_and_catalog_import_workflow` — Verifies 36 Indian states/UTs API, `/api/admin/system-status`, `/api/recommendations/evaluation`, `/api/recommendations/classify`, and CSV import preview/commit/rollback (ensuring catalogue imports never create rental listings).
- `test_chatbot_assistant_and_booking` — Verifies multi-turn contextual water pump flow, Hindi/Marathi language detection, price calculation, equipment comparison, unauthorized booking rejection, authenticated booking creation + status tracking, and honest image-upload limitation response.
- `test_full_farmer_owner_admin_workflow` — Full end-to-end Farmer/Owner/Admin registration, listing creation, date-conflict booking validation, owner approval, and review workflow.
- `test_phase2_availability_and_estimate` — Verifies `GET /api/bookings/estimate`, past-date booking rejection, and `GET /api/equipment/{id}/availability` pending/booked range tracking.
- `test_phase3_india_availability_and_image_guard` — Verifies `GET /api/equipment/india-availability` (36 states & UTs, separate catalogue count, 0 invented GPS coords) and `POST /api/assistant/identify-image` file-type validation.

**Latest Run:** `python -m pytest -p no:anyio -v` → **6 passed**.

## 2. Frontend Build Verification
- `npm run build` (`vite build`) in `frontend/` compiles without errors into `frontend/dist/`.

## 3. Database Integrity Verification
- Verified `agrirent_dev.db` row counts preserved after all exports and tests (`users = 5`, `equipment = 124`, `equipment_catalog = 1,052`).
