"""CSV dataset loading, cleaning, and Scikit-learn feature preprocessing."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import pandas as pd
from sklearn.model_selection import train_test_split

ROOT_DIR = Path(__file__).resolve().parents[3]
PROCESSED_DIR = ROOT_DIR / "dataset" / "processed"
RANDOM_SEED = 42


def load_classification_dataset(csv_path: Path | None = None) -> pd.DataFrame:
    """Load and clean the labelled equipment classification CSV dataset."""
    path = csv_path or (PROCESSED_DIR / "classification_dataset.csv")
    df = pd.read_csv(path)
    df = df.dropna(subset=["equipment_name", "equipment_category"]).copy()
    df["equipment_name"] = df["equipment_name"].astype(str).str.strip()
    df["equipment_category"] = df["equipment_category"].astype(str).str.strip()
    df["fuel_or_power_type"] = df["fuel_or_power_type"].fillna("Not specified").astype(str).str.strip()
    df["operating_requirements"] = df["operating_requirements"].fillna("").astype(str).str.strip()
    df["horsepower_hp"] = pd.to_numeric(df["horsepower_hp"], errors="coerce")

    # Combine text fields without leaking target label (`equipment_category` or `farming_activity` if identical)
    df["text_features"] = (
        df["equipment_name"] + " " + df["operating_requirements"]
    ).str.strip()
    return df.reset_index(drop=True)


def split_classification_data(
    df: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = RANDOM_SEED,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Perform stratified train/test split to prevent data leakage."""
    X = df[["text_features", "fuel_or_power_type", "horsepower_hp"]]
    y = df["equipment_category"]
    return train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=random_state,
        stratify=y,
    )
