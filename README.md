# AgriRent AI – AI-Based Agricultural Equipment Rental and Recommendation System

**AI-Based Agricultural Equipment Rental and Recommendation System for Indian Farmers** *(B.Tech Artificial Intelligence & Data Science Major Project)*.

AgriRent AI is a full-stack agricultural technology marketplace and decision-support platform that helps Indian farmers discover, compare, and rent suitable farming equipment based on crop type, farm area, farming activity, daily budget, location, and real-time booking availability.

---

## Problem Statement

Small and marginal farmers across India often cannot afford to purchase expensive machinery such as tractors, rotavators, laser land levelers, combine harvesters, or specialized sprayers. At the same time, Custom Hiring Centres (CHCs) and local equipment owners lack a unified digital platform for transparent rental discovery, schedule management, and crop-aware equipment matching.

## Project Objectives

1. Provide a multilingual (**English**, **हिंदी**, **मराठी**) rental marketplace tailored to Indian agriculture.
2. Separate **Master Equipment Catalogue** reference data (`1,052` models/variants across `24` categories) from **Owner Rental Listings** so farmers never confuse reference specifications with confirmed live rentals.
3. Rank eligible rental equipment using a **Content-Based ML Recommendation Engine** (`Cosine Similarity`) with human-readable explanations.
4. Offer a compact **AgriRent Farmer Assistant** floating chatbot connected to the live catalogue, rental database, and ML recommendation API.
5. Prevent double-bookings through backend date-overlap validation and role-based dashboards for **Farmers**, **Equipment Owners / CHCs**, and **Administrators**.

---

## Key Features (Implemented)

- **Multilingual UI (English, हिंदी, मराठी):** Full farmer-facing interface, equipment names, categories, and chatbot support in 3 languages.
- **Master Equipment Catalogue (`1,052` variants):** Covers tractors, power weeders, brush cutters, sprayers & HTP, water pumps, sprinklers, drip irrigation, ploughs, disc harrows, laser land levelers, seed drills, transplanters, harvesters, threshers, chaff cutters, balers, feed pellet mills, and hand tools.
- **ML Equipment Recommendation Engine (`backend/app/ml/`):**
  - Hard eligibility filtering (active status, availability, date conflict check, daily budget, land capacity, crop & activity compatibility).
  - Content-based ranking via **Scikit-learn** (`OneHotEncoder`, `MinMaxScaler`, `cosine_similarity`) with match scores and explanations.
  - Offline evaluation script (`backend/app/ml/evaluation.py`) computing `Precision@K` and `Recall@K`.
- **AgriRent Farmer Assistant Chatbot (`POST /api/assistant/chat`):**
  - Floating mobile-sized chat widget with quick actions, multi-turn water-pump follow-ups, equipment search, ML recommendations, and booking guidance in EN/HI/MR.
- **Role-Based Dashboards:**
  - **Farmer:** Browse/save equipment, request rentals, view booking status, submit post-rental reviews, manage farm profile.
  - **Owner / CHC:** Add/edit/delete listings, upload equipment photos, approve/reject/complete bookings, track completed rental earnings.
  - **Admin:** India-wide state/district/category analytics, user & equipment moderation, review visibility control, and master catalogue management (search, archive/restore, duplicate-checked import APIs).

---

## Technology Stack

- **Frontend:** React 18, Vite 5, Tailwind CSS v4, React Router v6, Axios, i18next, Framer Motion / Motion, GSAP, React Bits UI components (`GhostFibers`, `Aurora`, `Particles`, `PillNav`, `SpotlightCard`, `GlareHover`, `BlurText`, `GradientText`, `CountUp`, `Magnet`, `SpringCheck`, `SpecularButton`).
- **Backend:** FastAPI, Uvicorn, SQLAlchemy 2, Pydantic v2, PyJWT, bcrypt.
- **Machine Learning:** Python, Pandas, NumPy, Scikit-learn.
- **Database:** SQLite (`agrirent_dev.db` for local development) / MySQL 8.0+ (`backend/database/schema.sql`).

---

