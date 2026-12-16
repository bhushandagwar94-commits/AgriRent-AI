"""Model training pipeline for AgriRent AI (Classification + Recommendation).

Trains and compares Decision Tree, Random Forest, and LinearSVC on
`dataset/processed/classification_dataset.csv` using a reproducible 80/20
stratified split, saves the best model to `backend/app/ml/models/`, and writes
a training metadata & evaluation report.

Usage:
    python -m app.ml.train_model
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
from sklearn.pipeline import Pipeline

from app.ml.classification import (
    build_feature_transformer,
    evaluate_classifier,
    get_candidate_classifiers,
)
from app.ml.preprocess import RANDOM_SEED, load_classification_dataset, split_classification_data

ROOT_DIR = Path(__file__).resolve().parents[3]
MODELS_DIR = Path(__file__).resolve().parent / "models"
REPORTS_DIR = ROOT_DIR / "dataset" / "reports"


def train_and_save() -> dict:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    df = load_classification_dataset()
    X_train, X_test, y_train, y_test = split_classification_data(df, test_size=0.2, random_state=RANDOM_SEED)

    candidates = get_candidate_classifiers(random_state=RANDOM_SEED)
    results: dict[str, dict] = {}
    best_name = ""
    best_f1 = -1.0
    best_pipeline: Pipeline | None = None

    for name, clf in candidates.items():
        pipe = Pipeline(
            steps=[
                ("features", build_feature_transformer()),
                ("classifier", clf),
            ]
        )
        pipe.fit(X_train, y_train)
        metrics = evaluate_classifier(pipe, X_test, y_test)
        results[name] = {
            "accuracy": metrics["accuracy"],
            "precision_weighted": metrics["precision_weighted"],
            "recall_weighted": metrics["recall_weighted"],
            "f1_weighted": metrics["f1_weighted"],
        }
        if metrics["f1_weighted"] > best_f1:
            best_f1 = metrics["f1_weighted"]
            best_name = name
            best_pipeline = pipe
            best_full_metrics = metrics

    model_version = "v1.0-csv-classifier"
    trained_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    artifact_path = MODELS_DIR / "equipment_classifier.joblib"
    joblib.dump(best_pipeline, artifact_path)

    summary = {
        "model_version": model_version,
        "trained_at": trained_at,
        "random_seed": RANDOM_SEED,
        "dataset_file": "dataset/processed/classification_dataset.csv",
        "total_records": len(df),
        "train_records": len(X_train),
        "test_records": len(X_test),
        "num_classes": int(y_train.nunique()),
        "best_algorithm": best_name,
        "artifact_path": str(artifact_path.relative_to(ROOT_DIR)),
        "candidate_comparison": results,
        "best_model_metrics": {
            "accuracy": best_full_metrics["accuracy"],
            "precision_weighted": best_full_metrics["precision_weighted"],
            "recall_weighted": best_full_metrics["recall_weighted"],
            "f1_weighted": best_full_metrics["f1_weighted"],
        },
        "labels": best_full_metrics["labels"],
        "confusion_matrix": best_full_metrics["confusion_matrix"],
    }
    (MODELS_DIR / "training_metadata.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (REPORTS_DIR / "classification_evaluation_report.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    out = train_and_save()
    print(json.dumps({k: v for k, v in out.items() if k != "confusion_matrix"}, indent=2))
