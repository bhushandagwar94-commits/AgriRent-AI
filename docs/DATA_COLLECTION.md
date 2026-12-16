# Data Collection & Provenance Report – AgriRent AI

## 1. Overview
AgriRent AI combines internal relational SQL records with verified external Government of India agricultural machinery data to support ML training, classification, and farmer equipment discovery.

## 2. Internal SQL Exports (`backend/app/database/export_datasets.py`)
Exported read-only from `backend/agrirent_dev.db` into `dataset/`:
- `equipment_master.csv`: **1,052** records (`equipment_catalog` + categories + image mappings)
- `equipment_specifications.csv`: **1,052** records (HP, power rating, engine type, fuel type, capacity, size)
- `rental_listings.csv`: **124** records (`equipment` owner & demo rental listings)
- `equipment_compatibility.csv`: **124** records (crop & activity compatibility + land size)
- `farmer_requirements.csv`: **2** records (`farmer_profiles` + `recommendation_history`)
- `recommendation_training.csv`: **124** records (compatibility + feedback counts)

## 3. External Portal Inspection (`backend/app/database/collect_external_data.py`)
| Source | URL | Result / Limitation | Records |
| :--- | :--- | :--- | :--- |
| FARMECH (MoA&FW, GoI) | `https://farmech.dac.gov.in/` | Downloaded `Implement_Master.xlsx` (`Implement Master` sheet) | **492** |
| GoI Agrimachinery (SMAM) | `https://agrimachinery.nic.in/` | No bulk CSV/Excel on landing page; public FAQ PDF downloaded | 0 tabular |
| ICAR Official | `https://icar.org.in/` | No bulk CSV/Excel on landing page; public PDF downloaded | 0 tabular |
| ICAR-CIAE Bhopal | `https://ciae.res.in/` | No bulk CSV/Excel; homepage PDF returned HTTP 404 | 0 |
| KVK Knowledge Network | `https://kvk.icar.gov.in/` | Unreachable (`ConnectError`) | 0 |
| TractorGyan | `https://tractorgyan.com/` | No downloadable CSV/Excel or PDF dataset | 0 |

## 4. Cleaning & Preprocessing (`backend/app/database/build_combined_dataset.py`)
- **Raw Combined:** **1,668** records (`1,052` + `124` + `492`)
- **Duplicates Removed:** **133** (by normalized `(equipment_name, equipment_category)`)
- **Cleaned Combined Dataset (`dataset/processed/combined_equipment_dataset.csv`):** **1,535** records
- **Strict Separation:** External/reference records retain `NaN` for `estimated_rental_price_inr` so reference items are never presented as live rental prices.
