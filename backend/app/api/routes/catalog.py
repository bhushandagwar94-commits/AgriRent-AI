"""Master Indian Agricultural Equipment Catalogue API routes."""

import json
import math

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.models import (
    District,
    Equipment,
    EquipmentCatalogItem,
    EquipmentCategory,
    EquipmentSubcategory,
    State,
)

router = APIRouter(prefix="/api/catalog", tags=["Equipment Catalogue"])


def _serialize_catalog_item(item: EquipmentCatalogItem) -> dict:
    primary_img = next((img for img in item.image_mappings if img.is_primary), None)
    if not primary_img and item.image_mappings:
        primary_img = item.image_mappings[0]

    return {
        "id": item.id,
        "category": item.category.name if item.category else "",
        "category_hi": item.category.name_hi if item.category else "",
        "category_mr": item.category.name_mr if item.category else "",
        "subcategory": item.subcategory.name if item.subcategory else "",
        "name": item.name,
        "name_hi": item.name_hi,
        "name_mr": item.name_mr,
        "product_type": item.product_type,
        "brand": item.brand,
        "model_variant": item.model_variant,
        "power_rating": item.power_rating,
        "hp_numeric": item.hp_numeric,
        "engine_type": item.engine_type,
        "fuel_type": item.fuel_type,
        "capacity": item.capacity,
        "size_spec": item.size_spec,
        "specs": json.loads(item.specs_json) if item.specs_json else {},
        "farming_purpose": item.farming_purpose,
        "supported_crops": [c.strip() for c in item.supported_crops.split(",") if c.strip()],
        "suitable_activities": [a.strip() for a in item.suitable_activities.split(",") if a.strip()],
        "source_attribution": item.source_attribution,
        "reference_url": item.reference_url,
        "reference_price_inr": item.reference_price_inr,
        "stock_status": item.stock_status,
        "verification_status": item.verification_status,
        "is_published": item.is_published,
        "is_archived": item.is_archived,
        "last_reviewed_at": item.last_reviewed_at,
        "image": {
            "image_path": primary_img.image_path if primary_img else None,
            "image_source": primary_img.image_source if primary_img else None,
            "image_license": primary_img.image_license if primary_img else None,
            "image_type": primary_img.image_type if primary_img else "category_fallback",
            "alt_en": primary_img.alt_en if primary_img else item.name,
            "alt_hi": primary_img.alt_hi if primary_img else item.name_hi,
            "alt_mr": primary_img.alt_mr if primary_img else item.name_mr,
        },
    }


@router.get("/categories")
def list_catalog_categories(db: Session = Depends(get_db)):
    """Return all master catalogue categories and subcategories with item counts."""
    cats = db.query(EquipmentCategory).options(joinedload(EquipmentCategory.subcategories)).all()
    counts = dict(
        db.query(EquipmentCatalogItem.category_id, func.count(EquipmentCatalogItem.id))
        .group_by(EquipmentCatalogItem.category_id)
        .all()
    )
    total_items = sum(counts.values())
    return {
        "total_items": total_items,
        "categories": [
            {
                "id": c.id,
                "name": c.name,
                "name_hi": c.name_hi,
                "name_mr": c.name_mr,
                "slug": c.slug,
                "count": counts.get(c.id, 0),
                "subcategories": sorted([s.name for s in c.subcategories]),
            }
            for c in cats
        ],
    }


