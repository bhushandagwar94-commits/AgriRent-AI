"""Authentication and user profile API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models.models import FarmerProfile, OwnerProfile, User
from app.schemas.schemas import (
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new Farmer or Equipment Owner account and return a JWT token."""
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email.lower().strip(),
        phone=payload.phone.strip() if payload.phone else None,
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.flush()

    if payload.role == "farmer":
        db.add(
            FarmerProfile(
                user_id=user.id,
                village=payload.village,
                taluka=payload.taluka,
                district=payload.district,
                state=payload.state,
                pin_code=payload.pin_code,
                farm_size_acres=payload.farm_size_acres,
                primary_crops=payload.primary_crops,
            )
        )
    elif payload.role == "owner":
        db.add(
            OwnerProfile(
                user_id=user.id,
                business_name=payload.business_name,
                is_chc=bool(payload.is_chc),
                village=payload.village,
                taluka=payload.taluka,
                district=payload.district,
                state=payload.state,
                pin_code=payload.pin_code,
                address=payload.address,
            )
        )

    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.id, role=user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate a user with email and password and issue a JWT token."""
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated by an administrator.",
        )

    token = create_access_token(subject=user.id, role=user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    """Return the currently authenticated user's profile."""
    return UserOut.model_validate(current_user)


@router.put("/me", response_model=UserOut)
def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the authenticated user's profile details."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip() or None

    if current_user.role == "farmer":
        profile = current_user.farmer_profile
        if not profile:
            profile = FarmerProfile(user_id=current_user.id)
            db.add(profile)
        for field in ("village", "taluka", "district", "state", "pin_code", "farm_size_acres", "primary_crops"):
            val = getattr(payload, field)
            if val is not None:
                setattr(profile, field, val)
    elif current_user.role == "owner":
        profile = current_user.owner_profile
        if not profile:
            profile = OwnerProfile(user_id=current_user.id)
            db.add(profile)
        for field in ("business_name", "is_chc", "village", "taluka", "district", "state", "pin_code", "address"):
            val = getattr(payload, field)
            if val is not None:
                setattr(profile, field, val)

    db.commit()
    db.refresh(current_user)
    return UserOut.model_validate(current_user)

