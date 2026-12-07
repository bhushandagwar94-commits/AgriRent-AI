# AgriRent AI – Project Documentation

## 1. Problem Statement & Aim
Small and marginal farmers often cannot afford to purchase heavy agricultural machinery such as tractors, rotavators, seed drills, sprayers, and harvesters. **AgriRent AI** connects farmers with local equipment owners and uses a local Python Machine Learning recommendation engine to suggest suitable machinery based on farm requirements.

**Aim:** *"To help farmers find and rent the right agricultural equipment for their farming needs."*

---

## 2. How the Recommendation Algorithm Works

The recommendation module is implemented in `backend/app/ml/recommendation.py` and `backend/app/ml/preprocessing.py` using **Content-Based Filtering with Cosine Similarity**.

### Step 1: Data Loading & Preprocessing
- Equipment records are loaded from the MySQL/SQLAlchemy database into a **Pandas DataFrame**.
- `clean_equipment_dataframe()` removes duplicate IDs, coerces numeric columns, drops invalid prices or capacities (`<= 0`), and fills missing categorical strings.
- **Categorical features** (`category`) are encoded using Scikit-learn's `OneHotEncoder(sparse_output=False, handle_unknown="ignore")`.
- **Numerical features** (`max_land_capacity`, `rental_price_per_day`) are normalized to `[0, 1]` using `MinMaxScaler`.

### Step 2: Eligibility Filtering (Hard Constraints)
Before computing similarity, `filter_eligible_equipment()` removes any equipment that:
1. Is inactive (`is_active == False`) or marked unavailable (`is_available == False`).
2. Has an overlapping `approved` booking for the requested `start_date` and `end_date`.
3. Exceeds the farmer's `max_daily_budget`.
4. Cannot cover `land_size_acres` (`min_land_size > land_size_acres` or `max_land_capacity < land_size_acres`).
5. Does not support the selected `farming_activity` (unless `"Other"`).
6. Does not support the selected `crop_type` (unless `"Other"`).

### Step 3: Feature Vector & Cosine Similarity
- Each eligible machine and the farmer's requirement query are represented in the same numerical vector space combining crop match, activity match, district match, one-hot encoded category, and min-max scaled capacity & price.
- Scikit-learn's `cosine_similarity(farmer_vector, equipment_matrix)` computes a similarity score between `0` and `1`, displayed to the user as a **Match Score** (`0%–100%`).
- **Note:** The match score measures feature similarity between farmer requirements and equipment attributes—it is **not** a classification accuracy percentage.

### Step 4: Ranking & Explanation
- Eligible machines are sorted in descending order of `match_score` (with lower daily rental price as a tie-breaker), returning the **top 5** results.
- Each recommendation includes human-readable reasons (matching activity, supported crop, land capacity, budget fit, location, and availability).

---

## 3. Model Evaluation (`backend/app/ml/evaluation.py`)
Because no real labelled user-interaction dataset exists for this academic project, `evaluation.py` evaluates the recommendation engine on a small, clearly labelled **synthetic test dataset** with predefined relevant equipment IDs per query using:
- **Precision@K**: Fraction of top-K recommended items that are relevant.
- **Recall@K**: Fraction of all relevant items that appear in the top-K recommendations.

These results are reported strictly as **demonstration results on synthetic data**.

---

## 4. Database Schema
The MySQL schema (`backend/database/schema.sql`) defines 8 normalized tables with primary keys, foreign keys (`ON DELETE CASCADE`), check constraints, and indexes:
1. `users`
2. `farmer_profiles`
3. `owner_profiles`
4. `equipment`
5. `equipment_crop_compatibility`
6. `equipment_activity_compatibility`
7. `bookings`
8. `reviews`

