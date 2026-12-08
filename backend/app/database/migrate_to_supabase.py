"""Safe SQLite-to-Supabase PostgreSQL Migration and Verification Tool.

Usage:
    Set DATABASE_URL in backend/.env to your Supabase PostgreSQL URI:
        DATABASE_URL=postgresql+psycopg://postgres.<ref>:<pass>@aws-0-<region>.pooler.supabase.com:6543/postgres?sslmode=require
    Then run:
        python -m app.database.migrate_to_supabase --verify

Guarantees:
- Creates a timestamped backup of agrirent_dev.db before migrating.
- Never deletes agrirent_dev.db.
- Idempotent: avoids duplicate records when re-run.
- Keeps master equipment catalogue strictly separate from owner rental listings.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.core.india_regions import INDIA_STATES_AND_DISTRICTS
from app.database.seed_reference_data import UNION_TERRITORIES
from app.database.session import _normalize_database_url

BACKEND_DIR = Path(__file__).resolve().parents[2]
DEFAULT_SQLITE_PATH = BACKEND_DIR / "agrirent_dev.db"


def backup_sqlite_db(sqlite_path: Path) -> Path:
    if not sqlite_path.exists():
        raise FileNotFoundError(f"Source SQLite database not found: {sqlite_path}")
    backup_dir = BACKEND_DIR / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"agrirent_dev_backup_{ts}.db"
    shutil.copy2(sqlite_path, backup_path)
    return backup_path


def run_migration(sqlite_path: Path = DEFAULT_SQLITE_PATH, verify_only: bool = False) -> dict:
    settings = get_settings()
    target_url = _normalize_database_url(settings.DATABASE_URL)
    if not target_url.startswith("postgresql"):
        raise RuntimeError(
            "Target DATABASE_URL must point to Supabase PostgreSQL (postgresql+psycopg://...). "
            f"Current DATABASE_URL is: {settings.DATABASE_URL.split('://')[0]}"
        )

    backup_path = backup_sqlite_db(sqlite_path)
    src = sqlite3.connect(str(sqlite_path))
    src.row_factory = sqlite3.Row
    pg_engine = create_engine(target_url, pool_pre_ping=True)

    counts: dict[str, dict[str, int]] = {}

    if not verify_only:
        with pg_engine.begin() as conn:
            # 1. States & Districts (28 States + 8 UTs)
            for state_name, dists in INDIA_STATES_AND_DISTRICTS.items():
                conn.execute(
                    text(
                        "INSERT INTO public.states (name, is_union_territory) "
                        "VALUES (:name, :ut) ON CONFLICT (name) DO NOTHING"
                    ),
                    {"name": state_name, "ut": state_name in UNION_TERRITORIES},
                )
                state_id = conn.execute(
                    text("SELECT id FROM public.states WHERE name = :name"),
                    {"name": state_name},
                ).scalar_one()
                for d in dists:
                    conn.execute(
                        text(
                            "INSERT INTO public.districts (state_id, name) "
                            "VALUES (:sid, :name) ON CONFLICT (state_id, name) DO NOTHING"
                        ),
                        {"sid": state_id, "name": d},
                    )

            # 2. Users -> profiles + role profiles
            user_id_map: dict[int, int] = {}
            for u in src.execute("SELECT * FROM users").fetchall():
                conn.execute(
                    text(
                        "INSERT INTO public.profiles (full_name, email, phone, password_hash, role, is_active, created_at, updated_at) "
                        "VALUES (:fn, :em, :ph, :pw, :rl, :act, :ca, :ua) ON CONFLICT (email) DO NOTHING"
                    ),
                    {
                        "fn": u["full_name"],
                        "em": u["email"],
                        "ph": u["phone"],
                        "pw": u["password_hash"],
                        "rl": u["role"],
                        "act": bool(u["is_active"]),
                        "ca": u["created_at"],
                        "ua": u["updated_at"],
                    },
                )
                pg_uid = conn.execute(
                    text("SELECT id FROM public.profiles WHERE email = :em"),
                    {"em": u["email"]},
                ).scalar_one()
                user_id_map[u["id"]] = pg_uid
                if u["role"] == "admin":
                    conn.execute(
                        text(
                            "INSERT INTO public.admin_profiles (user_id) VALUES (:uid) ON CONFLICT (user_id) DO NOTHING"
                        ),
                        {"uid": pg_uid},
                    )

            for fp in src.execute("SELECT * FROM farmer_profiles").fetchall():
                pg_uid = user_id_map.get(fp["user_id"])
                if pg_uid:
                    conn.execute(
                        text(
                            "INSERT INTO public.farmer_profiles (user_id, village, taluka, district, state, pin_code, farm_size_acres, primary_crops) "
                            "VALUES (:uid, :v, :t, :d, :s, :p, :a, :c) ON CONFLICT (user_id) DO NOTHING"
                        ),
                        {
                            "uid": pg_uid,
                            "v": fp["village"],
                            "t": fp["taluka"],
                            "d": fp["district"],
                            "s": fp["state"],
                            "p": fp["pin_code"],
                            "a": fp["farm_size_acres"],
                            "c": fp["primary_crops"],
                        },
                    )

            for op in src.execute("SELECT * FROM owner_profiles").fetchall():
                pg_uid = user_id_map.get(op["user_id"])
                if pg_uid:
                    conn.execute(
                        text(
                            "INSERT INTO public.owner_profiles (user_id, business_name, is_chc, village, taluka, district, state, pin_code, address) "
                            "VALUES (:uid, :bn, :chc, :v, :t, :d, :s, :p, :addr) ON CONFLICT (user_id) DO NOTHING"
                        ),
                        {
                            "uid": pg_uid,
                            "bn": op["business_name"],
                            "chc": bool(op["is_chc"]),
                            "v": op["village"],
                            "t": op["taluka"],
                            "d": op["district"],
                            "s": op["state"],
                            "p": op["pin_code"],
                            "addr": op["address"],
                        },
                    )

            # 3. Equipment Categories, Subcategories & Master Catalogue
            cat_id_map: dict[int, int] = {}
            for c in src.execute("SELECT * FROM equipment_categories").fetchall():
                conn.execute(
                    text(
                        "INSERT INTO public.equipment_categories (name, name_hi, name_mr, slug) "
                        "VALUES (:n, :hi, :mr, :sl) ON CONFLICT (name) DO NOTHING"
                    ),
                    {"n": c["name"], "hi": c["name_hi"], "mr": c["name_mr"], "sl": c["slug"]},
                )
                cat_id_map[c["id"]] = conn.execute(
                    text("SELECT id FROM public.equipment_categories WHERE name = :n"),
                    {"n": c["name"]},
                ).scalar_one()

            sub_id_map: dict[int, int] = {}
            for s in src.execute("SELECT * FROM equipment_subcategories").fetchall():
                pg_cid = cat_id_map.get(s["category_id"])
                if pg_cid:
                    conn.execute(
                        text(
                            "INSERT INTO public.equipment_subcategories (category_id, name, name_hi, name_mr) "
                            "VALUES (:cid, :n, :hi, :mr) ON CONFLICT (category_id, name) DO NOTHING"
                        ),
                        {"cid": pg_cid, "n": s["name"], "hi": s["name_hi"], "mr": s["name_mr"]},
                    )
                    sub_id_map[s["id"]] = conn.execute(
                        text(
                            "SELECT id FROM public.equipment_subcategories WHERE category_id = :cid AND name = :n"
                        ),
                        {"cid": pg_cid, "n": s["name"]},
                    ).scalar_one()

            for item in src.execute("SELECT * FROM equipment_catalog").fetchall():
                pg_cid = cat_id_map.get(item["category_id"])
                pg_sid = sub_id_map.get(item["subcategory_id"])
                if not pg_cid or not pg_sid:
                    continue
                src_name = item["source_attribution"] or "Machine Point / Manufacturer Reference"
                conn.execute(
                    text(
                        "INSERT INTO public.equipment_sources (name, reference_url) "
                        "VALUES (:n, :u) ON CONFLICT (name) DO NOTHING"
                    ),
                    {"n": src_name, "u": item["reference_url"]},
                )
                source_id = conn.execute(
                    text("SELECT id FROM public.equipment_sources WHERE name = :n"),
                    {"n": src_name},
                ).scalar_one()

                std_code = f"CAT-{item['id']:05d}"
                conn.execute(
                    text(
                        "INSERT INTO public.equipment_master "
                        "(standard_code, category_id, subcategory_id, source_id, name, name_hi, name_mr, product_type, farming_purpose, applicable_activities, relevant_crops, verification_status, last_reviewed_at, is_published, is_archived) "
                        "VALUES (:code, :cid, :sid, :src_id, :n, :hi, :mr, :pt, :fp, :act, :cr, :vs, :lr, :pub, :arch) "
                        "ON CONFLICT (standard_code) DO NOTHING"
                    ),
                    {
                        "code": std_code,
                        "cid": pg_cid,
                        "sid": pg_sid,
                        "src_id": source_id,
                        "n": item["name"],
                        "hi": item["name_hi"],
                        "mr": item["name_mr"],
                        "pt": item["product_type"],
                        "fp": item["farming_purpose"],
                        "act": item["suitable_activities"],
                        "cr": item["supported_crops"],
                        "vs": item["verification_status"],
                        "lr": item["last_reviewed_at"],
                        "pub": bool(item["is_published"]),
                        "arch": bool(item["is_archived"]),
                    },
                )
                master_id = conn.execute(
                    text("SELECT id FROM public.equipment_master WHERE standard_code = :code"),
                    {"code": std_code},
                ).scalar_one()

                conn.execute(
                    text(
                        "INSERT INTO public.equipment_variants "
                        "(master_id, brand, model_variant, power_rating, hp_numeric, engine_type, fuel_type, capacity, size_spec, reference_price_inr, stock_status, verification_status, last_reviewed_at) "
                        "VALUES (:mid, :br, :mv, :pr, :hp, :et, :ft, :cap, :sz, :price, :ss, :vs, :lr) "
                        "ON CONFLICT (master_id, brand, model_variant) DO NOTHING"
                    ),
                    {
                        "mid": master_id,
                        "br": item["brand"],
                        "mv": item["model_variant"],
                        "pr": item["power_rating"],
                        "hp": item["hp_numeric"],
                        "et": item["engine_type"],
                        "ft": item["fuel_type"],
                        "cap": item["capacity"],
                        "sz": item["size_spec"],
                        "price": item["reference_price_inr"],
                        "ss": item["stock_status"],
                        "vs": item["verification_status"],
                        "lr": item["last_reviewed_at"],
                    },
                )

            # 4. Owner Rental Listings (Strictly from `equipment`, never from `equipment_catalog`)
            listing_id_map: dict[int, int] = {}
            for eq in src.execute("SELECT * FROM equipment").fetchall():
                pg_owner = user_id_map.get(eq["owner_id"])
                if not pg_owner:
                    continue
                existing_id = conn.execute(
                    text(
                        "SELECT id FROM public.equipment_listings WHERE owner_id = :oid AND name = :n AND district = :d LIMIT 1"
                    ),
                    {"oid": pg_owner, "n": eq["name"], "d": eq["district"]},
                ).scalar()
                if existing_id is None:
                    existing_id = conn.execute(
                        text(
                            "INSERT INTO public.equipment_listings "
                            "(owner_id, name, name_hi, name_mr, category_group, category, subcategory, brand_model, condition, description, description_hi, description_mr, image_url, rental_price_per_day, pricing_unit, security_deposit, operator_available, service_based, min_land_size, max_land_capacity, capacity_unit, horsepower, tank_capacity_litres, village, taluka, district, state, pin_code, latitude, longitude, is_available, is_active, is_demo, listing_status) "
                            "VALUES (:oid, :n, :hi, :mr, :cg, :cat, :sub, :bm, :cond, :desc, :dhi, :dmr, :img, :price, :pu, :dep, :op, :sb, :mls, :mlc, :cu, :hp, :tank, :v, :t, :d, :s, :pin, :lat, :lon, :avail, :act, :demo, :ls) RETURNING id"
                        ),
                        {
                            "oid": pg_owner,
                            "n": eq["name"],
                            "hi": eq["name_hi"],
                            "mr": eq["name_mr"],
                            "cg": eq["category_group"],
                            "cat": eq["category"],
                            "sub": eq["subcategory"],
                            "bm": eq["brand_model"],
                            "cond": eq["condition"],
                            "desc": eq["description"],
                            "dhi": eq["description_hi"],
                            "dmr": eq["description_mr"],
                            "img": eq["image_url"],
                            "price": eq["rental_price_per_day"],
                            "pu": eq["pricing_unit"],
                            "dep": eq["security_deposit"],
                            "op": bool(eq["operator_available"]),
                            "sb": bool(eq["service_based"]),
                            "mls": eq["min_land_size"],
                            "mlc": eq["max_land_capacity"],
                            "cu": eq["capacity_unit"],
                            "hp": eq["horsepower"],
                            "tank": eq["tank_capacity_litres"],
                            "v": eq["village"],
                            "t": eq["taluka"],
                            "d": eq["district"],
                            "s": eq["state"],
                            "pin": eq["pin_code"],
                            "lat": eq["latitude"],
                            "lon": eq["longitude"],
                            "avail": bool(eq["is_available"]),
                            "act": bool(eq["is_active"]),
                            "demo": bool(eq["is_demo"]),
                            "ls": eq["listing_status"],
                        },
                    ).scalar_one()
                listing_id_map[eq["id"]] = existing_id

            # 5. Bookings
            for b in src.execute("SELECT * FROM bookings").fetchall():
                pg_eq = listing_id_map.get(b["equipment_id"])
                pg_farmer = user_id_map.get(b["farmer_id"])
                if not pg_eq or not pg_farmer:
                    continue
                exists = conn.execute(
                    text(
                        "SELECT id FROM public.bookings WHERE equipment_id = :eid AND farmer_id = :fid AND start_date = :sd AND end_date = :ed LIMIT 1"
                    ),
                    {"eid": pg_eq, "fid": pg_farmer, "sd": b["start_date"], "ed": b["end_date"]},
                ).scalar()
                if exists is None:
                    conn.execute(
                        text(
                            "INSERT INTO public.bookings (equipment_id, farmer_id, start_date, end_date, total_days, daily_rate, total_cost, with_operator, booking_type, status, notes, owner_response_note) "
                            "VALUES (:eid, :fid, :sd, :ed, :td, :dr, :tc, :op, :bt, :st, :nt, :orn)"
                        ),
                        {
                            "eid": pg_eq,
                            "fid": pg_farmer,
                            "sd": b["start_date"],
                            "ed": b["end_date"],
                            "td": b["total_days"],
                            "dr": b["daily_rate"],
                            "tc": b["total_cost"],
                            "op": bool(b["with_operator"]),
                            "bt": b["booking_type"],
                            "st": b["status"],
                            "nt": b["notes"],
                            "orn": b["owner_response_note"],
                        },
                    )

    # Verification: Compare SQLite vs PostgreSQL row counts
    table_pairs = [
        ("users", "public.profiles"),
        ("farmer_profiles", "public.farmer_profiles"),
        ("owner_profiles", "public.owner_profiles"),
        ("equipment_categories", "public.equipment_categories"),
        ("equipment_subcategories", "public.equipment_subcategories"),
        ("equipment_catalog", "public.equipment_master"),
        ("equipment", "public.equipment_listings"),
        ("bookings", "public.bookings"),
    ]
    with pg_engine.connect() as conn:
        for src_tbl, dst_tbl in table_pairs:
            src_cnt = src.execute(f"SELECT COUNT(*) FROM {src_tbl}").fetchone()[0]
            dst_cnt = conn.execute(text(f"SELECT COUNT(*) FROM {dst_tbl}")).scalar_one()
            counts[dst_tbl] = {"sqlite_source": src_cnt, "supabase_target": dst_cnt}

    src.close()
    return {"backup_file": str(backup_path), "verification": counts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate AgriRent AI SQLite DB to Supabase PostgreSQL")
    parser.add_argument("--verify", action="store_true", help="Only verify counts without inserting")
    args = parser.parse_args()
    result = run_migration(verify_only=args.verify)
    print(json.dumps(result, indent=2))
