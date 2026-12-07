"""Administrator management and platform statistics routes."""

import json
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_role
from app.database.session import get_db
from app.models.models import (
    Booking,
    Equipment,
    EquipmentCatalogItem,
    EquipmentCategory,
    EquipmentImageMap,
    EquipmentSubcategory,
    Review,
    User,
)
from app.schemas.schemas import (
    AdminDashboardStats,
    AdminEquipmentStatusUpdate,
    AdminReviewVisibilityUpdate,
    AdminUserStatusUpdate,
    BookingOut,
    DistributionCount,
    EquipmentOut,
    ReviewOut,
    UserOut,
)
from app.services.serializers import serialize_booking, serialize_equipment, serialize_review

router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"],
    dependencies=[Depends(require_role("admin"))],
)


@router.get("/dashboard", response_model=AdminDashboardStats)
def get_admin_dashboard(db: Session = Depends(get_db)):
    """Return platform-wide statistics and regional/category analytics for the admin dashboard."""
    approved_count = db.query(Booking).filter(Booking.status == "approved").count()
    state_rows = (
        db.query(Equipment.state, func.count(Equipment.id))
        .group_by(Equipment.state)
        .order_by(func.count(Equipment.id).desc())
        .all()
    )
    district_rows = (
        db.query(Equipment.district, func.count(Equipment.id))
        .group_by(Equipment.district)
        .order_by(func.count(Equipment.id).desc())
        .limit(12)
        .all()
    )
    category_rows = (
        db.query(Equipment.category_group, func.count(Equipment.id))
        .group_by(Equipment.category_group)
        .order_by(func.count(Equipment.id).desc())
        .all()
    )

    return AdminDashboardStats(
        total_farmers=db.query(User).filter(User.role == "farmer").count(),
        total_owners=db.query(User).filter(User.role == "owner").count(),
        total_equipment=db.query(Equipment).count(),
        active_equipment=db.query(Equipment).filter(Equipment.is_active.is_(True)).count(),
        total_bookings=db.query(Booking).count(),
        pending_bookings=db.query(Booking).filter(Booking.status == "pending").count(),
        approved_bookings=approved_count,
        rejected_bookings=db.query(Booking).filter(Booking.status == "rejected").count(),
        completed_bookings=db.query(Booking).filter(Booking.status == "completed").count(),
        active_rentals=approved_count,
        total_reviews=db.query(Review).count(),
        state_distribution=[DistributionCount(label=r[0], count=r[1]) for r in state_rows],
        district_distribution=[DistributionCount(label=r[0], count=r[1]) for r in district_rows],
        category_distribution=[DistributionCount(label=r[0], count=r[1]) for r in category_rows],
    )


@router.get("/users", response_model=list[UserOut])
def list_all_users(db: Session = Depends(get_db)):
    """List all registered users across all roles."""
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [UserOut.model_validate(u) for u in users]


