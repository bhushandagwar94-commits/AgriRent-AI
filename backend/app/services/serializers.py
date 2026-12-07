"""Shared ORM-to-schema serialization helpers."""

from sqlalchemy.orm import Session

from app.models.models import Booking, Equipment, Review
from app.schemas.schemas import BookingOut, EquipmentOut, OwnerSummaryOut, ReviewOut


def serialize_equipment(item: Equipment, db: Session) -> EquipmentOut:
    """Convert an Equipment ORM object into EquipmentOut with ratings and owner info."""
    visible_reviews = [r for r in item.reviews if r.is_visible]
    review_count = len(visible_reviews)
    avg_rating = (
        round(sum(r.rating for r in visible_reviews) / review_count, 2)
        if review_count > 0
        else None
    )

    owner_summary = None
    if item.owner:
        owner_summary = OwnerSummaryOut(
            id=item.owner.id,
            full_name=item.owner.full_name,
            phone=item.owner.phone,
            business_name=item.owner.owner_profile.business_name
            if item.owner.owner_profile
            else None,
            is_chc=item.owner.owner_profile.is_chc
            if item.owner.owner_profile
            else False,
        )

    return EquipmentOut(
        id=item.id,
        owner_id=item.owner_id,
        owner=owner_summary,
        name=item.name,
        name_hi=item.name_hi,
        name_mr=item.name_mr,
        category_group=item.category_group or "Land Preparation",
        category=item.category,
        subcategory=item.subcategory,
        brand_model=item.brand_model,
        condition=item.condition or "Good",
        description=item.description,
        description_hi=item.description_hi,
        description_mr=item.description_mr,
        image_url=item.image_url,
        gallery_images=[img.image_url for img in item.images] if item.images else [],
        rental_price_per_day=item.rental_price_per_day,
        pricing_unit=item.pricing_unit or "per_day",
        security_deposit=item.security_deposit,
        operator_available=bool(item.operator_available),
        service_based=bool(item.service_based),
        min_land_size=item.min_land_size,
        max_land_capacity=item.max_land_capacity,
        capacity_unit=item.capacity_unit or "acres/day",
        horsepower=item.horsepower,
        tank_capacity_litres=item.tank_capacity_litres,
        village=item.village,
        taluka=item.taluka,
        district=item.district,
        state=item.state,
        pin_code=item.pin_code,
        latitude=item.latitude,
        longitude=item.longitude,
        is_available=item.is_available,
        is_active=item.is_active,
        is_demo=item.is_demo,
        supported_crops=[c.crop_name for c in item.crop_compatibilities],
        supported_activities=[a.activity_name for a in item.activity_compatibilities],
        average_rating=avg_rating,
        review_count=review_count,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def serialize_booking(booking: Booking) -> BookingOut:
    """Convert a Booking ORM object into BookingOut."""
    eq = booking.equipment
    farmer = booking.farmer
    owner = eq.owner if eq else None
    return BookingOut(
        id=booking.id,
        equipment_id=booking.equipment_id,
        equipment_name=eq.name if eq else "Unknown Equipment",
        equipment_category=eq.category if eq else "",
        equipment_image_url=eq.image_url if eq else None,
        equipment_location=f"{eq.village}, {eq.district}, {eq.state}" if eq else "",
        farmer_id=booking.farmer_id,
        farmer_name=farmer.full_name if farmer else "Unknown Farmer",
        farmer_phone=farmer.phone if farmer else None,
        owner_id=eq.owner_id if eq else 0,
        owner_name=owner.full_name if owner else "Unknown Owner",
        start_date=booking.start_date,
        end_date=booking.end_date,
        total_days=booking.total_days,
        daily_rate=booking.daily_rate,
        total_cost=booking.total_cost,
        with_operator=bool(booking.with_operator),
        booking_type=booking.booking_type or "rental",
        status=booking.status,
        notes=booking.notes,
        owner_response_note=booking.owner_response_note,
        has_review=booking.review is not None,
        created_at=booking.created_at,
        updated_at=booking.updated_at,
    )


def serialize_review(review: Review) -> ReviewOut:
    """Convert a Review ORM object into ReviewOut."""
    return ReviewOut(
        id=review.id,
        booking_id=review.booking_id,
        equipment_id=review.equipment_id,
        equipment_name=review.equipment.name if review.equipment else "Unknown Equipment",
        farmer_id=review.farmer_id,
        farmer_name=review.farmer.full_name if review.farmer else "Unknown Farmer",
        rating=review.rating,
        comment=review.comment,
        is_visible=review.is_visible,
        created_at=review.created_at,
    )

