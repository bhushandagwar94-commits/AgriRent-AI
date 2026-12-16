"""Booking creation, conflict validation, and status management routes."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_role
from app.database.session import get_db
from app.models.models import Booking, BookingStatusHistory, Equipment, ListingAvailability, User
from app.schemas.schemas import BookingCreate, BookingOut, BookingStatusUpdate
from app.services.serializers import serialize_booking

router = APIRouter(prefix="/api/bookings", tags=["Bookings"])


def has_date_conflict(
    db: Session,
    equipment_id: int,
    start_date: date,
    end_date: date,
    exclude_booking_id: int | None = None,
) -> bool:
    """Return True if an approved booking or owner block overlaps [start_date, end_date]."""
    query = db.query(Booking).filter(
        Booking.equipment_id == equipment_id,
        Booking.status == "approved",
        Booking.start_date <= end_date,
        Booking.end_date >= start_date,
    )
    if exclude_booking_id is not None:
        query = query.filter(Booking.id != exclude_booking_id)
    if query.first() is not None:
        return True

    blocked = (
        db.query(ListingAvailability)
        .filter(
            ListingAvailability.listing_id == equipment_id,
            ListingAvailability.is_blocked.is_(True),
            ListingAvailability.available_from <= end_date,
            ListingAvailability.available_to >= start_date,
        )
        .first()
    )
    return blocked is not None


@router.get("/estimate")
def estimate_booking_cost(
    equipment_id: int,
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db),
):
    """Authoritative backend rental cost estimate & date-availability check."""
    if end_date < start_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="end_date must be on or after start_date.",
        )
    equipment = db.query(Equipment).filter(Equipment.id == equipment_id, Equipment.is_active.is_(True)).first()
    if not equipment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found.")

    total_days = (end_date - start_date).days + 1
    daily_rate = float(equipment.rental_price_per_day)
    subtotal = round(daily_rate * total_days, 2)
    conflict = has_date_conflict(db, equipment.id, start_date, end_date)
    return {
        "equipment_id": equipment.id,
        "pricing_unit": equipment.pricing_unit,
        "daily_rate": daily_rate,
        "total_days": total_days,
        "subtotal": subtotal,
        "configured_security_deposit": equipment.security_deposit,
        "estimated_total": subtotal,
        "is_available_for_dates": bool(equipment.is_available and not conflict),
    }


def _booking_query(db: Session):
    return db.query(Booking).options(
        joinedload(Booking.equipment).joinedload(Equipment.owner),
        joinedload(Booking.farmer),
        joinedload(Booking.review),
    )


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreate,
    current_user: User = Depends(require_role("farmer")),
    db: Session = Depends(get_db),
):
    """Submit a new booking request with backend date-conflict and cost calculation."""
    equipment = db.query(Equipment).filter(Equipment.id == payload.equipment_id).first()
    if not equipment or not equipment.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requested equipment was not found or is inactive.",
        )
    if not equipment.is_available:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This equipment is currently marked as unavailable by the owner.",
        )
    if payload.start_date < date.today():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start date cannot be in the past.",
        )
    if has_date_conflict(db, equipment.id, payload.start_date, payload.end_date):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Selected dates overlap with an existing approved booking or unavailable period.",
        )

    total_days = (payload.end_date - payload.start_date).days + 1
    daily_rate = float(equipment.rental_price_per_day)
    total_cost = round(daily_rate * total_days, 2)

    booking = Booking(
        equipment_id=equipment.id,
        farmer_id=current_user.id,
        start_date=payload.start_date,
        end_date=payload.end_date,
        total_days=total_days,
        daily_rate=daily_rate,
        total_cost=total_cost,
        with_operator=bool(payload.with_operator and equipment.operator_available),
        booking_type="service" if equipment.service_based else payload.booking_type,
        status="pending",
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(booking)
    db.flush()
    db.add(
        BookingStatusHistory(
            booking_id=booking.id,
            previous_status=None,
            new_status="pending",
            changed_by_user_id=current_user.id,
            note="Booking requested by farmer",
        )
    )
    db.commit()

    created = _booking_query(db).filter(Booking.id == booking.id).first()
    return serialize_booking(created)


@router.get("/my", response_model=list[BookingOut])
def get_my_bookings(
    current_user: User = Depends(require_role("farmer")),
    db: Session = Depends(get_db),
):
    """List all bookings submitted by the logged-in farmer."""
    bookings = (
        _booking_query(db)
        .filter(Booking.farmer_id == current_user.id)
        .order_by(Booking.created_at.desc())
        .all()
    )
    return [serialize_booking(b) for b in bookings]


@router.get("/owner", response_model=list[BookingOut])
def get_owner_bookings(
    current_user: User = Depends(require_role("owner")),
    db: Session = Depends(get_db),
):
    """List all booking requests for equipment owned by the logged-in owner."""
    bookings = (
        _booking_query(db)
        .join(Booking.equipment)
        .filter(Equipment.owner_id == current_user.id)
        .order_by(Booking.created_at.desc())
        .all()
    )
    return [serialize_booking(b) for b in bookings]


@router.get("/{booking_id}", response_model=BookingOut)
def get_booking_detail(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetch a single booking if the user is the farmer, equipment owner, or admin."""
    booking = _booking_query(db).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    is_farmer = booking.farmer_id == current_user.id
    is_owner = booking.equipment and booking.equipment.owner_id == current_user.id
    if current_user.role != "admin" and not (is_farmer or is_owner):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    return serialize_booking(booking)


@router.patch("/{booking_id}/status", response_model=BookingOut)
def update_booking_status(
    booking_id: int,
    payload: BookingStatusUpdate,
    current_user: User = Depends(require_role("owner", "admin")),
    db: Session = Depends(get_db),
):
    """Approve, reject, or complete a booking (owner of the equipment or admin)."""
    booking = _booking_query(db).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    if current_user.role != "admin" and booking.equipment.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only manage bookings for your own equipment.",
        )

    if payload.status in ("approved", "rejected") and booking.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot change booking from '{booking.status}' to '{payload.status}'.",
        )
    if payload.status == "completed" and booking.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only approved bookings can be marked as completed.",
        )

    if payload.status == "approved":
        if has_date_conflict(
            db,
            booking.equipment_id,
            booking.start_date,
            booking.end_date,
            exclude_booking_id=booking.id,
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot approve: dates overlap with another approved booking.",
            )

    booking.status = payload.status
    if payload.owner_response_note is not None:
        booking.owner_response_note = payload.owner_response_note.strip() or None

    db.commit()
    db.refresh(booking)
    return serialize_booking(booking)


@router.patch("/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    current_user: User = Depends(require_role("farmer", "admin")),
    db: Session = Depends(get_db),
):
    """Allow a farmer to cancel their own pending booking."""
    booking = _booking_query(db).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    if current_user.role != "admin" and booking.farmer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only cancel your own bookings.",
        )

    if booking.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending bookings can be cancelled.",
        )

    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)
    return serialize_booking(booking)

