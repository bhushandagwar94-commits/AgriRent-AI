"""Booking assistant service connected to real Booking & Availability tables."""

from __future__ import annotations

from datetime import date
from sqlalchemy.orm import Session, joinedload

from app.models.models import Booking, BookingStatusHistory, Equipment, ListingAvailability, User
from app.services.assistant.multilingual_service import localize_name, t_msg


def check_equipment_date_availability(
    db: Session,
    equipment_id: int,
    start_date: date,
    end_date: date,
) -> tuple[bool, str | None]:
    """Check approved bookings and blocked availability windows for requested dates."""
    eq = db.query(Equipment).filter(Equipment.id == equipment_id, Equipment.is_active.is_(True)).first()
    if not eq:
        return False, "Equipment listing not found or inactive."
    if not eq.is_available:
        return False, "Equipment is currently marked unavailable by the owner."

    conflict = (
        db.query(Booking)
        .filter(
            Booking.equipment_id == equipment_id,
            Booking.status == "approved",
            Booking.start_date <= end_date,
            Booking.end_date >= start_date,
        )
        .first()
    )
    if conflict:
        return False, f"Already booked from {conflict.start_date} to {conflict.end_date}."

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
    if blocked:
        return False, f"Owner marked dates unavailable ({blocked.available_from} to {blocked.available_to})."

    return True, None


def get_user_bookings_summary(db: Session, current_user: User | None, lang: str) -> str:
    """Return authenticated user's own real bookings (never exposes other users' data)."""
    if not current_user:
        return t_msg(lang, "booking_login_required")

    bookings = (
        db.query(Booking)
        .options(joinedload(Booking.equipment))
        .filter(Booking.farmer_id == current_user.id)
        .order_by(Booking.created_at.desc())
        .limit(5)
        .all()
    )
    if not bookings:
        if lang == "hi":
            return "आपके खाते में अभी कोई बुकिंग नहीं है।"
        if lang == "mr":
            return "तुमच्या खात्यावर सध्या कोणतीही बुकिंग नाही."
        return "You do not have any bookings on your account yet."

    lines = []
    for b in bookings:
        eq_name = localize_name(b.equipment, lang) if b.equipment else f"Equipment #{b.equipment_id}"
        lines.append(
            f"• Booking #{b.id}: {eq_name} | {b.start_date} to {b.end_date} | ₹{b.total_cost:,.0f} | Status: {b.status}"
        )
    header = (
        "आपकी हाल की बुकिंग:" if lang == "hi" else "तुमच्या अलीकडील बुकिंग:" if lang == "mr" else "Your recent bookings:"
    )
    return header + "\n" + "\n".join(lines)


def create_confirmed_booking(
    db: Session,
    current_user: User | None,
    equipment_id: int,
    start_date: date,
    end_date: date,
    lang: str,
) -> tuple[bool, str]:
    """Create a real pending booking in DB only when authenticated as farmer/admin."""
    if not current_user:
        return False, t_msg(lang, "booking_login_required")
    if current_user.role not in ("farmer", "admin"):
        return False, "Only Farmer accounts can submit equipment booking requests."

    ok, reason = check_equipment_date_availability(db, equipment_id, start_date, end_date)
    eq = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    eq_name = localize_name(eq, lang) if eq else f"Equipment #{equipment_id}"
    if not ok or not eq:
        return False, t_msg(lang, "booking_unavailable", name=eq_name, start=start_date, end=end_date)

    total_days = max(1, (end_date - start_date).days + 1)
    total_cost = round(float(eq.rental_price_per_day) * total_days, 2)

    booking = Booking(
        equipment_id=eq.id,
        farmer_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
        total_days=total_days,
        daily_rate=float(eq.rental_price_per_day),
        total_cost=total_cost,
        booking_type="service" if eq.service_based else "rental",
        status="pending",
        notes="Submitted via AgriRent Farmer Assistant",
    )
    db.add(booking)
    db.flush()
    db.add(
        BookingStatusHistory(
            booking_id=booking.id,
            previous_status=None,
            new_status="pending",
            changed_by_user_id=current_user.id,
            note="Created via Farmer Assistant after user confirmation",
        )
    )
    db.commit()
    db.refresh(booking)

    return True, t_msg(
        lang,
        "booking_submitted",
        booking_id=booking.id,
        name=eq_name,
        start=start_date,
        end=end_date,
        status=booking.status,
    )
