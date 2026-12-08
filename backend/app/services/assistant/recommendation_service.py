"""ML recommendation wrapper for AgriRent Farmer Assistant."""

from __future__ import annotations

from datetime import date
from sqlalchemy.orm import Session, joinedload

from app.ml.recommendation import recommend_equipment
from app.models.models import Booking, Equipment, ListingAvailability
from app.services.assistant.multilingual_service import localize_name


def run_assistant_ml_recommendations(
    db: Session,
    crop_type: str,
    land_size_acres: float,
    farming_activity: str,
    max_daily_budget: float,
    lang: str,
    district: str | None = None,
    state: str | None = None,
    equipment_category: str | None = None,
    rental_days: int = 1,
    min_hp: float | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    """Run existing Scikit-learn hybrid ML recommendation engine on real DB listings."""
    eq_rows = (
        db.query(Equipment)
        .options(
            joinedload(Equipment.crop_compatibilities),
            joinedload(Equipment.activity_compatibilities),
        )
        .filter(Equipment.is_active.is_(True))
        .all()
    )

    unavailable_ids: set[int] = set()
    if start_date and end_date:
        conflicting = (
            db.query(Booking.equipment_id)
            .filter(
                Booking.status == "approved",
                Booking.start_date <= end_date,
                Booking.end_date >= start_date,
            )
            .all()
        )
        unavailable_ids.update(r[0] for r in conflicting)
        blocked = (
            db.query(ListingAvailability.listing_id)
            .filter(
                ListingAvailability.is_blocked.is_(True),
                ListingAvailability.available_from <= end_date,
                ListingAvailability.available_to >= start_date,
            )
            .all()
        )
        unavailable_ids.update(r[0] for r in blocked)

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
        for eq in eq_rows
    ]

    ml_out = recommend_equipment(
        equipment_records=records,
        crop_type=crop_type,
        land_size_acres=land_size_acres,
        farming_activity=farming_activity,
        max_daily_budget=max_daily_budget,
        district=district,
        state=state,
        start_date=start_date,
        end_date=end_date,
        unavailable_equipment_ids=unavailable_ids,
        top_k=4,
        lang=lang,
        equipment_category=equipment_category,
        rental_days=rental_days,
        min_hp=min_hp,
    )

    eq_map = {eq.id: eq for eq in eq_rows}
    cards = []
    for item in ml_out["results"]:
        eq = eq_map[item["equipment_id"]]
        specs_parts = []
        if eq.horsepower:
            specs_parts.append(f"{eq.horsepower} HP")
        specs_parts.append(f"{eq.max_land_capacity:g} {eq.capacity_unit}")
        cards.append(
            {
                "id": eq.id,
                "source": "rental",
                "name": localize_name(eq, lang),
                "category": eq.category,
                "price_per_day": eq.rental_price_per_day,
                "pricing_unit": eq.pricing_unit,
                "location": f"{eq.district}, {eq.state}",
                "is_available": eq.is_available,
                "is_demo": eq.is_demo,
                "operator_available": eq.operator_available,
                "image_url": eq.image_url,
                "specs": " • ".join(specs_parts),
                "url": f"/equipment/{eq.id}",
                "match_score": item["match_score"],
                "reason": " ".join(item["reasons"][:2]),
            }
        )

    return {
        "total_evaluated": ml_out["total_evaluated"],
        "total_eligible": ml_out["total_eligible"],
        "cards": cards,
    }
