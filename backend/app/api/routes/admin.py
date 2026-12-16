"""Administrator management and platform statistics routes."""

import csv
import io
import json
import uuid
from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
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
    EquipmentMaster,
    EquipmentSubcategory,
    EquipmentVariant,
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


class AdminCategoryCreate(BaseModel):
    name: str
    name_hi: str
    name_mr: str
    slug: str | None = None


class AdminSubcategoryCreate(BaseModel):
    category_id: int
    name: str
    name_hi: str
    name_mr: str


@router.get("/system-status")
def get_admin_system_status(db: Session = Depends(get_db)):
    """Return honest Supabase, PostgreSQL/SQLite, and catalogue verification status."""
    from app.services.supabase_service import get_supabase_status

    total_cat = db.query(func.count(EquipmentCatalogItem.id)).scalar() or 0
    verified_cat = (
        db.query(func.count(EquipmentCatalogItem.id))
        .filter(
            EquipmentCatalogItem.verification_status.in_(
                ["verified_reference", "manufacturer_verified"]
            )
        )
        .scalar()
        or 0
    )
    return {
        "supabase": get_supabase_status(db),
        "catalog": {
            "total_records": total_cat,
            "verified_records": verified_cat,
            "unverified_records": total_cat - verified_cat,
        },
    }


@router.get("/research-analytics")
def get_research_analytics(db: Session = Depends(get_db)):
    """Return real Dataset, ML Evaluation, and Marketplace analytics for research reporting."""
    from pathlib import Path

    root_dir = Path(__file__).resolve().parents[4]
    prep_path = root_dir / "dataset" / "processed" / "preprocessing_report.json"
    eval_path = root_dir / "dataset" / "reports" / "ml_evaluation_summary.json"
    meta_path = root_dir / "backend" / "app" / "ml" / "models" / "training_metadata.json"

    prep_report = json.loads(prep_path.read_text(encoding="utf-8")) if prep_path.exists() else {}
    eval_summary = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else {}
    train_meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}

    total_catalog = db.query(func.count(EquipmentCatalogItem.id)).scalar() or 0
    total_categories = db.query(func.count(EquipmentCategory.id)).scalar() or 0
    actual_owner_listings = db.query(func.count(Equipment.id)).filter(Equipment.is_demo.is_(False)).scalar() or 0
    demo_listings = db.query(func.count(Equipment.id)).filter(Equipment.is_demo.is_(True)).scalar() or 0

    return {
        "dataset_analytics": {
            "sql_catalog_records": total_catalog,
            "sql_categories": total_categories,
            "external_farmech_records": prep_report.get("external_farmech_records", 0),
            "sql_rental_listing_records": prep_report.get("sql_rental_listing_records", 0),
            "cleaned_combined_records": prep_report.get("cleaned_combined_records", 0),
            "duplicates_removed": prep_report.get("duplicates_removed", 0),
            "classification_dataset_records": prep_report.get("classification_dataset_records", 0),
            "missing_values_per_column": prep_report.get("missing_values_per_column", {}),
        },
        "ml_analytics": {
            "model_version": train_meta.get("model_version"),
            "last_trained_at": train_meta.get("trained_at"),
            "classification": eval_summary.get("classification_evaluation"),
            "recommendation": eval_summary.get("recommendation_evaluation"),
        },
        "marketplace_analytics": {
            "registered_farmers": db.query(func.count(User.id)).filter(User.role == "farmer").scalar() or 0,
            "registered_owners": db.query(func.count(User.id)).filter(User.role == "owner").scalar() or 0,
            "actual_owner_listings": actual_owner_listings,
            "demo_listings": demo_listings,
            "total_bookings": db.query(func.count(Booking.id)).scalar() or 0,
            "completed_rentals": db.query(func.count(Booking.id)).filter(Booking.status == "completed").scalar() or 0,
        },
    }


