"""Equipment listing, search, filtering, and image upload routes."""

import math
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_role
from app.core.config import get_settings
from app.core.india_regions import (
    EQUIPMENT_CATEGORIES_BY_GROUP,
    INDIA_STATES_AND_DISTRICTS,
    REGIONAL_CROPS_BY_STATE,
    infer_category_group,
)
from app.database.session import get_db
from app.models.models import (
    Booking,
    Equipment,
    EquipmentActivityCompatibility,
    EquipmentCropCompatibility,
    EquipmentImage,
    SavedEquipment,
    User,
)
from app.schemas.schemas import (
    EquipmentCreate,
    EquipmentListResponse,
    EquipmentOut,
    EquipmentUpdate,
)
from app.services.serializers import serialize_equipment

router = APIRouter(prefix="/api/equipment", tags=["Equipment"])
settings = get_settings()

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def _sync_compatibilities(
    db: Session,
    equipment_id: int,
    crops: list[str] | None,
    activities: list[str] | None,
) -> None:
    """Replace crop and activity compatibility rows for an equipment record."""
    if crops is not None:
        db.query(EquipmentCropCompatibility).filter(
            EquipmentCropCompatibility.equipment_id == equipment_id
        ).delete()
        seen_crops: set[str] = set()
        for crop in crops:
            cleaned = crop.strip()
            if cleaned and cleaned.lower() not in seen_crops:
                seen_crops.add(cleaned.lower())
                db.add(EquipmentCropCompatibility(equipment_id=equipment_id, crop_name=cleaned))

    if activities is not None:
        db.query(EquipmentActivityCompatibility).filter(
            EquipmentActivityCompatibility.equipment_id == equipment_id
        ).delete()
        seen_acts: set[str] = set()
        for act in activities:
            cleaned = act.strip()
            if cleaned and cleaned.lower() not in seen_acts:
                seen_acts.add(cleaned.lower())
                db.add(
                    EquipmentActivityCompatibility(
                        equipment_id=equipment_id, activity_name=cleaned
                    )
                )


def _sync_gallery_images(db: Session, equipment_id: int, gallery: list[str] | None) -> None:
    """Replace gallery images for an equipment record."""
    if gallery is None:
        return
    db.query(EquipmentImage).filter(EquipmentImage.equipment_id == equipment_id).delete()
    for idx, url in enumerate(gallery):
        cleaned = (url or "").strip()
        if cleaned:
            db.add(EquipmentImage(equipment_id=equipment_id, image_url=cleaned, sort_order=idx))


@router.get("/catalog-meta")
def get_catalog_metadata():
    """Return India states/districts, 12 equipment categories, and regional crop associations."""
    return {
        "states_and_districts": INDIA_STATES_AND_DISTRICTS,
        "categories_by_group": EQUIPMENT_CATEGORIES_BY_GROUP,
        "regional_crops": REGIONAL_CROPS_BY_STATE,
    }