@router.patch("/users/{user_id}/status", response_model=UserOut)
def toggle_user_status(
    user_id: int,
    payload: AdminUserStatusUpdate,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """Activate or deactivate a user account."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if user.id == current_user.id and not payload.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own account.",
        )
    user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/equipment", response_model=list[EquipmentOut])
def list_all_equipment(db: Session = Depends(get_db)):
    """List all equipment listings (active and inactive) for admin review."""
    items = (
        db.query(Equipment)
        .options(
            joinedload(Equipment.owner).joinedload(User.owner_profile),
            joinedload(Equipment.crop_compatibilities),
            joinedload(Equipment.activity_compatibilities),
            joinedload(Equipment.reviews),
        )
        .order_by(Equipment.created_at.desc())
        .all()
    )
    return [serialize_equipment(item, db) for item in items]


@router.patch("/equipment/{equipment_id}/status", response_model=EquipmentOut)
def toggle_equipment_status(
    equipment_id: int,
    payload: AdminEquipmentStatusUpdate,
    db: Session = Depends(get_db),
):
    """Activate or deactivate an equipment listing."""
    item = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found.")
    item.is_active = payload.is_active
    db.commit()
    refreshed = (
        db.query(Equipment)
        .options(
            joinedload(Equipment.owner).joinedload(User.owner_profile),
            joinedload(Equipment.crop_compatibilities),
            joinedload(Equipment.activity_compatibilities),
            joinedload(Equipment.reviews),
        )
        .filter(Equipment.id == equipment_id)
        .first()
    )
    return serialize_equipment(refreshed, db)


@router.get("/bookings", response_model=list[BookingOut])
def list_all_bookings(db: Session = Depends(get_db)):
    """List all platform bookings."""
    bookings = (
        db.query(Booking)
        .options(
            joinedload(Booking.equipment).joinedload(Equipment.owner),
            joinedload(Booking.farmer),
            joinedload(Booking.review),
        )
        .order_by(Booking.created_at.desc())
        .all()
    )
    return [serialize_booking(b) for b in bookings]


@router.get("/reviews", response_model=list[ReviewOut])
def list_all_reviews(db: Session = Depends(get_db)):
    """List all reviews (visible and hidden) for moderation."""
    reviews = (
        db.query(Review)
        .options(joinedload(Review.equipment), joinedload(Review.farmer))
        .order_by(Review.created_at.desc())
        .all()
    )
    return [serialize_review(r) for r in reviews]


@router.patch("/reviews/{review_id}/visibility", response_model=ReviewOut)
def toggle_review_visibility(
    review_id: int,
    payload: AdminReviewVisibilityUpdate,
    db: Session = Depends(get_db),
):
    """Hide or restore an inappropriate review."""
    review = (
        db.query(Review)
        .options(joinedload(Review.equipment), joinedload(Review.farmer))
        .filter(Review.id == review_id)
        .first()
    )
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found.")
    review.is_visible = payload.is_visible
    db.commit()
    db.refresh(review)
    return serialize_review(review)


class AdminCatalogItemCreate(BaseModel):
    category: str
    subcategory: str
    name: str
    name_hi: str | None = None
    name_mr: str | None = None
    product_type: str
    brand: str
    model_variant: str
    power_rating: str | None = None
    hp_numeric: float | None = None
    engine_type: str | None = None
    fuel_type: str | None = None
    capacity: str | None = None
    size_spec: str | None = None
    farming_purpose: str = "Agricultural equipment"
    supported_crops: str = "Multi-crop"
    suitable_activities: str = "Land Preparation"
    image_path: str | None = None
    source_attribution: str | None = "Admin Added"
    reference_url: str | None = None
    reference_price_inr: float | None = None
    stock_status: str = "available_reference"


class AdminCatalogItemUpdate(BaseModel):
    name: str | None = None
    brand: str | None = None
    model_variant: str | None = None
    engine_type: str | None = None
    fuel_type: str | None = None
    is_published: bool | None = None
    is_archived: bool | None = None
    stock_status: str | None = None
    verification_status: str | None = None
    image_path: str | None = None
    image_source: str | None = None


class AdminCatalogImportPayload(BaseModel):
    items: list[AdminCatalogItemCreate]


@router.get("/catalog")
def admin_list_catalog(
    search: str | None = Query(None),
    include_archived: bool = Query(True),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """List master catalogue records with governance metadata for admin review."""
    q = db.query(EquipmentCatalogItem).options(
        joinedload(EquipmentCatalogItem.category),
        joinedload(EquipmentCatalogItem.subcategory),
        joinedload(EquipmentCatalogItem.image_mappings),
    )
    if not include_archived:
        q = q.filter(EquipmentCatalogItem.is_archived.is_(False))
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                EquipmentCatalogItem.name.ilike(term),
                EquipmentCatalogItem.brand.ilike(term),
                EquipmentCatalogItem.model_variant.ilike(term),
                EquipmentCatalogItem.product_type.ilike(term),
            )
        )
    total = q.count()
    rows = q.order_by(EquipmentCatalogItem.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": r.id,
                "name": r.name,
                "category": r.category.name if r.category else "",
                "subcategory": r.subcategory.name if r.subcategory else "",
                "brand": r.brand,
                "model_variant": r.model_variant,
                "engine_type": r.engine_type,
                "fuel_type": r.fuel_type,
                "power_rating": r.power_rating,
                "stock_status": r.stock_status,
                "verification_status": r.verification_status,
                "is_published": r.is_published,
                "is_archived": r.is_archived,
                "source_attribution": r.source_attribution,
                "image_path": r.image_mappings[0].image_path if r.image_mappings else None,
            }
            for r in rows
        ],
    }


def _upsert_catalog_item(db: Session, payload: AdminCatalogItemCreate) -> tuple[EquipmentCatalogItem, bool]:
    existing = (
        db.query(EquipmentCatalogItem)
        .filter(
            EquipmentCatalogItem.name == payload.name.strip(),
            EquipmentCatalogItem.brand == payload.brand.strip(),
            EquipmentCatalogItem.model_variant == payload.model_variant.strip(),
        )
        .first()
    )
    if existing:
        return existing, False

    cat = db.query(EquipmentCategory).filter(EquipmentCategory.name.ilike(payload.category.strip())).first()
    if not cat:
        slug = payload.category.strip().lower().replace(" ", "-")
        cat = EquipmentCategory(name=payload.category.strip(), name_hi=payload.category.strip(), name_mr=payload.category.strip(), slug=slug)
        db.add(cat)
        db.flush()

    sub = (
        db.query(EquipmentSubcategory)
        .filter(EquipmentSubcategory.category_id == cat.id, EquipmentSubcategory.name.ilike(payload.subcategory.strip()))
        .first()
    )
    if not sub:
        sub = EquipmentSubcategory(category_id=cat.id, name=payload.subcategory.strip(), name_hi=payload.subcategory.strip(), name_mr=payload.subcategory.strip())
        db.add(sub)
        db.flush()

    item = EquipmentCatalogItem(
        category_id=cat.id,
        subcategory_id=sub.id,
        name=payload.name.strip(),
        name_hi=(payload.name_hi or payload.name).strip(),
        name_mr=(payload.name_mr or payload.name).strip(),
        product_type=payload.product_type.strip(),
        brand=payload.brand.strip(),
        model_variant=payload.model_variant.strip(),
        power_rating=payload.power_rating,
        hp_numeric=payload.hp_numeric,
        engine_type=payload.engine_type,
        fuel_type=payload.fuel_type,
        capacity=payload.capacity,
        size_spec=payload.size_spec,
        specs_json=json.dumps({"engine_type": payload.engine_type, "fuel_type": payload.fuel_type}, ensure_ascii=False),
        farming_purpose=payload.farming_purpose,
        supported_crops=payload.supported_crops,
        suitable_activities=payload.suitable_activities,
        source_attribution=payload.source_attribution,
        reference_url=payload.reference_url,
        reference_price_inr=payload.reference_price_inr,
        stock_status=payload.stock_status,
        verification_status="verified_reference",
        is_published=True,
        is_archived=False,
        last_reviewed_at=date.today().isoformat(),
    )
    db.add(item)
    db.flush()
    db.add(
        EquipmentImageMap(
            product_id=item.id,
            image_path=payload.image_path,
            image_source=payload.source_attribution or "Admin Uploaded",
            image_license="Verified",
            image_type="admin_mapped" if payload.image_path else "category_fallback",
            is_primary=True,
            alt_en=payload.name.strip(),
        )
    )
    return item, True


@router.post("/catalog", status_code=status.HTTP_201_CREATED)
def admin_create_catalog_item(payload: AdminCatalogItemCreate, db: Session = Depends(get_db)):
    """Create a new master equipment item or variant."""
    item, created = _upsert_catalog_item(db, payload)
    if not created:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate equipment variant already exists.")
    db.commit()
    return {"id": item.id, "name": item.name, "created": True}


@router.patch("/catalog/{item_id}")
def admin_update_catalog_item(item_id: int, payload: AdminCatalogItemUpdate, db: Session = Depends(get_db)):
    """Edit, publish/unpublish, archive, or update image mapping for a master catalogue entry."""
    item = (
        db.query(EquipmentCatalogItem)
        .options(joinedload(EquipmentCatalogItem.image_mappings))
        .filter(EquipmentCatalogItem.id == item_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Catalogue item not found.")

    for field in ("name", "brand", "model_variant", "engine_type", "fuel_type", "is_published", "is_archived", "stock_status", "verification_status"):
        val = getattr(payload, field)
        if val is not None:
            setattr(item, field, val)

    if payload.image_path is not None:
        if item.image_mappings:
            item.image_mappings[0].image_path = payload.image_path
            if payload.image_source:
                item.image_mappings[0].image_source = payload.image_source
        else:
            db.add(EquipmentImageMap(product_id=item.id, image_path=payload.image_path, image_source=payload.image_source or "Admin Mapped", image_type="admin_mapped", is_primary=True))

    db.commit()
    return {"id": item.id, "is_published": item.is_published, "is_archived": item.is_archived}


@router.post("/catalog/import-preview")
def admin_preview_catalog_import(payload: AdminCatalogImportPayload, db: Session = Depends(get_db)):
    """Validate incoming CSV/JSON rows and detect duplicates before committing."""
    existing = {(r[0], r[1], r[2]) for r in db.query(EquipmentCatalogItem.name, EquipmentCatalogItem.brand, EquipmentCatalogItem.model_variant).all()}
    preview_rows = []
    new_count = 0
    dup_count = 0
    for row in payload.items:
        key = (row.name.strip(), row.brand.strip(), row.model_variant.strip())
        is_dup = key in existing
        if is_dup:
            dup_count += 1
        else:
            new_count += 1
        preview_rows.append({"name": row.name, "brand": row.brand, "model_variant": row.model_variant, "status": "duplicate" if is_dup else "ready_to_import"})
    return {"total": len(payload.items), "ready_to_import": new_count, "duplicates": dup_count, "rows": preview_rows[:50]}


@router.post("/catalog/import-commit")
def admin_commit_catalog_import(payload: AdminCatalogImportPayload, db: Session = Depends(get_db)):
    """Commit validated master catalogue items while skipping duplicates."""
    inserted = 0
    skipped = 0
    for row in payload.items:
        _, created = _upsert_catalog_item(db, row)
        if created:
            inserted += 1
        else:
            skipped += 1
    db.commit()
    return {"inserted": inserted, "skipped_duplicates": skipped}

