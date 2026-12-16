"""Unified ML Evaluation script for Classification & Recommendation models.

Usage:
    python -m app.ml.evaluate_model
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from app.ml.evaluation import SYNTHETIC_QUERIES, SYNTHETIC_TEST_EQUIPMENT, run_evaluation

ROOT_DIR = Path(__file__).resolve().parents[3]
MODELS_DIR = Path(__file__).resolve().parent / "models"
REPORTS_DIR = ROOT_DIR / "dataset" / "reports"


def evaluate_all() -> dict:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    rec_metrics = run_evaluation(k_values=(3, 5))

    cls_meta_path = MODELS_DIR / "training_metadata.json"
    cls_summary = {}
    if cls_meta_path.exists():
        cls_summary = json.loads(cls_meta_path.read_text(encoding="utf-8"))

    report = {
        "evaluated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "classification_evaluation": {
            "status": "trained_and_evaluated" if cls_summary else "not_trained",
            "best_algorithm": cls_summary.get("best_algorithm"),
            "train_records": cls_summary.get("train_records"),
            "test_records": cls_summary.get("test_records"),
            "metrics": cls_summary.get("best_model_metrics"),
            "candidate_comparison": cls_summary.get("candidate_comparison"),
        },
        "recommendation_evaluation": {
            "algorithm": "Eligibility Filtering + OneHotEncoder + MinMaxScaler + Cosine Similarity",
            "dataset_type": "synthetic_demo",
            "equipment_count": len(SYNTHETIC_TEST_EQUIPMENT),
            "query_count": len(SYNTHETIC_QUERIES),
            "metrics": rec_metrics,
            "limitation": "Synthetic demonstration metrics only; does not represent real-world production accuracy.",
        },
    }
    (REPORTS_DIR / "ml_evaluation_summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(evaluate_all(), indent=2))