@router.get("/regions")
def get_region_availability(db: Session = Depends(get_db)):
    """Return real state-wise listings, category counts, and available counts from the DB."""
    all_active = (
        db.query(Equipment.state, Equipment.district, Equipment.category_group, Equipment.is_available)
        .filter(Equipment.is_active.is_(True))
        .all()
    )
    state_map: dict[str, dict] = {}
    district_map: dict[tuple[str, str], int] = {}
    cat_map: dict[str, int] = {}

    for st, dist, grp, avail in all_active:
        entry = state_map.setdefault(st, {"count": 0, "available_count": 0, "groups": set()})
        entry["count"] += 1
        if avail:
            entry["available_count"] += 1
        if grp:
            entry["groups"].add(grp)
        district_map[(st, dist)] = district_map.get((st, dist), 0) + 1
        cat_map[grp] = cat_map.get(grp, 0) + 1

    states_list = sorted(
        [
            {
                "state": st,
                "count": info["count"],
                "available_count": info["available_count"],
                "categories_count": len(info["groups"]),
            }
            for st, info in state_map.items()
        ],
        key=lambda x: x["count"],
        reverse=True,
    )
    districts_list = sorted(
        [{"state": s, "district": d, "count": c} for (s, d), c in district_map.items()],
        key=lambda x: x["count"],
        reverse=True,
    )
    cat_list = sorted(
        [{"category_group": g, "count": c} for g, c in cat_map.items()],
        key=lambda x: x["count"],
        reverse=True,
    )

    total_equipment = len(all_active)
    available_equipment = sum(1 for _, _, _, avail in all_active if avail)
    total_bookings = db.query(Booking).count()
    return {
        "states": states_list,
        "districts": districts_list,
        "category_groups": cat_list,
        "stats": {
            "total_equipment": total_equipment,
            "available_equipment": available_equipment,
            "states_covered": len(states_list),
            "districts_covered": len(districts_list),
            "category_groups_count": len(cat_list),
            "total_bookings": total_bookings,
        },
    }


@router.get("/india-availability")
def get_india_availability_map(db: Session = Depends(get_db)):
    """Return 28-state & 8-UT rental availability strictly separated from catalogue reference counts."""
    from app.core.india_regions import INDIA_STATES_AND_DISTRICTS
    from app.database.seed_reference_data import UNION_TERRITORIES
    from app.models.models import EquipmentCatalogItem

    rows = (
        db.query(
            Equipment.id,
            Equipment.state,
            Equipment.district,
            Equipment.category_group,
            Equipment.is_available,
            Equipment.latitude,
            Equipment.longitude,
        )
        .filter(Equipment.is_active.is_(True))
        .all()
    )

    by_state: dict[str, dict] = {}
    with_coords = 0
    for eq_id, st, dist, grp, avail, lat, lon in rows:
        entry = by_state.setdefault(
            st,
            {"active_count": 0, "available_count": 0, "categories": set(), "districts": {}},
        )
        entry["active_count"] += 1
        if avail:
            entry["available_count"] += 1
        if grp:
            entry["categories"].add(grp)
        if dist:
            entry["districts"][dist] = entry["districts"].get(dist, 0) + 1
        if lat is not None and lon is not None:
            with_coords += 1

    state_codes = {
        "Andhra Pradesh": "AP",
        "Arunachal Pradesh": "AR",
        "Assam": "AS",
        "Bihar": "BR",
        "Chhattisgarh": "CG",
        "Goa": "GA",
        "Gujarat": "GJ",
        "Haryana": "HR",
        "Himachal Pradesh": "HP",
        "Jharkhand": "JH",
        "Karnataka": "KA",
        "Kerala": "KL",
        "Madhya Pradesh": "MP",
        "Maharashtra": "MH",
        "Manipur": "MN",
        "Meghalaya": "ML",
        "Mizoram": "MZ",
        "Nagaland": "NL",
        "Odisha": "OD",
        "Punjab": "PB",
        "Rajasthan": "RJ",
        "Sikkim": "SK",
        "Tamil Nadu": "TN",
        "Telangana": "TS",
        "Tripura": "TR",
        "Uttar Pradesh": "UP",
        "Uttarakhand": "UK",
        "West Bengal": "WB",
        "Andaman and Nicobar Islands": "AN",
        "Chandigarh": "CH",
        "Dadra and Nagar Haveli and Daman and Diu": "DN",
        "Delhi": "DL",
        "Jammu and Kashmir": "JK",
        "Ladakh": "LA",
        "Lakshadweep": "LD",
        "Puducherry": "PY",
    }

    states_payload = []
    for st_name in INDIA_STATES_AND_DISTRICTS.keys():
        info = by_state.get(st_name)
        active_cnt = info["active_count"] if info else 0
        avail_cnt = info["available_count"] if info else 0
        dists = info["districts"] if info else {}
        states_payload.append(
            {
                "state": st_name,
                "state_name": st_name,
                "state_code": state_codes.get(st_name, st_name[:2].upper()),
                "is_union_territory": st_name in UNION_TERRITORIES,
                "active_count": active_cnt,
                "active_listing_count": active_cnt,
                "available_count": avail_cnt,
                "available_listing_count": avail_cnt,
                "district_count": len(dists),
                "categories": sorted(list(info["categories"])) if info else [],
                "districts": dists,
            }
        )

    catalog_count = db.query(EquipmentCatalogItem).filter(EquipmentCatalogItem.is_published.is_(True)).count()
    return {
        "total_states_and_uts": len(states_payload),
        "catalog_reference_count": catalog_count,
        "total_active_rentals": len(rows),
        "total_available_rentals": sum(1 for r in rows if r[4]),
        "listings_with_coordinates": with_coords,
        "states": states_payload,
    }