## Environment Variable Setup

Copy `.env.example` to `backend/.env` and configure your values (never commit `backend/.env` or real secrets):

```env
DATABASE_URL=sqlite:///./agrirent_dev.db
# For MySQL: mysql+pymysql://username:password@localhost:3306/agrirent_ai
SECRET_KEY=replace-with-a-strong-random-secret-key-at-least-32-chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
FRONTEND_ORIGIN=http://localhost:5173
UPLOAD_DIR=uploads
MAX_UPLOAD_SIZE_MB=5
```

---

## Setup Instructions

### 1. Backend Setup (FastAPI + ML + Database)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- **Swagger API Docs:** `http://127.0.0.1:8000/docs`
- **Database Initialization:** On startup, `lifespan` runs `Base.metadata.create_all()`, `ensure_sqlite_schema()`, `seed_initial_data()` (loading `dataset/sample_equipment.csv` and demo accounts), and `import_master_catalog()` (loading `catalog_data.json` and `machinepoint_catalog.py`).
- **MySQL Option:** Execute `mysql -u root -p < backend/database/schema.sql` and set `DATABASE_URL` in `backend/.env`.

### 2. Frontend Setup (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

- Open `http://localhost:5173` in your browser.
- Production build: `npm run build`

### 3. API Usage Overview

- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `GET /api/equipment`, `GET /api/equipment/{id}`, `GET /api/equipment/regions`
- `GET /api/catalog`, `GET /api/catalog/categories`, `GET /api/catalog/{id}`
- `POST /api/recommendations`
- `POST /api/assistant/chat`
- `POST /api/bookings`, `GET /api/bookings/my`, `PATCH /api/bookings/{id}/status`
- `GET /api/admin/dashboard`, `GET /api/admin/catalog`, `POST /api/admin/catalog/import-preview`

---

## Demo Accounts (Synthetic Seed Data)

| Role | Email | Password |
| :--- | :--- | :--- |
| Farmer | `farmer@agrirent.in` | `Farmer@123` |
| Equipment Owner | `owner1@agrirent.in` | `Owner@123` |
| Administrator | `admin@agrirent.in` | `Admin@123` |

---

## Screenshots

> Add screenshots of the Homepage, Equipment Marketplace, AI Recommendations, Farmer Assistant Chatbot, and Dashboards in `docs/screenshots/` and link them here.

---

## Project Structure

```text
AgriRent-AI/
├── frontend/
│   ├── public/images/         # Hero, equipment, and master catalogue images
│   └── src/
│       ├── components/        # Navbar, EquipmentCard, DashboardShell, FarmerAssistantWidget, React Bits UI
│       ├── context/           # AuthContext, LanguageContext
│       ├── i18n/              # en.json, hi.json, mr.json
│       ├── pages/             # Home, Browse, Catalog, Recommend, Detail, Login, Register, Dashboards
│       └── styles/            # Tailwind v4 & theme tokens
├── backend/
│   ├── app/
│   │   ├── api/routes/        # auth, equipment, catalog, recommendations, assistant, bookings, reviews, admin
│   │   ├── core/              # config, security, india_regions
│   │   ├── database/          # session, seed, import_catalog, machinepoint_catalog, catalog_data.json
│   │   ├── ml/                # preprocessing.py, recommendation.py, evaluation.py
│   │   ├── models/            # SQLAlchemy ORM models
│   │   └── schemas/           # Pydantic schemas
│   ├── database/schema.sql    # MySQL 8.0+ DDL schema
│   ├── tests/                 # Pytest API & ML tests
│   └── requirements.txt
├── dataset/                   # Synthetic equipment CSV & dataset docs
├── docs/                      # Project documentation
├── .env.example
├── .gitignore
└── README.md
```

---

## Future Enhancements

- Online payment gateway integration (UPI / Razorpay) with escrow settlement.
- GPS-based live distance calculation and delivery route tracking.
- Weather-aware crop calendar alerts and seasonal equipment demand forecasting.
- Native mobile app (React Native) for offline-first rural CHC bookings.
