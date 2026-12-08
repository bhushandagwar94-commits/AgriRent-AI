"""Equipment comparison service for up to 3 real rental listings."""

from __future__ import annotations

from sqlalchemy.orm import Session, joinedload

from app.models.models import Equipment
from app.services.assistant.multilingual_service import localize_name


def compare_equipment_listings(
    db: Session,
    equipment_ids: list[int],
    lang: str = "en",
    requested_activity: str | None = None,
) -> dict | None:
    """Compare 2 to 3 real Equipment listings and explain differences in simple language."""
    clean_ids = list(dict.fromkeys(equipment_ids))[:3]
    if len(clean_ids) < 2:
        return None

    items = (
        db.query(Equipment)
        .options(joinedload(Equipment.activity_compatibilities))
        .filter(Equipment.id.in_(clean_ids), Equipment.is_active.is_(True))
        .all()
    )
    if len(items) < 2:
        return None

    rows = []
    for eq in items:
        acts = [a.activity_name for a in eq.activity_compatibilities]
        suits_activity = (
            any(requested_activity.lower() in a.lower() for a in acts)
            if requested_activity
            else True
        )
        rows.append(
            {
                "id": eq.id,
                "name": localize_name(eq, lang),
                "category": eq.category,
                "hp_or_capacity": f"{eq.horsepower} HP / {eq.max_land_capacity:g} {eq.capacity_unit}"
                if eq.horsepower
                else f"{eq.max_land_capacity:g} {eq.capacity_unit}",
                "price_per_day": eq.rental_price_per_day,
                "pricing_unit": eq.pricing_unit,
                "available": eq.is_available,
                "location": f"{eq.district}, {eq.state}",
                "operator_available": eq.operator_available,
                "activities": ", ".join(acts[:4]) if acts else eq.category,
                "suits_activity": suits_activity,
            }
        )

    cheapest = min(rows, key=lambda r: r["price_per_day"])
    highest_cap = max(items, key=lambda e: e.max_land_capacity)

    if lang == "hi":
        summary = (
            f"तुलना सारांश ({len(rows)} उपकरण):\n"
            f"• सबसे कम किराया: {cheapest['name']} (₹{cheapest['price_per_day']:,.0f}/{cheapest['pricing_unit']})\n"
            f"• अधिक कार्य क्षमता: {localize_name(highest_cap, lang)} ({highest_cap.max_land_capacity:g} {highest_cap.capacity_unit})"
        )
    elif lang == "mr":
        summary = (
            f"तुलना सारांश ({len(rows)} अवजारे):\n"
            f"• सर्वात कमी भाडे: {cheapest['name']} (₹{cheapest['price_per_day']:,.0f}/{cheapest['pricing_unit']})\n"
            f"• सर्वाधिक कार्य क्षमता: {localize_name(highest_cap, lang)} ({highest_cap.max_land_capacity:g} {highest_cap.capacity_unit})"
        )
    else:
        summary = (
            f"Comparison Summary ({len(rows)} listings):\n"
            f"• Most affordable: {cheapest['name']} (₹{cheapest['price_per_day']:,.0f} {cheapest['pricing_unit']})\n"
            f"• Highest capacity: {highest_cap.name} ({highest_cap.max_land_capacity:g} {highest_cap.capacity_unit})"
        )

    return {"rows": rows, "summary": summary}