@router.get("/saved/my", response_model=list[EquipmentOut])
def get_my_saved_equipment(
    current_user: User = Depends(require_role("farmer")),
    db: Session = Depends(get_db),
):
    """Return equipment saved/bookmarked by the logged-in farmer."""
    saved_ids = [
        row[0]
        for row in db.query(SavedEquipment.equipment_id)
        .filter(SavedEquipment.farmer_id == current_user.id)
        .order_by(SavedEquipment.created_at.desc())
        .all()
    ]
    if not saved_ids:
        return []
    items = (
        db.query(Equipment)
        .options(
            joinedload(Equipment.owner).joinedload(User.owner_profile),
            joinedload(Equipment.crop_compatibilities),
            joinedload(Equipment.activity_compatibilities),
            joinedload(Equipment.reviews),
            joinedload(Equipment.images),
        )
        .filter(Equipment.id.in_(saved_ids), Equipment.is_active.is_(True))
        .all()
    )
    return [serialize_equipment(item, db) for item in items]


@router.post("/{equipment_id}/save", status_code=status.HTTP_201_CREATED)
def save_equipment(
    equipment_id: int,
    current_user: User = Depends(require_role("farmer")),
    db: Session = Depends(get_db),
):
    """Save an equipment listing to the farmer's bookmarks."""
    item = db.query(Equipment).filter(Equipment.id == equipment_id, Equipment.is_active.is_(True)).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found.")
    existing = (
        db.query(SavedEquipment)
        .filter(SavedEquipment.farmer_id == current_user.id, SavedEquipment.equipment_id == equipment_id)
        .first()
    )
    if not existing:
        db.add(SavedEquipment(farmer_id=current_user.id, equipment_id=equipment_id))
        db.commit()
    return {"saved": True, "equipment_id": equipment_id}


@router.delete("/{equipment_id}/save", status_code=status.HTTP_200_OK)
def unsave_equipment(
    equipment_id: int,
    current_user: User = Depends(require_role("farmer")),
    db: Session = Depends(get_db),
):
    """Remove an equipment listing from the farmer's bookmarks."""
    db.query(SavedEquipment).filter(
        SavedEquipment.farmer_id == current_user.id,
        SavedEquipment.equipment_id == equipment_id,
    ).delete()
    db.commit()
    return {"saved": False, "equipment_id": equipment_id}