@router.get("")
def search_catalog(
    search: str | None = Query(None),
    category: str | None = Query(None),
    subcategory: str | None = Query(None),
    brand: str | None = Query(None),
    engine_type: str | None = Query(None),
    fuel_type: str | None = Query(None),
    application: str | None = Query(None),
    stock_status: str | None = Query(None),
    min_hp: float | None = Query(None, ge=0),
    max_hp: float | None = Query(None, gt=0),
    page: int = Query(1, ge=1),
    page_size: int = Query(18, ge=1, le=60),
    db: Session = Depends(get_db),
):
    """Search and filter the 1,000+ item master agricultural equipment catalogue."""
    query = (
        db.query(EquipmentCatalogItem)
        .options(
            joinedload(EquipmentCatalogItem.category),
            joinedload(EquipmentCatalogItem.subcategory),
            joinedload(EquipmentCatalogItem.image_mappings),
        )
        .filter(
            EquipmentCatalogItem.is_published.is_(True),
            EquipmentCatalogItem.is_archived.is_(False),
        )
    )

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                EquipmentCatalogItem.name.ilike(term),
                EquipmentCatalogItem.name_hi.ilike(term),
                EquipmentCatalogItem.name_mr.ilike(term),
                EquipmentCatalogItem.brand.ilike(term),
                EquipmentCatalogItem.product_type.ilike(term),
                EquipmentCatalogItem.search_synonyms.ilike(term),
                EquipmentCatalogItem.farming_purpose.ilike(term),
            )
        )
    if category:
        query = query.filter(
            EquipmentCatalogItem.category.has(EquipmentCategory.name.ilike(category.strip()))
        )
    if subcategory:
        query = query.filter(
            EquipmentCatalogItem.subcategory.has(
                EquipmentSubcategory.name.ilike(f"%{subcategory.strip()}%")
            )
        )
    if brand:
        query = query.filter(EquipmentCatalogItem.brand.ilike(f"%{brand.strip()}%"))
    if engine_type:
        query = query.filter(EquipmentCatalogItem.engine_type.ilike(f"%{engine_type.strip()}%"))
    if fuel_type:
        query = query.filter(EquipmentCatalogItem.fuel_type.ilike(f"%{fuel_type.strip()}%"))
    if application:
        app_term = f"%{application.strip()}%"
        query = query.filter(
            or_(
                EquipmentCatalogItem.suitable_activities.ilike(app_term),
                EquipmentCatalogItem.farming_purpose.ilike(app_term),
            )
        )
    if stock_status:
        query = query.filter(EquipmentCatalogItem.stock_status == stock_status.strip())
    if min_hp is not None:
        query = query.filter(EquipmentCatalogItem.hp_numeric >= min_hp)
    if max_hp is not None:
        query = query.filter(EquipmentCatalogItem.hp_numeric <= max_hp)

    total = query.count()
    total_pages = max(1, math.ceil(total / page_size))
    items = (
        query.order_by(EquipmentCatalogItem.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "items": [_serialize_catalog_item(i) for i in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get("/stats")
def get_catalog_stats(db: Session = Depends(get_db)):
    """Return honest counts of verified vs unverified catalogue records and hierarchy."""
    total_items = db.query(func.count(EquipmentCatalogItem.id)).scalar() or 0
    verified_count = (
        db.query(func.count(EquipmentCatalogItem.id))
        .filter(
            EquipmentCatalogItem.verification_status.in_(
                ["verified_reference", "manufacturer_verified"]
            )
        )
        .scalar()
        or 0
    )
    unverified_count = total_items - verified_count
    categories_count = db.query(func.count(EquipmentCategory.id)).scalar() or 0
    subcategories_count = db.query(func.count(EquipmentSubcategory.id)).scalar() or 0
    return {
        "total_items": total_items,
        "verified_count": verified_count,
        "unverified_count": unverified_count,
        "categories_count": categories_count,
        "subcategories_count": subcategories_count,
    }


@router.get("/locations")
def get_catalog_locations(db: Session = Depends(get_db)):
    """Return all 28 Indian states and 8 union territories with districts from DB."""
    states = db.query(State).order_by(State.name.asc()).all()
    districts = db.query(District).order_by(District.name.asc()).all()
    districts_by_state: dict[int, list[str]] = {}
    for d in districts:
        districts_by_state.setdefault(d.state_id, []).append(d.name)
    return {
        "total_states_and_uts": len(states),
        "states": [
            {
                "id": s.id,
                "name": s.name,
                "is_union_territory": s.is_union_territory,
                "districts": districts_by_state.get(s.id, []),
            }
            for s in states
        ],
    }


@router.get("/{product_id}")
def get_catalog_item_detail(product_id: int, db: Session = Depends(get_db)):
    """Return full master catalogue item specs and matching owner rental listings (if any)."""
    item = (
        db.query(EquipmentCatalogItem)
        .options(
            joinedload(EquipmentCatalogItem.category),
            joinedload(EquipmentCatalogItem.subcategory),
            joinedload(EquipmentCatalogItem.image_mappings),
        )
        .filter(EquipmentCatalogItem.id == product_id)
        .first()
    )
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Catalogue item not found.",
        )

    matching_rentals = (
        db.query(Equipment)
        .filter(
            Equipment.is_active.is_(True),
            or_(
                Equipment.catalog_item_id == item.id,
                Equipment.category.ilike(f"%{item.product_type}%"),
            ),
        )
        .limit(6)
        .all()
    )

    data = _serialize_catalog_item(item)
    data["matching_rentals"] = [
        {
            "id": r.id,
            "name": r.name,
            "rental_price_per_day": r.rental_price_per_day,
            "pricing_unit": r.pricing_unit,
            "district": r.district,
            "state": r.state,
            "is_available": r.is_available,
            "is_demo": r.is_demo,
        }
        for r in matching_rentals
    ]
    return data

