"""Build combined raw and cleaned agricultural equipment datasets for AgriRent AI.

Combines:
- Existing SQLite master catalogue (`dataset/equipment_master.csv`)
- Existing SQLite owner/demo rental listings (`dataset/rental_listings.csv`)
- Official Government of India FARMECH Implement Master (`dataset/external_sources/ext-gov-02_data.xlsx`)

Outputs:
- `dataset/raw/external_farmech_implements_raw.csv`
- `dataset/processed/combined_equipment_dataset.csv`
- `dataset/processed/classification_dataset.csv`
- `dataset/processed/preprocessing_report.json`
- Updates `dataset/dataset_sources.csv` & `dataset/dataset_summary.csv`
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[3]
DATASET_DIR = ROOT_DIR / "dataset"
RAW_DIR = DATASET_DIR / "raw"
PROCESSED_DIR = DATASET_DIR / "processed"
EXTERNAL_DIR = DATASET_DIR / "external_sources"
REPORTS_DIR = DATASET_DIR / "reports"


def _map_farmech_category(raw_cat: str) -> str:
    low = (raw_cat or "").lower()
    if "tillage" in low or "seed preparation" in low or "land" in low:
        return "Land Preparation"
    if "sowing" in low or "planting" in low:
        return "Sowing and Planting"
    if "harvesting" in low or "reaping" in low:
        return "Harvesting"
    if "post harvest" in low or "primary processing" in low or "chaff" in low:
        return "Post-Harvest"
    if "spray" in low or "plant protection" in low or "drone" in low:
        return "Spraying Equipment"
    if "irrigation" in low or "pump" in low or "drip" in low or "sprinkler" in low:
        return "Irrigation"
    if "horticulture" in low:
        return "Small Tools and Gadgets"
    if "tractor" in low:
        return "Tractors"
    return "Agricultural Implements"


def _parse_farmech_power(text: str) -> tuple[float | None, str]:
    low = (text or "").lower()
    if "manual" in low:
        return 0.0, "Manual"
    if "animal" in low:
        return 1.0, "Animal Drawn"
    m_range = re.search(r"(\d+)\s*-\s*(\d+)\s*bhp", low)
    if m_range:
        hp = (float(m_range.group(1)) + float(m_range.group(2))) / 2.0
        return hp, "Tractor PTO / Hydraulic"
    if "below 20 bhp" in low:
        return 15.0, "Mini Tractor / Power Tiller"
    if "above 35 bhp" in low:
        return 45.0, "Tractor (>35 HP)"
    if "power tiller" in low:
        return 12.0, "Power Tiller"
    if "electric" in low or "motor" in low:
        return np.nan, "Electric"
    if "tractor" in low:
        return 35.0, "Tractor Operated"
    return np.nan, "Not specified"


def parse_farmech_excel() -> pd.DataFrame:
    xlsx_path = EXTERNAL_DIR / "ext-gov-02_data.xlsx"
    if not xlsx_path.exists():
        return pd.DataFrame()

    df_raw = pd.read_excel(xlsx_path, sheet_name="Implement Master")
    rows = []
    for _, r in df_raw.iterrows():
        sub_id = r.get("ImplementSubsidyID")
        raw_name = str(r.get("ImplementSubsidyName") or "").strip()
        if not raw_name:
            continue
        parts = raw_name.split(" - ", 1)
        eq_name = parts[0].strip()
        raw_cat_part = parts[1].strip() if len(parts) > 1 else ""
        hp_val, power_type = _parse_farmech_power(raw_cat_part + " " + eq_name)
        mapped_cat = _map_farmech_category(raw_cat_part + " " + eq_name)
        rows.append(
            {
                "equipment_id": f"FARMECH-{sub_id}",
                "equipment_name": eq_name,
                "equipment_category": mapped_cat,
                "equipment_subcategory": raw_cat_part[:100] if raw_cat_part else mapped_cat,
                "equipment_type": eq_name[:80],
                "crop_compatibility": "Multi-crop (Reference)",
                "farming_activity": mapped_cat,
                "min_land_size": np.nan,
                "max_land_size": np.nan,
                "horsepower_hp": hp_val,
                "equipment_capacity": np.nan,
                "fuel_or_power_type": power_type,
                "operating_requirements": raw_cat_part or "Standard agricultural operation",
                "estimated_rental_price_inr": np.nan,  # Never invent rental prices
                "equipment_specifications": raw_name,
                "data_source": "FARMECH - Ministry of Agriculture & Farmers Welfare (GoI)",
                "source_url": "https://farmech.dac.gov.in/files/Implement_Master.xlsx",
                "verification_status": "official_government_reference",
                "record_origin": "external_government_portal",
            }
        )
    df_out = pd.DataFrame(rows)
    df_out.to_csv(RAW_DIR / "external_farmech_implements_raw.csv", index=False, encoding="utf-8")
    return df_out


def build_combined() -> dict:
    for d in (RAW_DIR, PROCESSED_DIR, REPORTS_DIR):
        d.mkdir(parents=True, exist_ok=True)

    now_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. Load SQL Master Catalogue
    df_sql_cat = pd.read_csv(DATASET_DIR / "equipment_master.csv")
    df_cat_norm = pd.DataFrame(
        {
            "equipment_id": "CAT-" + df_sql_cat["equipment_id"].astype(str),
            "equipment_name": df_sql_cat["equipment_name"].astype(str).str.strip(),
            "equipment_category": df_sql_cat["equipment_category"].fillna("General").astype(str).str.strip(),
            "equipment_subcategory": df_sql_cat["equipment_subcategory"].fillna("General").astype(str).str.strip(),
            "equipment_type": df_sql_cat["equipment_type"].fillna("Implement").astype(str).str.strip(),
            "crop_compatibility": df_sql_cat["crop_compatibility"].fillna("Not specified"),
            "farming_activity": df_sql_cat["farming_activity"].fillna("Not specified"),
            "min_land_size": np.nan,
            "max_land_size": np.nan,
            "horsepower_hp": pd.to_numeric(df_sql_cat["horsepower_hp"], errors="coerce"),
            "equipment_capacity": df_sql_cat["equipment_capacity"],
            "fuel_or_power_type": df_sql_cat["fuel_type"].fillna(df_sql_cat["engine_type"]),
            "operating_requirements": df_sql_cat["farming_purpose"],
            "estimated_rental_price_inr": np.nan,  # Sale ref price != rental price
            "equipment_specifications": df_sql_cat["power_rating"].fillna("") + " | " + df_sql_cat["size_spec"].fillna(""),
            "data_source": df_sql_cat["data_source"].fillna("AgriRent AI Master Catalogue"),
            "source_url": df_sql_cat["source_url"],
            "verification_status": df_sql_cat["verification_status"].fillna("verified_reference"),
            "record_origin": "existing_sql_master_catalogue",
        }
    )

    # 2. Load SQL Rental Listings
    df_sql_rent = pd.read_csv(DATASET_DIR / "rental_listings.csv")
    df_sql_compat = pd.read_csv(DATASET_DIR / "equipment_compatibility.csv")[
        ["equipment_id", "supported_crops", "supported_activities"]
    ].rename(columns={"equipment_id": "listing_id"})
    df_sql_rent = df_sql_rent.merge(df_sql_compat, on="listing_id", how="left")

    df_rent_norm = pd.DataFrame(
        {
            "equipment_id": "RENT-" + df_sql_rent["listing_id"].astype(str),
            "equipment_name": df_sql_rent["equipment_name"].astype(str).str.strip(),
            "equipment_category": df_sql_rent["equipment_category"].fillna("General").astype(str).str.strip(),
            "equipment_subcategory": df_sql_rent["equipment_subcategory"].fillna(df_sql_rent["category_group"]).astype(str).str.strip(),
            "equipment_type": df_sql_rent["equipment_category"].fillna("Rental").astype(str).str.strip(),
            "crop_compatibility": df_sql_rent["supported_crops"].fillna("Not specified"),
            "farming_activity": df_sql_rent["supported_activities"].fillna("Not specified"),
            "min_land_size": pd.to_numeric(df_sql_rent["min_land_size_acres"], errors="coerce"),
            "max_land_size": pd.to_numeric(df_sql_rent["max_land_size_acres"], errors="coerce"),
            "horsepower_hp": pd.to_numeric(df_sql_rent["horsepower_hp"], errors="coerce"),
            "equipment_capacity": df_sql_rent["max_land_size_acres"].astype(str) + " " + df_sql_rent["capacity_unit"].fillna("acres/day"),
            "fuel_or_power_type": "Not specified",
            "operating_requirements": df_sql_rent["condition"].fillna("Good") + " | Operator available: " + df_sql_rent["operator_available"].astype(str),
            "estimated_rental_price_inr": pd.to_numeric(df_sql_rent["rental_price_inr"], errors="coerce"),
            "equipment_specifications": df_sql_rent["brand_model"].fillna(""),
            "data_source": df_sql_rent["is_demo"].apply(lambda x: "AgriRent AI Demo Rental Listing" if bool(x) else "AgriRent AI Owner Rental Listing"),
            "source_url": "local://backend/agrirent_dev.db/equipment",
            "verification_status": df_sql_rent["listing_status"].fillna("unverified_owner"),
            "record_origin": df_sql_rent["is_demo"].apply(lambda x: "generated_demo_listing" if bool(x) else "registered_owner_listing"),
        }
    )

    # 3. Load External FARMECH Official Data
    df_farmech = parse_farmech_excel()

    raw_combined = pd.concat([df_cat_norm, df_rent_norm, df_farmech], ignore_index=True)
    raw_count = len(raw_combined)

    # Clean & deduplicate by (equipment_name lower, equipment_category lower, record_origin)
    raw_combined["_dedup_key"] = (
        raw_combined["equipment_name"].str.lower().str.strip()
        + "||"
        + raw_combined["equipment_category"].str.lower().str.strip()
    )
    cleaned = raw_combined.drop_duplicates(subset=["_dedup_key"], keep="first").drop(columns=["_dedup_key"]).copy()
    duplicates_removed = raw_count - len(cleaned)

    cleaned.to_csv(PROCESSED_DIR / "combined_equipment_dataset.csv", index=False, encoding="utf-8")

    # Build clean supervised classification dataset (top categories with >= 10 verified examples)
    cls_df = cleaned[
        cleaned["equipment_category"].notna()
        & (cleaned["equipment_category"] != "General")
        & (cleaned["equipment_category"] != "Agricultural Implements")
    ][
        [
            "equipment_id",
            "equipment_name",
            "equipment_category",
            "equipment_type",
            "horsepower_hp",
            "fuel_or_power_type",
            "farming_activity",
            "operating_requirements",
            "record_origin",
        ]
    ].copy()
    cat_counts = cls_df["equipment_category"].value_counts()
    valid_cats = cat_counts[cat_counts >= 10].index
    cls_df = cls_df[cls_df["equipment_category"].isin(valid_cats)].reset_index(drop=True)
    cls_df.to_csv(PROCESSED_DIR / "classification_dataset.csv", index=False, encoding="utf-8")

    missing_summary = {col: int(cleaned[col].isna().sum()) for col in cleaned.columns}
    report = {
        "generated_at": now_ts,
        "raw_total_records": raw_count,
        "sql_master_catalog_records": len(df_cat_norm),
        "sql_rental_listing_records": len(df_rent_norm),
        "external_farmech_records": len(df_farmech),
        "duplicates_removed": duplicates_removed,
        "cleaned_combined_records": len(cleaned),
        "classification_dataset_records": len(cls_df),
        "classification_categories_count": int(cls_df["equipment_category"].nunique()),
        "missing_values_per_column": missing_summary,
    }
    (PROCESSED_DIR / "preprocessing_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Update dataset_sources.csv & dataset_summary.csv with external portal provenance
    portal_log = EXTERNAL_DIR / "portal_inspection_log.csv"
    if portal_log.exists():
        df_ext = pd.read_csv(portal_log)
        sql_sources = pd.read_csv(DATASET_DIR / "dataset_sources.csv")
        ext_rows = pd.DataFrame(
            {
                "source_id": df_ext["source_id"],
                "source_name": df_ext["portal_name"],
                "source_type": df_ext["priority"],
                "source_url": df_ext["source_url"],
                "record_count": df_ext["source_id"].apply(lambda sid: len(df_farmech) if sid == "EXT-GOV-02" else 0),
                "download_or_export_date": df_ext["checked_at"],
                "license_or_usage": df_ext["notes"],
            }
        )
        pd.concat([sql_sources, ext_rows], ignore_index=True).to_csv(
            DATASET_DIR / "dataset_sources.csv", index=False, encoding="utf-8"
        )

    summary_df = pd.read_csv(DATASET_DIR / "dataset_summary.csv")
    extra_summary = pd.DataFrame(
        [
            {"dataset_file": "raw/external_farmech_implements_raw.csv", "record_count": len(df_farmech), "export_date": now_ts},
            {"dataset_file": "processed/combined_equipment_dataset.csv", "record_count": len(cleaned), "export_date": now_ts},
            {"dataset_file": "processed/classification_dataset.csv", "record_count": len(cls_df), "export_date": now_ts},
        ]
    )
    summary_df = summary_df[~summary_df["dataset_file"].isin(extra_summary["dataset_file"])]
    pd.concat([summary_df, extra_summary], ignore_index=True).to_csv(
        DATASET_DIR / "dataset_summary.csv", index=False, encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    print(json.dumps(build_combined(), indent=2))