@router.get("", response_model=EquipmentListResponse)
def list_equipment(
    search: str | None = Query(None),
    category_group: str | None = Query(None),
    category: str | None = Query(None),
    subcategory: str | None = Query(None),
    crop: str | None = Query(None),
    activity: str | None = Query(None),
    min_price: float | None = Query(None, ge=0),
    max_price: float | None = Query(None, gt=0),
    budget_tier: str | None = Query(None),
    pricing_unit: str | None = Query(None),
    operator_available: bool | None = Query(None),
    service_based: bool | None = Query(None),
    min_capacity: float | None = Query(None, gt=0),
    village: str | None = Query(None),
    taluka: str | None = Query(None),
    district: str | None = Query(None),
    state: str | None = Query(None),
    available_only: bool = Query(False),
    sort_by: str = Query("recent"),
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=50),
    db: Session = Depends(get_db),
):
    """Browse active equipment listings with India region, multilingual search, and budget filters."""
    query = (
        db.query(Equipment)
        .options(
            joinedload(Equipment.owner).joinedload(User.owner_profile),
            joinedload(Equipment.crop_compatibilities),
            joinedload(Equipment.activity_compatibilities),
            joinedload(Equipment.reviews),
            joinedload(Equipment.images),
        )
        .filter(Equipment.is_active.is_(True))
    )

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Equipment.name.ilike(term),
                Equipment.name_hi.ilike(term),
                Equipment.name_mr.ilike(term),
                Equipment.description.ilike(term),
                Equipment.description_hi.ilike(term),
                Equipment.description_mr.ilike(term),
                Equipment.category.ilike(term),
                Equipment.category_group.ilike(term),
                Equipment.subcategory.ilike(term),
                Equipment.brand_model.ilike(term),
                Equipment.district.ilike(term),
                Equipment.taluka.ilike(term),
                Equipment.village.ilike(term),
            )
        )
    if category_group:
        query = query.filter(Equipment.category_group.ilike(category_group.strip()))
    if category:
        query = query.filter(Equipment.category.ilike(category.strip()))
    if subcategory:
        query = query.filter(Equipment.subcategory.ilike(f"%{subcategory.strip()}%"))
    if budget_tier == "low":
        query = query.filter(Equipment.rental_price_per_day <= 500)
    elif budget_tier == "medium":
        query = query.filter(
            Equipment.rental_price_per_day > 500,
            Equipment.rental_price_per_day <= 2000,
        )
    elif budget_tier == "heavy":
        query = query.filter(Equipment.rental_price_per_day > 2000)
    if pricing_unit:
        query = query.filter(Equipment.pricing_unit == pricing_unit.strip())
    if operator_available is True:
        query = query.filter(Equipment.operator_available.is_(True))
    if service_based is True:
        query = query.filter(Equipment.service_based.is_(True))
    if min_price is not None:
        query = query.filter(Equipment.rental_price_per_day >= min_price)
    if max_price is not None:
        query = query.filter(Equipment.rental_price_per_day <= max_price)
    if min_capacity is not None:
        query = query.filter(Equipment.max_land_capacity >= min_capacity)
    if village:
        query = query.filter(Equipment.village.ilike(f"%{village.strip()}%"))
    if taluka:
        query = query.filter(Equipment.taluka.ilike(f"%{taluka.strip()}%"))
    if district:
        query = query.filter(Equipment.district.ilike(f"%{district.strip()}%"))
    if state:
        query = query.filter(Equipment.state.ilike(f"%{state.strip()}%"))
    if available_only:
        query = query.filter(Equipment.is_available.is_(True))
    if crop:
        query = query.filter(
            Equipment.crop_compatibilities.any(
                EquipmentCropCompatibility.crop_name.ilike(crop.strip())
            )
        )
    if activity:
        query = query.filter(
            Equipment.activity_compatibilities.any(
                EquipmentActivityCompatibility.activity_name.ilike(activity.strip())
            )
        )

    order_clause = Equipment.created_at.desc()
    if sort_by == "price_asc":
        order_clause = Equipment.rental_price_per_day.asc()
    elif sort_by == "price_desc":
        order_clause = Equipment.rental_price_per_day.desc()
    elif sort_by == "relevance":
        order_clause = (Equipment.is_available.desc(), Equipment.max_land_capacity.desc())

    total = query.count()
    total_pages = max(1, math.ceil(total / page_size))
    if isinstance(order_clause, tuple):
        query = query.order_by(*order_clause)
    else:
        query = query.order_by(order_clause)

    items = query.offset((page - 1) * page_size).limit(page_size).all()

    return EquipmentListResponse(
        items=[serialize_equipment(item, db) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/my", response_model=list[EquipmentOut])
def get_my_equipment(
    current_user: User = Depends(require_role("owner")),
    db: Session = Depends(get_db),
):
    """Return all equipment listings owned by the logged-in equipment owner."""
    items = (
        db.query(Equipment)
        .options(
            joinedload(Equipment.owner).joinedload(User.owner_profile),
            joinedload(Equipment.crop_compatibilities),
            joinedload(Equipment.activity_compatibilities),
            joinedload(Equipment.reviews),
            joinedload(Equipment.images),
        )
        .filter(Equipment.owner_id == current_user.id)
        .order_by(Equipment.created_at.desc())
        .all()
    )
    return [serialize_equipment(item, db) for item in items]


@router.get("/{equipment_id}", response_model=EquipmentOut)
def get_equipment_detail(equipment_id: int, db: Session = Depends(get_db)):
    """Fetch complete details for a single equipment listing."""
    item = (
        db.query(Equipment)
        .options(
            joinedload(Equipment.owner).joinedload(User.owner_profile),
            joinedload(Equipment.crop_compatibilities),
            joinedload(Equipment.activity_compatibilities),
            joinedload(Equipment.reviews),
            joinedload(Equipment.images),
        )
        .filter(Equipment.id == equipment_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found.")
    return serialize_equipment(item, db)


@router.get("/{equipment_id}/availability")
def get_equipment_availability(equipment_id: int, db: Session = Depends(get_db)):
    """Return non-sensitive booked, pending, and owner-blocked date ranges for calendar display."""
    from datetime import date
    from app.models.models import Booking, ListingAvailability

    item = db.query(Equipment).filter(Equipment.id == equipment_id, Equipment.is_active.is_(True)).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found.")

    today = date.today()
    bookings = (
        db.query(Booking.start_date, Booking.end_date, Booking.status)
        .filter(
            Booking.equipment_id == equipment_id,
            Booking.status.in_(["approved", "pending"]),
            Booking.end_date >= today,
        )
        .all()
    )
    blocks = (
        db.query(ListingAvailability.available_from, ListingAvailability.available_to, ListingAvailability.reason)
        .filter(
            ListingAvailability.listing_id == equipment_id,
            ListingAvailability.is_blocked.is_(True),
            ListingAvailability.available_to >= today,
        )
        .all()
    )
    return {
        "equipment_id": equipment_id,
        "is_available": item.is_available,
        "booked_ranges": [
            {"start_date": b[0].isoformat(), "end_date": b[1].isoformat()}
            for b in bookings
            if b[2] == "approved"
        ],
        "pending_ranges": [
            {"start_date": b[0].isoformat(), "end_date": b[1].isoformat()}
            for b in bookings
            if b[2] == "pending"
        ],
        "blocked_ranges": [
            {"start_date": blk[0].isoformat(), "end_date": blk[1].isoformat(), "reason": blk[2]}
            for blk in blocks
        ],
    }


@router.post("/upload-image")
async def upload_equipment_image(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role("owner", "admin")),
):
    """Validate and store an uploaded equipment photograph."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image format. Allowed formats: JPG, JPEG, PNG, WEBP.",
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Image exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    from app.services.supabase_service import is_supabase_api_configured, upload_to_supabase_storage

    requires_persistent_storage = (
        settings.STORAGE_BACKEND.lower() == "supabase"
        or settings.ENVIRONMENT.lower() == "production"
    )
    if requires_persistent_storage:
        if not is_supabase_api_configured():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Persistent object storage is not configured. "
                    "Set SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, and SUPABASE_STORAGE_BUCKET."
                ),
            )
        remote_url = upload_to_supabase_storage(
            content,
            file.filename or f"upload{ext}",
            file.content_type or "image/jpeg",
        )
        if not remote_url:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to upload image to Supabase Storage. Verify bucket and credentials.",
            )
        return {"image_url": remote_url, "storage": "supabase"}

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    dest = upload_dir / filename
    dest.write_bytes(content)

    return {"image_url": f"/uploads/{filename}", "storage": "local"}


@router.post("", response_model=EquipmentOut, status_code=status.HTTP_201_CREATED)
def create_equipment(
    payload: EquipmentCreate,
    current_user: User = Depends(require_role("owner")),
    db: Session = Depends(get_db),
):
    """Create a new equipment listing for the logged-in equipment owner."""
    item = Equipment(
        owner_id=current_user.id,
        name=payload.name.strip(),
        category_group=(payload.category_group or infer_category_group(payload.category)).strip(),
        category=payload.category.strip(),
        subcategory=(payload.subcategory or payload.category).strip(),
        brand_model=payload.brand_model.strip() if payload.brand_model else None,
        condition=payload.condition.strip(),
        description=payload.description.strip(),
        image_url=payload.image_url,
        rental_price_per_day=payload.rental_price_per_day,
        pricing_unit=payload.pricing_unit,
        security_deposit=payload.security_deposit,
        operator_available=payload.operator_available,
        service_based=payload.service_based,
        min_land_size=payload.min_land_size,
        max_land_capacity=payload.max_land_capacity,
        capacity_unit=payload.capacity_unit,
        horsepower=payload.horsepower,
        tank_capacity_litres=payload.tank_capacity_litres,
        village=payload.village.strip(),
        taluka=payload.taluka.strip() if payload.taluka else payload.village.strip(),
        district=payload.district.strip(),
        state=payload.state.strip(),
        pin_code=payload.pin_code.strip() if payload.pin_code else None,
        latitude=payload.latitude,
        longitude=payload.longitude,
        is_available=payload.is_available,
        is_active=True,
        is_demo=False,
    )
    db.add(item)
    db.flush()

    _sync_compatibilities(db, item.id, payload.supported_crops, payload.supported_activities)
    _sync_gallery_images(db, item.id, payload.gallery_images)
    db.commit()
    db.refresh(item)
    return get_equipment_detail(item.id, db)


@router.put("/{equipment_id}", response_model=EquipmentOut)
def update_equipment(
    equipment_id: int,
    payload: EquipmentUpdate,
    current_user: User = Depends(require_role("owner", "admin")),
    db: Session = Depends(get_db),
):
    """Update an equipment listing. Owners may only edit their own listings."""
    item = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found.")
    if current_user.role != "admin" and item.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only edit your own equipment listings.",
        )

    updatable_fields = (
        "name",
        "category_group",
        "category",
        "subcategory",
        "brand_model",
        "condition",
        "description",
        "image_url",
        "rental_price_per_day",
        "pricing_unit",
        "security_deposit",
        "operator_available",
        "service_based",
        "min_land_size",
        "max_land_capacity",
        "capacity_unit",
        "horsepower",
        "tank_capacity_litres",
        "village",
        "taluka",
        "district",
        "state",
        "pin_code",
        "latitude",
        "longitude",
        "is_available",
    )
    for field in updatable_fields:
        val = getattr(payload, field)
        if val is not None:
            setattr(item, field, val.strip() if isinstance(val, str) else val)

    if item.max_land_capacity < item.min_land_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="max_land_capacity must be >= min_land_size.",
        )

    _sync_compatibilities(db, item.id, payload.supported_crops, payload.supported_activities)
    _sync_gallery_images(db, item.id, payload.gallery_images)
    db.commit()
    return get_equipment_detail(item.id, db)


@router.delete("/{equipment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_equipment(
    equipment_id: int,
    current_user: User = Depends(require_role("owner", "admin")),
    db: Session = Depends(get_db),
):
    """Delete an equipment listing. Owners may only delete their own listings."""
    item = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found.")
    if current_user.role != "admin" and item.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own equipment listings.",
        )
    db.delete(item)
    db.commit()
    return None

