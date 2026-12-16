# AgriRent AI – Agricultural Equipment Datasets & ML Pipeline Documentation

This directory contains the structured CSV datasets exported from the AgriRent AI SQLite database, genuine external public data collected from Government of India portals, cleaned combined datasets, and ML evaluation reports.

---

## 1. Directory Structure

- `dataset/equipment_master.csv` — Master equipment catalogue exported from SQL `equipment_catalog` (**1,052** records, UTF-8).
- `dataset/equipment_specifications.csv` — Technical specifications subset (HP, power rating, engine type, fuel type, capacity, size, purpose) (**1,052** records).
- `dataset/rental_listings.csv` — Owner and demo rental listings exported from SQL `equipment` (**124** records).
- `dataset/equipment_compatibility.csv` — Crop, farming activity, and land-size compatibility exported from SQL `equipment` + compatibility tables (**124** records).
- `dataset/farmer_requirements.csv` — Farmer profile & query requirements exported from `farmer_profiles` + `recommendation_history` (**2** records).
- `dataset/recommendation_training.csv` — Prepared recommendation training reference combining compatibility & feedback counts (**124** records).
- `dataset/dataset_sources.csv` — Complete provenance log of internal SQL exports and external agricultural portals.
- `dataset/dataset_summary.csv` — Record counts and export timestamps for all CSV datasets.
- `dataset/sample_equipment.csv` — Original synthetic demonstration seed file (**32** listings across 6 Maharashtra districts).
- `dataset/raw/` — Unmodified raw exports (`sql_equipment_catalog_raw.csv`, `sql_rental_listings_raw.csv`, `external_farmech_implements_raw.csv`).
- `dataset/external_sources/` — Genuine public files downloaded from official portals + `portal_inspection_log.csv`.
- `dataset/processed/` — Cleaned combined dataset (`combined_equipment_dataset.csv`, **1,535** records), supervised classification dataset (`classification_dataset.csv`, **1,295** records), and `preprocessing_report.json`.
- `dataset/reports/` — ML evaluation reports (`classification_evaluation_report.json`, `ml_evaluation_summary.json`).

---

## 2. External Portal Collection & Provenance

Checked on **2026-12-15** via `backend/app/database/collect_external_data.py` (respecting `robots.txt` and public access only):

| Source ID | Portal / Organization | URL | Result / Limitation | Local Artifact |
| :--- | :--- | :--- | :--- | :--- |
| `EXT-GOV-02` | FARMECH (Ministry of Agriculture & Farmers Welfare, GoI) | `https://farmech.dac.gov.in/` | **Bulk Excel available:** Downloaded `Implement_Master.xlsx` (**492** official implements in `Implement Master` sheet) | `external_sources/ext-gov-02_data.xlsx` |
| `EXT-GOV-01` | GoI Agrimachinery Portal (SMAM) | `https://agrimachinery.nic.in/` | No bulk CSV/Excel on landing page; downloaded public FAQ PDF | `external_sources/ext-gov-01_reference.pdf` |
| `EXT-ICAR-02` | ICAR Official Portal | `https://icar.org.in/` | No bulk CSV/Excel on landing page; downloaded public PDF | `external_sources/ext-icar-02_reference.pdf` |
| `EXT-ICAR-01` | ICAR-CIAE Bhopal | `https://ciae.res.in/` | No bulk CSV/Excel on landing page; homepage PDF returned HTTP 404 | — |
| `EXT-KVK-01` | KVK Knowledge Network | `https://kvk.icar.gov.in/` | Unreachable from current environment (`ConnectError`) | — |
| `EXT-SUP-01` | TractorGyan | `https://tractorgyan.com/` | No bulk downloadable CSV/Excel or PDF dataset on landing page | — |

---

## 3. Data Cleaning, Missing Values & Deduplication

Performed by `backend/app/database/build_combined_dataset.py`:
1. **Source Separation:** Reference catalogue items (`existing_sql_master_catalogue`, `external_government_portal`) never have invented rental prices (`estimated_rental_price_inr` stays `NaN`/missing). Only actual `rental_listings` carry rental prices.
2. **Deduplication:** Combined **1,668** raw records (`1,052` SQL catalogue + `124` SQL rental listings + `492` FARMECH official implements), removed **133** exact `(equipment_name, equipment_category)` duplicates → **1,535** cleaned combined records.
3. **Missing Values:** Handled explicitly via `SimpleImputer(strategy="median")` for `horsepower_hp` and `"Not specified"` for `fuel_or_power_type` inside Scikit-learn `Pipeline` (fit on training split only to prevent data leakage).

---

## 4. Machine Learning Training & Evaluation Workflow

```mermaid
flowchart LR
    SQL["SQLite / Supabase DB"] -->|"export_datasets.py"| RAW["dataset/raw/*.csv"]
    EXT["Official GoI FARMECH Excel (492 rows)"] -->|"collect_external_data.py"| RAW
    RAW -->|"build_combined_dataset.py"| PROC["dataset/processed/combined_equipment_dataset.csv (1,535)"]
    PROC -->|"Filter >=10 samples/class"| CLS["classification_dataset.csv (1,295 rows, 21 classes)"]
    CLS -->|"train_model.py (80/20 Stratified Split, seed=42)"| MODEL["RandomForest / DecisionTree / LinearSVC"]
    MODEL -->|"Save Best Artifact"| JOBLIB["backend/app/ml/models/equipment_classifier.joblib"]
    JOBLIB -->|"evaluate_model.py"| REPORT["dataset/reports/ml_evaluation_summary.json"]
    SQL -->|"recommendation.py (OneHotEncoder + MinMaxScaler + Cosine)"| API["FastAPI /api/recommendations"]
```

### Datasets Used for Training & Evaluation
- **Supervised Classification (`train_model.py`):** `dataset/processed/classification_dataset.csv` (**1,295** records across **21** categories; **1,036** train / **259** test, `random_state=42`).
  - Best model: `RandomForestClassifier` (`accuracy=0.9961`, `precision_weighted=0.9966`, `recall_weighted=0.9961`, `f1_weighted=0.9960`).
- **Content-Based Recommendation (`recommendation.py` + `evaluate_model.py`):** Evaluates live SQL `equipment` listings using Eligibility Filtering + `OneHotEncoder` + `MinMaxScaler` + `cosine_similarity`. Synthetic benchmark (`SYNTHETIC_TEST_EQUIPMENT`, 4 queries) is clearly labelled as demonstration metrics only.

---

## 5. Refreshing Datasets Safely

To export future SQL changes into updated CSVs without losing or overwriting SQL data:
```bash
cd backend
python -m app.database.export_datasets
python -m app.database.build_combined_dataset
python -m app.ml.train_model
```
