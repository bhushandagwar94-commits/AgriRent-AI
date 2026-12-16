"""Safe, read-only SQL-to-CSV dataset exporter for AgriRent AI.

Exports existing SQL database tables into structured UTF-8 CSV files under `dataset/`
and `dataset/raw/` without modifying, overwriting, or deleting any SQL records.

Usage:
    python -m app.database.export_datasets
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from app.database.session import engine

ROOT_DIR = Path(__file__).resolve().parents[3]
DATASET_DIR = ROOT_DIR / "dataset"
RAW_DIR = DATASET_DIR / "raw"
PROCESSED_DIR = DATASET_DIR / "processed"
EXTERNAL_DIR = DATASET_DIR / "external_sources"
REPORTS_DIR = DATASET_DIR / "reports"


def ensure_dataset_dirs() -> None:
    for d in (DATASET_DIR, RAW_DIR, PROCESSED_DIR, EXTERNAL_DIR, REPORTS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def export_sql_to_csv() -> dict[str, int]:
    """Read existing SQL tables and export structured CSV datasets."""
    ensure_dataset_dirs()
    export_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    counts: dict[str, int] = {}

    with engine.connect() as conn:
        # 1. Master Equipment Catalogue -> equipment_master.csv & equipment_specifications.csv
        df_catalog = pd.read_sql(
            text(
                """
                SELECT
                    ec.id AS equipment_id,
                    ec.name AS equipment_name,
                    ec.name_hi,
                    ec.name_mr,
                    c.name AS equipment_category,
                    sc.name AS equipment_subcategory,
                    ec.product_type AS equipment_type,
                    ec.brand,
                    ec.model_variant,
                    ec.power_rating,
                    ec.hp_numeric AS horsepower_hp,
                    ec.engine_type,
                    ec.fuel_type,
                    ec.capacity AS equipment_capacity,
                    ec.size_spec,
                    ec.specs_json,
                    ec.farming_purpose,
                    ec.supported_crops AS crop_compatibility,
                    ec.suitable_activities AS farming_activity,
                    ec.search_synonyms,
                    ec.reference_price_inr,
                    ec.stock_status,
                    ec.source_attribution AS data_source,
                    ec.reference_url AS source_url,
                    ec.verification_status,
                    ec.last_reviewed_at,
                    im.image_path,
                    im.image_type
                FROM equipment_catalog ec
                LEFT JOIN equipment_categories c ON c.id = ec.category_id
                LEFT JOIN equipment_subcategories sc ON sc.id = ec.subcategory_id
                LEFT JOIN equipment_images_map im ON im.product_id = ec.id AND im.is_primary = 1
                ORDER BY ec.id ASC
                """
            ),
            conn,
        )
        df_catalog["source_table"] = "equipment_catalog"
        df_catalog["export_date"] = export_ts
        df_catalog.to_csv(DATASET_DIR / "equipment_master.csv", index=False, encoding="utf-8")
        df_catalog.to_csv(RAW_DIR / "sql_equipment_catalog_raw.csv", index=False, encoding="utf-8")
        counts["equipment_master.csv"] = len(df_catalog)

        # Specifications subset
        df_specs = df_catalog[
            [
                "equipment_id",
                "equipment_name",
                "equipment_category",
                "equipment_subcategory",
                "brand",
                "model_variant",
                "power_rating",
                "horsepower_hp",
                "engine_type",
                "fuel_type",
                "equipment_capacity",
                "size_spec",
                "specs_json",
                "farming_purpose",
                "verification_status",
                "data_source",
                "source_url",
                "source_table",
                "export_date",
            ]
        ].copy()
        df_specs.to_csv(DATASET_DIR / "equipment_specifications.csv", index=False, encoding="utf-8")
        counts["equipment_specifications.csv"] = len(df_specs)

        # 2. Rental Listings -> rental_listings.csv
        df_rentals = pd.read_sql(
            text(
                """
                SELECT
                    e.id AS listing_id,
                    e.owner_id,
                    e.catalog_item_id,
                    e.name AS equipment_name,
                    e.category_group,
                    e.category AS equipment_category,
                    e.subcategory AS equipment_subcategory,
                    e.brand_model,
                    e.condition,
                    e.rental_price_per_day AS rental_price_inr,
                    e.pricing_unit,
                    e.security_deposit AS security_deposit_inr,
                    e.operator_available,
                    e.service_based,
                    e.min_land_size AS min_land_size_acres,
                    e.max_land_capacity AS max_land_size_acres,
                    e.capacity_unit,
                    e.horsepower AS horsepower_hp,
                    e.tank_capacity_litres,
                    e.village,
                    e.taluka,
                    e.district,
                    e.state,
                    e.pin_code,
                    e.is_available,
                    e.is_active,
                    e.is_demo,
                    e.listing_status,
                    e.image_url,
                    e.created_at
                FROM equipment e
                ORDER BY e.id ASC
                """
            ),
            conn,
        )
        df_rentals["source_table"] = "equipment"
        df_rentals["export_date"] = export_ts
        df_rentals.to_csv(DATASET_DIR / "rental_listings.csv", index=False, encoding="utf-8")
        df_rentals.to_csv(RAW_DIR / "sql_rental_listings_raw.csv", index=False, encoding="utf-8")
        counts["rental_listings.csv"] = len(df_rentals)

        # 3. Equipment Compatibility -> equipment_compatibility.csv
        df_compat = pd.read_sql(
            text(
                """
                SELECT
                    e.id AS equipment_id,
                    e.name AS equipment_name,
                    e.category AS equipment_category,
                    e.min_land_size AS min_land_size_acres,
                    e.max_land_capacity AS max_land_size_acres,
                    e.capacity_unit,
                    e.horsepower AS horsepower_hp,
                    e.rental_price_per_day AS rental_price_inr,
                    e.district,
                    e.state,
                    e.is_available,
                    e.is_demo,
                    GROUP_CONCAT(DISTINCT ecc.crop_name) AS supported_crops,
                    GROUP_CONCAT(DISTINCT eac.activity_name) AS supported_activities
                FROM equipment e
                LEFT JOIN equipment_crop_compatibility ecc ON ecc.equipment_id = e.id
                LEFT JOIN equipment_activity_compatibility eac ON eac.equipment_id = e.id
                GROUP BY e.id
                ORDER BY e.id ASC
                """
            ),
            conn,
        )
        df_compat["source_table"] = "equipment+compatibility"
        df_compat["export_date"] = export_ts
        df_compat.to_csv(DATASET_DIR / "equipment_compatibility.csv", index=False, encoding="utf-8")
        counts["equipment_compatibility.csv"] = len(df_compat)

        # 4. Farmer Requirements -> farmer_requirements.csv
        df_farmers = pd.read_sql(
            text(
                """
                SELECT
                    fp.id AS requirement_id,
                    'farmer_profile' AS record_origin,
                    fp.user_id AS farmer_id,
                    fp.primary_crops AS crop_type,
                    NULL AS farming_activity,
                    fp.farm_size_acres AS land_size_acres,
                    NULL AS max_daily_budget_inr,
                    fp.village,
                    fp.taluka,
                    fp.district,
                    fp.state,
                    fp.created_at
                FROM farmer_profiles fp
                UNION ALL
                SELECT
                    rh.id AS requirement_id,
                    'recommendation_query' AS record_origin,
                    rh.farmer_id,
                    rh.crop_type,
                    rh.farming_activity,
                    rh.land_size_acres,
                    rh.max_daily_budget AS max_daily_budget_inr,
                    NULL AS village,
                    NULL AS taluka,
                    rh.district,
                    rh.state,
                    rh.created_at
                FROM recommendation_history rh
                """
            ),
            conn,
        )
        df_farmers["source_table"] = "farmer_profiles+recommendation_history"
        df_farmers["export_date"] = export_ts
        df_farmers.to_csv(DATASET_DIR / "farmer_requirements.csv", index=False, encoding="utf-8")
        counts["farmer_requirements.csv"] = len(df_farmers)

        # 5. Recommendation Training Dataset -> recommendation_training.csv
        df_train = df_compat.copy()
        df_fb = pd.read_sql(
            text(
                """
                SELECT
                    equipment_id,
                    SUM(CASE WHEN feedback_type = 'helpful' THEN 1 ELSE 0 END) AS helpful_count,
                    SUM(CASE WHEN feedback_type = 'not_helpful' THEN 1 ELSE 0 END) AS not_helpful_count
                FROM recommendation_feedback
                GROUP BY equipment_id
                """
            ),
            conn,
        )
        if not df_fb.empty:
            df_train = df_train.merge(df_fb, on="equipment_id", how="left")
        else:
            df_train["helpful_count"] = 0
            df_train["not_helpful_count"] = 0
        df_train["helpful_count"] = df_train["helpful_count"].fillna(0).astype(int)
        df_train["not_helpful_count"] = df_train["not_helpful_count"].fillna(0).astype(int)
        df_train.to_csv(DATASET_DIR / "recommendation_training.csv", index=False, encoding="utf-8")
        counts["recommendation_training.csv"] = len(df_train)

    # 6. Summary & Sources
    summary_rows = [
        {"dataset_file": k, "record_count": v, "export_date": export_ts}
        for k, v in counts.items()
    ]
    pd.DataFrame(summary_rows).to_csv(DATASET_DIR / "dataset_summary.csv", index=False, encoding="utf-8")

    sources_rows = [
        {
            "source_id": "SQL-CAT-01",
            "source_name": "AgriRent AI SQLite Master Catalogue (equipment_catalog)",
            "source_type": "internal_sql_export",
            "source_url": "local://backend/agrirent_dev.db",
            "record_count": counts["equipment_master.csv"],
            "download_or_export_date": export_ts,
            "license_or_usage": "Project internal master reference (includes Machine Point & manufacturer specs)",
        },
        {
            "source_id": "SQL-RENT-01",
            "source_name": "AgriRent AI SQLite Rental Listings (equipment)",
            "source_type": "internal_sql_export",
            "source_url": "local://backend/agrirent_dev.db",
            "record_count": counts["rental_listings.csv"],
            "download_or_export_date": export_ts,
            "license_or_usage": "Synthetic demo + registered owner listings",
        },
    ]
    pd.DataFrame(sources_rows).to_csv(DATASET_DIR / "dataset_sources.csv", index=False, encoding="utf-8")
    return counts


if __name__ == "__main__":
    result = export_sql_to_csv()
    print(json.dumps(result, indent=2))
