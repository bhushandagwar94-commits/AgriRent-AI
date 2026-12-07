"""AI Equipment Recommendation API route."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.ml.recommendation import recommend_equipment
from app.models.models import Booking, Equipment, User
from app.schemas.schemas import (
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
):
    """Recommend top 5 eligible agricultural equipment items using Cosine Similarity."""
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

    # Identify equipment with overlapping approved bookings for requested dates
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

    equipment_by_id = {eq.id: eq for eq in equipment_rows}
    records = [
        {
            "id": eq.id,
            "name": eq.name,
            "category": eq.category,
            "rental_price_per_day": eq.rental_price_per_day,
            "min_land_size": eq.min_land_size,
            "max_land_capacity": eq.max_land_capacity,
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
        total_evaluated=ml_output["total_evaluated"],
        total_eligible=ml_output["total_eligible"],
        recommendations=recommendations,
        message=message,
    )

