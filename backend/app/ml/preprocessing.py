"""Data cleaning and Scikit-learn feature preprocessing for AgriRent AI."""

from typing import Any

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder


def clean_equipment_dataframe(records: list[dict[str, Any]]) -> pd.DataFrame:
    """Load equipment records into a Pandas DataFrame and clean invalid/missing data.

    Handles:
    - Missing values in text/numeric fields
    - Duplicate equipment IDs
    - Invalid rental prices (<= 0)
    - Invalid land capacity values (<= 0)
    """
    if not records:
        return pd.DataFrame()

    df = pd.DataFrame(records)

    # Drop duplicate equipment records by ID
    if "id" in df.columns:
        df = df.drop_duplicates(subset=["id"]).copy()

    # Coerce numeric columns and drop invalid prices or capacities
    df["rental_price_per_day"] = pd.to_numeric(df["rental_price_per_day"], errors="coerce")
    df["min_land_size"] = pd.to_numeric(df.get("min_land_size", 0.5), errors="coerce").fillna(0.5)
    df["max_land_capacity"] = pd.to_numeric(df["max_land_capacity"], errors="coerce")

    df = df.dropna(subset=["rental_price_per_day", "max_land_capacity"])
    df = df[(df["rental_price_per_day"] > 0) & (df["max_land_capacity"] > 0)].copy()

    # Fill missing categorical/text fields safely
    df["category"] = df["category"].fillna("General").astype(str).str.strip()
    df["district"] = df["district"].fillna("").astype(str).str.strip()
    df["state"] = df["state"].fillna("").astype(str).str.strip()
    df["supported_crops"] = df["supported_crops"].apply(
        lambda x: [str(c).strip() for c in x] if isinstance(x, list) else []
    )
    df["supported_activities"] = df["supported_activities"].apply(
        lambda x: [str(a).strip() for a in x] if isinstance(x, list) else []
    )

    return df.reset_index(drop=True)


class EquipmentFeaturePreprocessor:
    """Builds consistent numerical + categorical feature vectors using Scikit-learn."""

    def __init__(self) -> None:
        self.category_encoder = OneHotEncoder(
            sparse_output=False, handle_unknown="ignore"
        )
        self.numeric_scaler = MinMaxScaler()
        self._is_fitted = False

    def fit_transform_equipment(
        self,
        df: pd.DataFrame,
        target_crop: str,
        target_activity: str,
        target_district: str | None = None,
        target_state: str | None = None,
    ) -> np.ndarray:
        """Fit encoders/scalers on eligible equipment and return feature matrix."""
        if df.empty:
            return np.empty((0, 0))

        # Categorical: equipment category via OneHotEncoder
        cat_encoded = self.category_encoder.fit_transform(df[["category"]])

        # Numerical: land capacity and rental price via MinMaxScaler
        num_scaled = self.numeric_scaler.fit_transform(
            df[["max_land_capacity", "rental_price_per_day"]]
        )

        # Compatibility & location indicator features
        crop_lower = target_crop.strip().lower()
        act_lower = target_activity.strip().lower()
        dist_lower = (target_district or "").strip().lower()
        state_lower = (target_state or "").strip().lower()

        crop_match = np.array(
            [
                1.0
                if (crop_lower == "other" or any(c.lower() == crop_lower for c in crops))
                else 0.0
                for crops in df["supported_crops"]
            ],
            dtype=float,
        ).reshape(-1, 1)

        activity_match = np.array(
            [
                1.0
                if (act_lower == "other" or any(a.lower() == act_lower for a in acts))
                else 0.0
                for acts in df["supported_activities"]
            ],
            dtype=float,
        ).reshape(-1, 1)

        district_match = np.array(
            [
                1.0 if (dist_lower and dist_lower in d.lower()) else 0.0
                for d in df["district"]
            ],
            dtype=float,
        ).reshape(-1, 1)

        state_match = np.array(
            [
                1.0 if (state_lower and state_lower in s.lower()) else 0.0
                for s in df["state"]
            ],
            dtype=float,
        ).reshape(-1, 1)

        # Weight compatibility and regional features so domain + geography fit
        # contribute meaningfully alongside category, capacity, and price
        self._is_fitted = True
        return np.hstack(
            [
                crop_match * 1.5,
                activity_match * 1.5,
                state_match * 0.65,
                district_match * 0.95,
                cat_encoded,
                num_scaled,
            ]
        )

    def transform_farmer_query(
        self,
        df_eligible: pd.DataFrame,
        land_size_acres: float,
        max_daily_budget: float,
        target_district: str | None = None,
        target_state: str | None = None,
    ) -> np.ndarray:
        """Transform farmer requirements into the same feature space as equipment."""
        if not self._is_fitted:
            raise RuntimeError("Preprocessor must be fitted before transforming farmer query.")

        # Ideal category representation: average of eligible categories so category
        # encoding remains neutral while preserving vector dimensionality
        cat_cols = self.category_encoder.transform(df_eligible[["category"]])
        ideal_cat = np.mean(cat_cols, axis=0, keepdims=True)

        # Ideal numerical target: requested land size & budget-friendly price
        query_num = pd.DataFrame(
            [
                {
                    "max_land_capacity": float(land_size_acres),
                    "rental_price_per_day": float(max_daily_budget) * 0.75,
                }
            ]
        )
        ideal_num = self.numeric_scaler.transform(query_num)
        ideal_num = np.clip(ideal_num, 0.0, 1.0)

        ideal_crop = np.array([[1.5]])
        ideal_activity = np.array([[1.5]])
        ideal_state = np.array([[0.65 if (target_state or "").strip() else 0.0]])
        ideal_district = np.array([[0.95 if (target_district or "").strip() else 0.0]])

        return np.hstack(
            [
                ideal_crop,
                ideal_activity,
                ideal_state,
                ideal_district,
                ideal_cat,
                ideal_num,
            ]
        )

