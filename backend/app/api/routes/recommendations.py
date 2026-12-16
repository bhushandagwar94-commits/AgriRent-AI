"""AI Equipment Recommendation, History, Feedback & Evaluation API routes."""

import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, get_optional_current_user
from app.database.session import get_db
from app.ml.evaluation import SYNTHETIC_QUERIES, SYNTHETIC_TEST_EQUIPMENT, run_evaluation
from app.ml.recommendation import recommend_equipment
from app.models.models import (
    Booking,
    Equipment,
    EquipmentInteraction,
    ListingAvailability,
    ModelVersion,
    RecommendationFeedback,
    RecommendationHistory,
    User,
)
from app.schemas.schemas import (
    EquipmentInteractionCreate,
    RecommendationFeedbackCreate,
    RecommendationRequest,
    RecommendationResponse,
    RecommendedEquipmentOut,
)
from app.services.serializers import serialize_equipment

router = APIRouter(prefix="/api/recommendations", tags=["Recommendations"])


@router.post("", response_model=RecommendationResponse)
def get_equipment_recommendations(
    payload: RecommendationRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
):
    """Recommend top 5 eligible agricultural equipment items using Hybrid Filtering + Cosine Similarity."""
    equipment_rows = (
        db.query(Equipment)
        .options(
            joinedload(Equipment.owner).joinedload(User.owner_profile),
            joinedload(Equipment.crop_compatibilities),
            joinedload(Equipment.activity_compatibilities),
            joinedload(Equipment.reviews),
        )
        .all()
    )

    if not equipment_rows:
        return RecommendationResponse(
            total_evaluated=0,
            total_eligible=0,
            recommendations=[],
            message="No equipment listings are currently available in the database.",
        )

    # Identify equipment with overlapping approved bookings or blocked availability windows
    unavailable_ids: set[int] = set()
    if payload.start_date and payload.end_date:
        conflicting = (
            db.query(Booking.equipment_id)
            .filter(
                Booking.status == "approved",
                Booking.start_date <= payload.end_date,
                Booking.end_date >= payload.start_date,
            )
            .all()
        )
        unavailable_ids = {row[0] for row in conflicting}

        blocked = (
            db.query(ListingAvailability.listing_id)
            .filter(
                ListingAvailability.is_blocked.is_(True),
                ListingAvailability.available_from <= payload.end_date,
                ListingAvailability.available_to >= payload.start_date,
            )
            .all()
        )
        unavailable_ids.update(row[0] for row in blocked)

    equipment_by_id = {eq.id: eq for eq in equipment_rows}
    records = [
        {
            "id": eq.id,
            "name": eq.name,
            "category": eq.category,
            "category_group": eq.category_group,
            "rental_price_per_day": eq.rental_price_per_day,
            "min_land_size": eq.min_land_size,
            "max_land_capacity": eq.max_land_capacity,
            "horsepower": eq.horsepower,
            "district": eq.district,
            "state": eq.state,
            "is_active": eq.is_active,
            "is_available": eq.is_available,
            "supported_crops": [c.crop_name for c in eq.crop_compatibilities],
            "supported_activities": [a.activity_name for a in eq.activity_compatibilities],
        }
        for eq in equipment_rows
    ]

    effective_acres = (
        round(payload.land_size_acres * 2.47105, 2)
        if payload.land_unit == "hectares"
        else payload.land_size_acres
    )

    ml_output = recommend_equipment(
        equipment_records=records,
        crop_type=payload.crop_type,
        land_size_acres=effective_acres,
        farming_activity=payload.farming_activity,
        max_daily_budget=payload.max_daily_budget,
        district=payload.district,
        state=payload.state,
        start_date=payload.start_date,
        end_date=payload.end_date,
        unavailable_equipment_ids=unavailable_ids,
        top_k=5,
        lang=payload.lang,
        equipment_category=payload.equipment_category,
        soil_type=payload.soil_type,
        rental_days=payload.rental_days,
        min_hp=payload.min_hp,
        strict_location=payload.strict_location,
    )

    recommendations = [
        RecommendedEquipmentOut(
            equipment=serialize_equipment(equipment_by_id[item["equipment_id"]], db),
            match_score=item["match_score"],
            reasons=item["reasons"],
            estimated_days_needed=item["estimated_days_needed"],
        )
        for item in ml_output["results"]
    ]

    # Persist recommendation history for auditability & future evaluation
    active_model = (
        db.query(ModelVersion)
        .filter(ModelVersion.is_active.is_(True))
        .order_by(ModelVersion.id.desc())
        .first()
    )
    rec_history = RecommendationHistory(
        farmer_id=current_user.id if current_user else None,
        model_version_id=active_model.id if active_model else None,
        crop_type=payload.crop_type,
        farming_activity=payload.farming_activity,
        soil_type=payload.soil_type,
        land_size_acres=effective_acres,
        max_daily_budget=payload.max_daily_budget,
        rental_days=payload.rental_days,
        district=payload.district,
        state=payload.state,
        total_evaluated=ml_output["total_evaluated"],
        total_eligible=ml_output["total_eligible"],
        recommended_ids_json=json.dumps([item["equipment_id"] for item in ml_output["results"]]),
        request_payload_json=payload.model_dump_json(),
    )
    db.add(rec_history)
    db.commit()
    db.refresh(rec_history)

    if not recommendations:
        if payload.lang == "hi":
            message = "आपकी सभी शर्तों (फसल, काम, खेत का आकार, बजट और तारीख) से मेल खाने वाला कोई उपकरण नहीं मिला। कृपया बजट बढ़ाएं या तारीख बदलें।"
        elif payload.lang == "mr":
            message = "तुमच्या सर्व अटींशी (पीक, काम, शेताचे क्षेत्रफळ, बजेट आणि तारीख) जुळणारे कोणतेही अवजार सापडले नाही. कृपया बजेट वाढवा किंवा तारीख बदला."
        else:
            message = (
                "No equipment matched all of your requirements (crop, activity, land size, "
                "budget, and date availability). Try increasing your daily budget or adjusting dates."
            )
    else:
        if payload.lang == "hi":
            message = f"मैच स्कोर के आधार पर आपके लिए {len(recommendations)} उपयुक्त कृषि उपकरण मिले हैं।"
        elif payload.lang == "mr":
            message = f"मॅच स्कोअरनुसार तुमच्यासाठी {len(recommendations)} योग्य कृषी अवजारे सापडली आहेत."
        else:
            message = f"Found {len(recommendations)} suitable equipment recommendation(s) ranked by match score."

    return RecommendationResponse(
        recommendation_id=rec_history.id,
        model_version=active_model.version_tag if active_model else "v2.0-hybrid-cosine",
        total_evaluated=ml_output["total_evaluated"],
        total_eligible=ml_output["total_eligible"],
        recommendations=recommendations,
        message=message,
    )


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def submit_recommendation_feedback(
    payload: RecommendationFeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
):
    """Store genuine farmer feedback on a recommended equipment item."""
    eq = db.query(Equipment).filter(Equipment.id == payload.equipment_id).first()
    if not eq:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found.")

    fb = RecommendationFeedback(
        recommendation_id=payload.recommendation_id,
        farmer_id=current_user.id if current_user else None,
        equipment_id=payload.equipment_id,
        feedback_type=payload.feedback_type,
        rating=payload.rating,
        comment=payload.comment,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {"id": fb.id, "status": "recorded", "feedback_type": fb.feedback_type}


@router.get("/history")
def get_recommendation_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the authenticated user's past recommendation queries."""
    rows = (
        db.query(RecommendationHistory)
        .filter(RecommendationHistory.farmer_id == current_user.id)
        .order_by(RecommendationHistory.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": r.id,
            "crop_type": r.crop_type,
            "farming_activity": r.farming_activity,
            "soil_type": r.soil_type,
            "land_size_acres": r.land_size_acres,
            "max_daily_budget": r.max_daily_budget,
            "rental_days": r.rental_days,
            "district": r.district,
            "state": r.state,
            "total_evaluated": r.total_evaluated,
            "total_eligible": r.total_eligible,
            "recommended_ids": json.loads(r.recommended_ids_json or "[]"),
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/interactions", status_code=status.HTTP_201_CREATED)
def record_equipment_interaction(
    payload: EquipmentInteractionCreate,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
):
    """Record genuine user interaction events (view, click, save, booking_request)."""
    eq = db.query(Equipment).filter(Equipment.id == payload.equipment_id).first()
    if not eq:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found.")
    inter = EquipmentInteraction(
        user_id=current_user.id if current_user else None,
        equipment_id=payload.equipment_id,
        interaction_type=payload.interaction_type,
        metadata_json=payload.metadata_json,
    )
    db.add(inter)
    db.commit()
    return {"id": inter.id, "status": "recorded"}


@router.get("/evaluation")
def get_model_evaluation_report(db: Session = Depends(get_db)):
    """Return honest synthetic evaluation metrics, trained classifier summary, and real feedback counts."""
    from pathlib import Path
    import joblib

    synthetic_metrics = run_evaluation(k_values=(3, 5))
    total_history = db.query(func.count(RecommendationHistory.id)).scalar() or 0
    total_feedback = db.query(func.count(RecommendationFeedback.id)).scalar() or 0
    helpful_count = (
        db.query(func.count(RecommendationFeedback.id))
        .filter(RecommendationFeedback.feedback_type == "helpful")
        .scalar()
        or 0
    )
    not_helpful_count = (
        db.query(func.count(RecommendationFeedback.id))
        .filter(RecommendationFeedback.feedback_type == "not_helpful")
        .scalar()
        or 0
    )
    cls_meta_path = Path(__file__).resolve().parents[2] / "ml" / "models" / "training_metadata.json"
    cls_summary = json.loads(cls_meta_path.read_text(encoding="utf-8")) if cls_meta_path.exists() else None

    return {
        "model_version": "v2.0-hybrid-cosine",
        "algorithm": "Stage 1 Eligibility Filtering + Scikit-learn OneHotEncoder + MinMaxScaler + Cosine Similarity",
        "classification_model": {
            "status": "trained" if cls_summary else "not_trained",
            "best_algorithm": cls_summary.get("best_algorithm") if cls_summary else None,
            "train_records": cls_summary.get("train_records") if cls_summary else None,
            "test_records": cls_summary.get("test_records") if cls_summary else None,
            "metrics": cls_summary.get("best_model_metrics") if cls_summary else None,
        },
        "synthetic_benchmark": {
            "dataset_type": "synthetic_demo",
            "equipment_count": len(SYNTHETIC_TEST_EQUIPMENT),
            "query_count": len(SYNTHETIC_QUERIES),
            "metrics": synthetic_metrics,
            "disclaimer": "Synthetic demonstration metrics only; does not represent production accuracy on real farm bookings.",
        },
        "real_usage_telemetry": {
            "total_recommendation_queries": total_history,
            "total_feedback_records": total_feedback,
            "helpful_feedback_count": helpful_count,
            "not_helpful_feedback_count": not_helpful_count,
            "production_accuracy_status": (
                "insufficient_real_labels"
                if total_feedback < 30
                else "preliminary_feedback_available"
            ),
        },
    }


@router.post("/classify")
def classify_equipment_category(
    equipment_name: str,
    operating_requirements: str = "",
    fuel_or_power_type: str = "Not specified",
    horsepower_hp: float | None = None,
):
    """Predict equipment category using the trained Scikit-learn RandomForest classifier."""
    from pathlib import Path
    import joblib
    import pandas as pd

    model_path = Path(__file__).resolve().parents[2] / "ml" / "models" / "equipment_classifier.joblib"
    if not model_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trained classifier artifact not found.")

    pipe = joblib.load(model_path)
    df_in = pd.DataFrame(
        [
            {
                "text_features": f"{equipment_name} {operating_requirements}".strip(),
                "fuel_or_power_type": fuel_or_power_type,
                "horsepower_hp": horsepower_hp,
            }
        ]
    )
    pred = str(pipe.predict(df_in)[0])
    return {"equipment_name": equipment_name, "predicted_category": pred, "model": "equipment_classifier.joblib"}

