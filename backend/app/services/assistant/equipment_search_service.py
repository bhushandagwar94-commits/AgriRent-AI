"""Real database equipment search across owner rental listings and master catalogue."""

from __future__ import annotations

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.models.models import Equipment, EquipmentCatalogItem, EquipmentCategory
from app.services.assistant.multilingual_service import localize_name


def _extract_location_filters(lower: str, db: Session) -> dict[str, str | None]:
    """Match state, district, taluka, or village names present in the query."""
    # Check distinct states and districts from active listings
    rows = db.query(Equipment.state, Equipment.district, Equipment.taluka, Equipment.village).distinct().all()
    state = next((r[0] for r in rows if r[0] and r[0].lower() in lower), None)
    district = next((r[1] for r in rows if r[1] and r[1].lower() in lower), None)
    taluka = next((r[2] for r in rows if r[2] and r[2].lower() in lower), None)
    village = next((r[3] for r in rows if r[3] and r[3].lower() in lower), None)
    return {"state": state, "district": district, "taluka": taluka, "village": village}


def search_equipment_and_catalog(
    db: Session,
    lang: str,
    query_term: str | None = None,
    cat_group: str | None = None,
    hp: float | None = None,
    max_budget: float | None = None,
    raw_lower: str = "",
    limit: int = 5,
) -> dict:
    """Search active owner rental listings first, then fall back to reference catalogue."""
    loc = _extract_location_filters(raw_lower, db) if raw_lower else {}

    eq_q = db.query(Equipment).filter(Equipment.is_active.is_(True))
    if query_term:
        term = f"%{query_term}%"
        eq_q = eq_q.filter(
            or_(
                Equipment.name.ilike(term),
                Equipment.category.ilike(term),
                Equipment.subcategory.ilike(term),
                Equipment.category_group.ilike(term),
                Equipment.description.ilike(term),
            )
        )
    elif cat_group:
        eq_q = eq_q.filter(Equipment.category_group.ilike(f"%{cat_group}%"))

    if hp is not None:
        eq_q = eq_q.filter(Equipment.horsepower >= hp - 1.5, Equipment.horsepower <= hp + 2.5)
    if max_budget is not None:
        eq_q = eq_q.filter(Equipment.rental_price_per_day <= max_budget)
    if loc.get("state"):
        eq_q = eq_q.filter(Equipment.state.ilike(f"%{loc['state']}%"))
    if loc.get("district"):
        eq_q = eq_q.filter(Equipment.district.ilike(f"%{loc['district']}%"))
    if loc.get("taluka"):
        eq_q = eq_q.filter(Equipment.taluka.ilike(f"%{loc['taluka']}%"))
    if loc.get("village"):
        eq_q = eq_q.filter(Equipment.village.ilike(f"%{loc['village']}%"))

    rentals = (
        eq_q.order_by(Equipment.is_available.desc(), Equipment.is_demo.asc(), Equipment.rental_price_per_day.asc())
        .limit(limit)
        .all()
    )

    cards: list[dict] = []
    for eq in rentals:
        specs_parts = []
        if eq.horsepower:
            specs_parts.append(f"{eq.horsepower} HP")
        if eq.max_land_capacity:
            specs_parts.append(f"{eq.max_land_capacity:g} {eq.capacity_unit}")
        if eq.operator_available:
            specs_parts.append("Operator Available")
        cards.append(
            {
                "id": eq.id,
                "source": "rental",
                "name": localize_name(eq, lang),
                "category": eq.category,
                "price_per_day": eq.rental_price_per_day,
                "pricing_unit": eq.pricing_unit,
                "location": ", ".join([p for p in [eq.village, eq.taluka, eq.district, eq.state] if p]),
                "is_available": eq.is_available,
                "is_demo": eq.is_demo,
                "operator_available": eq.operator_available,
                "image_url": eq.image_url,
                "specs": " • ".join(specs_parts) if specs_parts else eq.category,
                "url": f"/equipment/{eq.id}",
            }
        )

    if len(cards) < 3:
        cat_q = (
            db.query(EquipmentCatalogItem)
            .options(joinedload(EquipmentCatalogItem.category), joinedload(EquipmentCatalogItem.image_mappings))
            .filter(EquipmentCatalogItem.is_published.is_(True), EquipmentCatalogItem.is_archived.is_(False))
        )
        if query_term:
            term = f"%{query_term}%"
            cat_q = cat_q.filter(
                or_(
                    EquipmentCatalogItem.name.ilike(term),
                    EquipmentCatalogItem.product_type.ilike(term),
                    EquipmentCatalogItem.search_synonyms.ilike(term),
                    EquipmentCatalogItem.farming_purpose.ilike(term),
                )
            )
        elif cat_group:
            cat_q = cat_q.filter(EquipmentCatalogItem.category.has(EquipmentCategory.name.ilike(f"%{cat_group}%")))

        if hp is not None:
            cat_q = cat_q.filter(EquipmentCatalogItem.hp_numeric >= hp - 1.5, EquipmentCatalogItem.hp_numeric <= hp + 2.5)

        for item in cat_q.limit(max(1, limit - len(cards))).all():
            img = item.image_mappings[0].image_path if item.image_mappings else None
            specs = " • ".join([p for p in [item.power_rating, item.engine_type, item.capacity] if p])
            cards.append(
                {
                    "id": item.id,
                    "source": "catalog",
                    "name": localize_name(item, lang),
                    "category": item.category.name if item.category else item.product_type,
                    "price_per_day": None,
                    "pricing_unit": "reference_only",
                    "location": "Reference Catalogue (Not a live rental)",
                    "is_available": None,
                    "is_demo": False,
                    "operator_available": False,
                    "image_url": img,
                    "specs": specs or item.product_type,
                    "url": f"/catalog/{item.id}",
                }
            )

    return {
        "cards": cards,
        "has_rentals": any(c["source"] == "rental" for c in cards),
        "has_catalog": any(c["source"] == "catalog" for c in cards),
    }
