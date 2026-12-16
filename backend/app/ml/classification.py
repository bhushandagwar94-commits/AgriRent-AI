"""Supervised Equipment Category Classification using Scikit-learn."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

from app.ml.preprocess import RANDOM_SEED


def build_feature_transformer() -> ColumnTransformer:
    """Build leak-free ColumnTransformer for text, categorical, and numeric features."""
    numeric_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", MinMaxScaler()),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("text", TfidfVectorizer(ngram_range=(1, 2), max_features=1500), "text_features"),
            ("fuel", OneHotEncoder(handle_unknown="ignore"), ["fuel_or_power_type"]),
            ("hp", numeric_pipe, ["horsepower_hp"]),
        ]
    )


def get_candidate_classifiers(random_state: int = RANDOM_SEED) -> dict[str, Any]:
    """Return candidate supervised classifiers for comparison."""
    return {
        "decision_tree": DecisionTreeClassifier(max_depth=25, random_state=random_state),
        "random_forest": RandomForestClassifier(
            n_estimators=150, max_depth=30, random_state=random_state, n_jobs=-1
        ),
        "linear_svc": LinearSVC(random_state=random_state, max_iter=3000),
    }


def evaluate_classifier(model: Pipeline, X_test, y_test) -> dict[str, Any]:
    """Compute Accuracy, weighted Precision/Recall/F1, and Confusion Matrix."""
    y_pred = model.predict(X_test)
    acc = float(accuracy_score(y_test, y_pred))
    prec, rec, f1, _ = precision_recall_fscore_support(
        y_test, y_pred, average="weighted", zero_division=0
    )
    labels = sorted(list(set(y_test) | set(y_pred)))
    cm = confusion_matrix(y_test, y_pred, labels=labels)
    return {
        "accuracy": round(acc, 4),
        "precision_weighted": round(float(prec), 4),
        "recall_weighted": round(float(rec), 4),
        "f1_weighted": round(float(f1), 4),
        "labels": labels,
        "confusion_matrix": cm.tolist(),
    }
