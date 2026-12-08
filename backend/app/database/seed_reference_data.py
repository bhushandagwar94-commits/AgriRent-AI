"""Seed Indian states/UTs/districts, admin profiles, and ML model metadata."""

from __future__ import annotations

import json
from sqlalchemy.orm import Session

from app.core.india_regions import INDIA_STATES_AND_DISTRICTS
from app.models.models import (
    AdminProfile,
    District,
    ModelEvaluationResult,
    ModelVersion,
    State,
    User,
)

UNION_TERRITORIES = {
    "Andaman and Nicobar Islands",
    "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi",
    "Jammu and Kashmir",
    "Ladakh",
    "Lakshadweep",
    "Puducherry",
}


def seed_reference_tables(db: Session) -> None:
    """Idempotently populate states, districts, admin_profiles, and ML model metadata."""
    # 1. States & Districts (28 States + 8 UTs)
    if db.query(State).count() == 0:
        for state_name, district_list in INDIA_STATES_AND_DISTRICTS.items():
            state = State(
                name=state_name,
                is_union_territory=(state_name in UNION_TERRITORIES),
            )
            db.add(state)
            db.flush()
            for dist_name in district_list:
                db.add(District(state_id=state.id, name=dist_name))

    # 2. Ensure AdminProfile exists for all admin users
    admin_users = db.query(User).filter(User.role == "admin").all()
    for admin in admin_users:
        exists = db.query(AdminProfile).filter(AdminProfile.user_id == admin.id).first()
        if not exists:
            db.add(AdminProfile(user_id=admin.id))

    # 3. Seed active ML model version metadata (honest baseline record)
    model = db.query(ModelVersion).filter(ModelVersion.version_tag == "v2.0-hybrid-cosine").first()
    if not model:
        model = ModelVersion(
            version_tag="v2.0-hybrid-cosine",
            algorithm_name="Hybrid Eligibility Filtering + Scikit-learn OneHotEncoder + MinMaxScaler + Cosine Similarity",
            features_json=json.dumps([
                "category",
                "max_land_capacity",
                "rental_price_per_day",
                "horsepower",
                "crop_match",
                "activity_match",
                "soil_match",
                "district_match",
                "state_match",
            ]),
            hyperparameters_json=json.dumps({"similarity_metric": "cosine", "top_k": 5}),
            notes="Content-based hybrid recommender. No synthetic training claims.",
            is_active=True,
        )
        db.add(model)
        db.flush()

        db.add(
            ModelEvaluationResult(
                model_version_id=model.id,
                dataset_name="SYNTHETIC_TEST_EQUIPMENT (10 demo items, 5 queries)",
                dataset_type="synthetic_demo",
                sample_size=5,
                k_value=3,
                precision_at_k=None,
                recall_at_k=None,
                notes="Run `python -m app.ml.evaluation` or GET /api/recommendations/evaluation for live synthetic demo metrics. Production accuracy requires real farmer feedback labels.",
            )
        )

    db.commit()
