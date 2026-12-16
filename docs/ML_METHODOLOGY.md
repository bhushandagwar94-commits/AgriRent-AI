# Machine Learning Methodology – AgriRent AI

## 1. Hybrid Equipment Recommendation (`backend/app/ml/recommendation.py`)
Workflow:
`Farmer Input -> Requirement Processing -> Stage 1 Eligibility Filtering -> Stage 2 Feature Encoding & Scaling -> Cosine Similarity Ranking -> Stage 3 Multilingual Explanation -> Stage 4 Feedback Logging`

- **Stage 1 (Eligibility Filtering):** Filters by `is_active`, `is_available`, date-conflict exclusions (`Booking` + `ListingAvailability`), `rental_price_per_day <= max_daily_budget`, `min_land_size <= acres <= max_land_capacity`, optional `equipment_category`, optional `min_hp`, crop compatibility, and activity compatibility.
- **Stage 2 (Vectorization & Ranking):**
  - `OneHotEncoder(handle_unknown="ignore")` on `category`
  - `MinMaxScaler()` on `max_land_capacity`, `rental_price_per_day`, and `horsepower`
  - Weighted domain indicators (`crop_match * 1.5`, `activity_match * 1.5`, `soil_match * 0.5`, `district_match * 0.95`, `state_match * 0.65`)
  - Ranked via `sklearn.metrics.pairwise.cosine_similarity`
- **Stage 3 (Explainability):** Generates simple-language reasons in English, Hindi, and Marathi.

## 2. Supervised Equipment Classification (`backend/app/ml/classification.py`, `train_model.py`)
- **Dataset:** `dataset/processed/classification_dataset.csv` (**1,295** records across **21** classes with ≥ 10 examples per class).
- **Leak-Free Split:** Stratified 80/20 split (`random_state=42`): **1,036** training / **259** test records.
- **Pipeline:** `TfidfVectorizer(ngram_range=(1,2), max_features=1500)` on `equipment_name + operating_requirements`, `OneHotEncoder` on `fuel_or_power_type`, and `SimpleImputer(median) + MinMaxScaler` on `horsepower_hp`.
- **Algorithms Compared:** `DecisionTreeClassifier`, `RandomForestClassifier`, `LinearSVC`. Best model (`RandomForestClassifier`) saved to `backend/app/ml/models/equipment_classifier.joblib`.
