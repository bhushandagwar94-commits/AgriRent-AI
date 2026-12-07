"""Ratings and reviews API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_role
from app.database.session import get_db
from app.models.models import Booking, Equipment, Review, User
from app.schemas.schemas import ReviewCreate, ReviewOut
from app.services.serializers import serialize_review

router = APIRouter(tags=["Reviews"])


@router.post("/api/reviews", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(
    payload: ReviewCreate,
    current_user: User = Depends(require_role("farmer")),
    db: Session = Depends(get_db),
):
    """Allow a farmer to review equipment after a completed booking."""
    booking = (
        db.query(Booking)
        .options(joinedload(Booking.review))
        .filter(Booking.id == payload.booking_id)
        .first()
    )
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")
    if booking.farmer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only review bookings you made.",
        )
    if booking.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You can only submit a review after the booking is marked completed.",
        )
    if booking.review is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A review has already been submitted for this booking.",
        )

    review = Review(
        booking_id=booking.id,
        equipment_id=booking.equipment_id,
        farmer_id=current_user.id,
        rating=payload.rating,
        comment=payload.comment.strip(),
        is_visible=True,
    )
    db.add(review)
    db.commit()

    created = (
        db.query(Review)
        .options(joinedload(Review.equipment), joinedload(Review.farmer))
        .filter(Review.id == review.id)
        .first()
    )
    return serialize_review(created)


@router.get("/api/equipment/{equipment_id}/reviews", response_model=list[ReviewOut])
def get_equipment_reviews(equipment_id: int, db: Session = Depends(get_db)):
    """Return all visible reviews for a specific equipment listing."""
    reviews = (
        db.query(Review)
        .options(joinedload(Review.equipment), joinedload(Review.farmer))
        .filter(Review.equipment_id == equipment_id, Review.is_visible.is_(True))
        .order_by(Review.created_at.desc())
        .all()
    )
    return [serialize_review(r) for r in reviews]


@router.get("/api/reviews/owner", response_model=list[ReviewOut])
def get_owner_reviews(
    current_user: User = Depends(require_role("owner")),
    db: Session = Depends(get_db),
):
    """Return all visible reviews for equipment owned by the logged-in owner."""
    reviews = (
        db.query(Review)
        .join(Review.equipment)
        .options(joinedload(Review.equipment), joinedload(Review.farmer))
        .filter(Equipment.owner_id == current_user.id, Review.is_visible.is_(True))
        .order_by(Review.created_at.desc())
        .all()
    )
    return [serialize_review(r) for r in reviews]