@router.post("/catalog/categories", status_code=status.HTTP_201_CREATED)
def admin_create_category(payload: AdminCategoryCreate, db: Session = Depends(get_db)):
    """Create a new standardized equipment category (prevents duplicates)."""
    existing = db.query(EquipmentCategory).filter(EquipmentCategory.name.ilike(payload.name.strip())).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Category already exists.")
    slug = (payload.slug or payload.name.strip().lower().replace(" ", "-")).strip()
    cat = EquipmentCategory(
        name=payload.name.strip(),
        name_hi=payload.name_hi.strip(),
        name_mr=payload.name_mr.strip(),
        slug=slug,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return {"id": cat.id, "name": cat.name, "slug": cat.slug}


@router.post("/catalog/subcategories", status_code=status.HTTP_201_CREATED)
def admin_create_subcategory(payload: AdminSubcategoryCreate, db: Session = Depends(get_db)):
    """Create a new subcategory under an existing category (prevents duplicates)."""
    cat = db.query(EquipmentCategory).filter(EquipmentCategory.id == payload.category_id).first()
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent category not found.")
    existing = (
        db.query(EquipmentSubcategory)
        .filter(
            EquipmentSubcategory.category_id == payload.category_id,
            EquipmentSubcategory.name.ilike(payload.name.strip()),
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Subcategory already exists.")
    sub = EquipmentSubcategory(
        category_id=payload.category_id,
        name=payload.name.strip(),
        name_hi=payload.name_hi.strip(),
        name_mr=payload.name_mr.strip(),
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return {"id": sub.id, "category_id": sub.category_id, "name": sub.name}


def _parse_import_file(file: UploadFile, content: bytes) -> tuple[list[dict], list[str]]:
    """Parse CSV or JSON upload into row dicts with validation errors."""
    filename = (file.filename or "").lower()
    errors: list[str] = []
    rows: list[dict] = []
    text_content = content.decode("utf-8-sig", errors="replace")

    if filename.endswith(".json"):
        try:
            parsed = json.loads(text_content)
            if isinstance(parsed, dict) and isinstance(parsed.get("items"), list):
                rows = parsed["items"]
            elif isinstance(parsed, list):
                rows = parsed
            else:
                errors.append("JSON must be an array of objects or {'items': [...]}.")
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON syntax: {exc}")
    elif filename.endswith(".csv"):
        reader = csv.DictReader(io.StringIO(text_content))
        rows = [dict(r) for r in reader]
    else:
        errors.append("Unsupported file type. Upload .csv or .json.")

    return rows, errors


def _validate_import_rows(rows: list[dict], db: Session) -> dict:
    existing = {
        (r[0].strip().lower(), r[1].strip().lower(), r[2].strip().lower())
        for r in db.query(
            EquipmentCatalogItem.name,
            EquipmentCatalogItem.brand,
            EquipmentCatalogItem.model_variant,
        ).all()
    }
    seen_in_file: set[tuple[str, str, str]] = set()
    valid_items: list[AdminCatalogItemCreate] = []
    preview_rows: list[dict] = []
    row_errors: list[dict] = []
    dup_count = 0

    for idx, raw in enumerate(rows, start=1):
        name = str(raw.get("name") or "").strip()
        brand = str(raw.get("brand") or "").strip()
        model_variant = str(raw.get("model_variant") or "").strip()
        category = str(raw.get("category") or "").strip()
        subcategory = str(raw.get("subcategory") or "").strip()
        source = str(raw.get("source_attribution") or "").strip()

        missing = [
            f
            for f, v in [
                ("name", name),
                ("brand", brand),
                ("model_variant", model_variant),
                ("category", category),
                ("subcategory", subcategory),
                ("source_attribution", source),
            ]
            if not v
        ]
        if missing:
            row_errors.append({"row": idx, "name": name or "(missing)", "error": f"Missing required fields: {', '.join(missing)}"})
            continue

        key = (name.lower(), brand.lower(), model_variant.lower())
        if key in existing or key in seen_in_file:
            dup_count += 1
            preview_rows.append({"row": idx, "name": name, "brand": brand, "model_variant": model_variant, "status": "duplicate"})
            continue

        seen_in_file.add(key)
        item_obj = AdminCatalogItemCreate(
            category=category,
            subcategory=subcategory,
            name=name,
            name_hi=str(raw.get("name_hi") or name).strip(),
            name_mr=str(raw.get("name_mr") or name).strip(),
            product_type=str(raw.get("product_type") or subcategory).strip(),
            brand=brand,
            model_variant=model_variant,
            power_rating=raw.get("power_rating") or None,
            hp_numeric=float(raw["hp_numeric"]) if raw.get("hp_numeric") not in (None, "") else None,
            engine_type=raw.get("engine_type") or None,
            fuel_type=raw.get("fuel_type") or None,
            capacity=raw.get("capacity") or None,
            size_spec=raw.get("size_spec") or None,
            farming_purpose=str(raw.get("farming_purpose") or f"{name} agricultural reference equipment").strip(),
            supported_crops=str(raw.get("supported_crops") or "Wheat, Paddy, Cotton, Soybean").strip(),
            suitable_activities=str(raw.get("suitable_activities") or "Farming Operations").strip(),
            source_attribution=source,
            reference_price_inr=float(raw["reference_price_inr"]) if raw.get("reference_price_inr") not in (None, "") else None,
            stock_status=str(raw.get("stock_status") or "available_reference").strip(),
            image_path=raw.get("image_path") or None,
        )
        valid_items.append(item_obj)
        preview_rows.append({"row": idx, "name": name, "brand": brand, "model_variant": model_variant, "status": "ready_to_import"})

    return {
        "total": len(rows),
        "ready_to_import": len(valid_items),
        "duplicates": dup_count,
        "error_count": len(row_errors),
        "errors": row_errors[:50],
        "preview_rows": preview_rows[:50],
        "_valid_items": valid_items,
    }


@router.post("/catalog/import-file-preview")
async def admin_preview_catalog_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Preview and validate a CSV or JSON catalogue file before committing."""
    content = await file.read()
    rows, parse_errors = _parse_import_file(file, content)
    if parse_errors:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="; ".join(parse_errors))
    result = _validate_import_rows(rows, db)
    result.pop("_valid_items", None)
    return result


@router.post("/catalog/import-file-commit")
async def admin_commit_catalog_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Commit validated CSV/JSON reference catalogue items with a rollback batch ID.

    Never automatically converts reference catalogue entries into owner rental listings.
    """
    content = await file.read()
    rows, parse_errors = _parse_import_file(file, content)
    if parse_errors:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="; ".join(parse_errors))
    validated = _validate_import_rows(rows, db)
    valid_items: list[AdminCatalogItemCreate] = validated["_valid_items"]
    batch_id = f"batch-{uuid.uuid4().hex[:12]}"

    inserted = 0
    for item_payload in valid_items:
        cat_item, created = _upsert_catalog_item(db, item_payload)
        if created:
            # Mark as pending_review unless explicitly verified
            cat_item.verification_status = "pending_review"
            master = EquipmentMaster(
                standard_code=f"IMP-{batch_id}-{inserted + 1}",
                category_id=cat_item.category_id,
                subcategory_id=cat_item.subcategory_id,
                name=cat_item.name,
                name_hi=cat_item.name_hi,
                name_mr=cat_item.name_mr,
                product_type=cat_item.product_type,
                farming_purpose=cat_item.farming_purpose,
                applicable_activities=cat_item.suitable_activities,
                relevant_crops=cat_item.supported_crops,
                verification_status="pending_review",
                import_batch_id=batch_id,
            )
            db.add(master)
            db.flush()
            db.add(
                EquipmentVariant(
                    master_id=master.id,
                    brand=cat_item.brand,
                    model_variant=cat_item.model_variant,
                    power_rating=cat_item.power_rating,
                    hp_numeric=cat_item.hp_numeric,
                    engine_type=cat_item.engine_type,
                    fuel_type=cat_item.fuel_type,
                    capacity=cat_item.capacity,
                    size_spec=cat_item.size_spec,
                    reference_price_inr=cat_item.reference_price_inr,
                    stock_status=cat_item.stock_status,
                    verification_status="pending_review",
                )
            )
            inserted += 1

    db.commit()
    return {
        "batch_id": batch_id,
        "inserted": inserted,
        "duplicates_skipped": validated["duplicates"],
        "error_count": validated["error_count"],
        "errors": validated["errors"],
    }


@router.post("/catalog/import-rollback/{batch_id}")
def admin_rollback_import_batch(batch_id: str, db: Session = Depends(get_db)):
    """Safely roll back a previously committed CSV/JSON import batch."""
    masters = db.query(EquipmentMaster).filter(EquipmentMaster.import_batch_id == batch_id).all()
    if not masters:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Import batch not found.")
    deleted_count = 0
    for m in masters:
        cat_match = (
            db.query(EquipmentCatalogItem)
            .filter(EquipmentCatalogItem.name == m.name)
            .first()
        )
        if cat_match:
            db.delete(cat_match)
        db.delete(m)
        deleted_count += 1
    db.commit()
    return {"batch_id": batch_id, "rolled_back_records": deleted_count}

