# System Architecture – AgriRent AI

## 1. High-Level Architecture
- **Frontend:** React 18 + Vite + Tailwind CSS + Framer Motion / React Bits UI (`frontend/`), supporting English, Hindi, and Marathi (`i18next`).
- **Backend:** FastAPI (`backend/app/main.py`) with modular routers (`auth`, `equipment`, `catalog`, `recommendations`, `bookings`, `reviews`, `admin`, `assistant`).
- **Database:** SQLAlchemy ORM supporting SQLite (`agrirent_dev.db`) for local development and Supabase PostgreSQL (`backend/database/supabase_schema.sql` + `supabase_rls.sql`) for production deployment.
- **ML Layer (`backend/app/ml/`):** Scikit-learn + Pandas + NumPy hybrid recommendation engine and supervised equipment classifier (`equipment_classifier.joblib`).
- **Assistant Services (`backend/app/services/assistant/`):** Modular intent detection, multilingual detection, equipment search, ML recommendation, comparison, rental calculator, and authenticated booking assistant.

## 2. Security & Separation of Concerns
- Master reference catalogue (`equipment_catalog` / `equipment_master`) is strictly separated from owner rental listings (`equipment` / `equipment_listings`).
- Frontend communicates exclusively with FastAPI REST endpoints; privileged keys (`SUPABASE_SERVICE_ROLE_KEY`, JWT secrets) remain backend-only.
