"""Pydantic request and response schemas for AgriRent AI."""

from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# --- Auth & User Schemas ---

class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=20)
    password: str = Field(..., min_length=6, max_length=128)
    role: Literal["farmer", "owner"]
    village: Optional[str] = Field(None, max_length=100)
    taluka: Optional[str] = Field(None, max_length=100)
    district: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    pin_code: Optional[str] = Field(None, max_length=10)
    farm_size_acres: Optional[float] = Field(None, gt=0)
    primary_crops: Optional[str] = Field(None, max_length=255)
    business_name: Optional[str] = Field(None, max_length=150)
    is_chc: Optional[bool] = False
    address: Optional[str] = Field(None, max_length=255)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class FarmerProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    village: Optional[str] = None
    taluka: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    pin_code: Optional[str] = None
    farm_size_acres: Optional[float] = None
    primary_crops: Optional[str] = None


class OwnerProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    business_name: Optional[str] = None
    is_chc: bool = False
    village: Optional[str] = None
    taluka: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    pin_code: Optional[str] = None
    address: Optional[str] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    email: str
    phone: Optional[str] = None
    role: str
    is_active: bool
    created_at: datetime
    farmer_profile: Optional[FarmerProfileOut] = None
    owner_profile: Optional[OwnerProfileOut] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    phone: Optional[str] = Field(None, max_length=20)
    village: Optional[str] = Field(None, max_length=100)
    taluka: Optional[str] = Field(None, max_length=100)
    district: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    pin_code: Optional[str] = Field(None, max_length=10)
    farm_size_acres: Optional[float] = Field(None, gt=0)
    primary_crops: Optional[str] = Field(None, max_length=255)
    business_name: Optional[str] = Field(None, max_length=150)
    is_chc: Optional[bool] = None
    address: Optional[str] = Field(None, max_length=255)


# --- Equipment Schemas ---

class EquipmentBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    category_group: Optional[str] = Field(None, max_length=80)
    category: str = Field(..., min_length=2, max_length=80)
    subcategory: Optional[str] = Field(None, max_length=100)
    brand_model: Optional[str] = Field(None, max_length=150)
    condition: str = Field("Good", max_length=50)
    description: str = Field(..., min_length=10)
    image_url: Optional[str] = Field(None, max_length=500)
    gallery_images: list[str] = Field(default_factory=list)
    rental_price_per_day: float = Field(..., gt=0)
    pricing_unit: Literal["per_hour", "per_day", "per_week", "per_month", "per_service"] = "per_day"
    security_deposit: Optional[float] = Field(None, ge=0)
    operator_available: bool = False
    service_based: bool = False
    min_land_size: float = Field(0.5, ge=0.1)
    max_land_capacity: float = Field(..., gt=0)
    capacity_unit: str = Field("acres/day", max_length=40)
    horsepower: Optional[int] = Field(None, gt=0)
    tank_capacity_litres: Optional[int] = Field(None, gt=0)
    village: str = Field(..., min_length=2, max_length=100)
    taluka: Optional[str] = Field(None, max_length=100)
    district: str = Field(..., min_length=2, max_length=100)
    state: str = Field(..., min_length=2, max_length=100)
    pin_code: Optional[str] = Field(None, max_length=10)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_available: bool = True
    supported_crops: list[str] = Field(..., min_length=1)
    supported_activities: list[str] = Field(..., min_length=1)

    @field_validator("max_land_capacity")
    @classmethod
    def check_capacity(cls, v: float, info) -> float:
        min_size = info.data.get("min_land_size", 0.5)
        if v < min_size:
            raise ValueError("max_land_capacity must be >= min_land_size")
        return v


class EquipmentCreate(EquipmentBase):
    pass


class EquipmentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=150)
    category_group: Optional[str] = Field(None, max_length=80)
    category: Optional[str] = Field(None, min_length=2, max_length=80)
    subcategory: Optional[str] = Field(None, max_length=100)
    brand_model: Optional[str] = Field(None, max_length=150)
    condition: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = Field(None, min_length=10)
    image_url: Optional[str] = Field(None, max_length=500)
    gallery_images: Optional[list[str]] = None
    rental_price_per_day: Optional[float] = Field(None, gt=0)
    pricing_unit: Optional[Literal["per_hour", "per_day", "per_week", "per_month", "per_service"]] = None
    security_deposit: Optional[float] = Field(None, ge=0)
    operator_available: Optional[bool] = None
    service_based: Optional[bool] = None
    min_land_size: Optional[float] = Field(None, ge=0.1)
    max_land_capacity: Optional[float] = Field(None, gt=0)
    capacity_unit: Optional[str] = Field(None, max_length=40)
    horsepower: Optional[int] = Field(None, gt=0)
    tank_capacity_litres: Optional[int] = Field(None, gt=0)
    village: Optional[str] = Field(None, min_length=2, max_length=100)
    taluka: Optional[str] = Field(None, max_length=100)
    district: Optional[str] = Field(None, min_length=2, max_length=100)
    state: Optional[str] = Field(None, min_length=2, max_length=100)
    pin_code: Optional[str] = Field(None, max_length=10)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_available: Optional[bool] = None
    supported_crops: Optional[list[str]] = None
    supported_activities: Optional[list[str]] = None


class OwnerSummaryOut(BaseModel):
    id: int
    full_name: str
    phone: Optional[str] = None
    business_name: Optional[str] = None
    is_chc: bool = False


class EquipmentOut(BaseModel):
    id: int
    owner_id: int
    owner: Optional[OwnerSummaryOut] = None
    name: str
    name_hi: Optional[str] = None
    name_mr: Optional[str] = None
    category_group: str
    category: str
    subcategory: Optional[str] = None
    brand_model: Optional[str] = None
    condition: str = "Good"
    description: str
    description_hi: Optional[str] = None
    description_mr: Optional[str] = None
    image_url: Optional[str] = None
    gallery_images: list[str] = Field(default_factory=list)
    rental_price_per_day: float
    pricing_unit: str = "per_day"
    security_deposit: Optional[float] = None
    operator_available: bool = False
    service_based: bool = False
    min_land_size: float
    max_land_capacity: float
    capacity_unit: str = "acres/day"
    horsepower: Optional[int] = None
    tank_capacity_litres: Optional[int] = None
    village: str
    taluka: Optional[str] = None
    district: str
    state: str
    pin_code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_available: bool
    is_active: bool
    is_demo: bool
    supported_crops: list[str]
    supported_activities: list[str]
    average_rating: Optional[float] = None
    review_count: int = 0
    created_at: datetime
    updated_at: datetime


class EquipmentListResponse(BaseModel):
    items: list[EquipmentOut]
    total: int
    page: int
    page_size: int
    total_pages: int


# --- Recommendation Schemas ---

class RecommendationRequest(BaseModel):
    crop_type: str = Field(..., min_length=2, max_length=80)
    land_size_acres: float = Field(..., gt=0, le=1000)
    land_unit: Literal["acres", "hectares"] = "acres"
    farming_activity: str = Field(..., min_length=2, max_length=80)
    max_daily_budget: float = Field(..., gt=0)
    equipment_category: Optional[str] = Field(None, max_length=80)
    soil_type: Optional[str] = Field(None, max_length=80)
    rental_days: int = Field(1, ge=1, le=365)
    min_hp: Optional[float] = Field(None, ge=0)
    strict_location: bool = False
    village: Optional[str] = Field(None, max_length=100)
    district: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    lang: Literal["en", "hi", "mr"] = "en"

    @field_validator("end_date")
    @classmethod
    def check_dates(cls, v: Optional[date], info) -> Optional[date]:
        start = info.data.get("start_date")
        if v is not None and start is not None and v < start:
            raise ValueError("end_date must be on or after start_date")
        return v


class RecommendedEquipmentOut(BaseModel):
    equipment: EquipmentOut
    match_score: float
    reasons: list[str]
    estimated_days_needed: int


class RecommendationResponse(BaseModel):
    recommendation_id: Optional[int] = None
    model_version: str = "v2.0-hybrid-cosine"
    total_evaluated: int
    total_eligible: int
    recommendations: list[RecommendedEquipmentOut]
    message: str


class RecommendationFeedbackCreate(BaseModel):
    recommendation_id: Optional[int] = None
    equipment_id: int
    feedback_type: Literal["helpful", "not_helpful", "booked", "saved", "clicked"]
    rating: Optional[int] = Field(None, ge=1, le=5)
    comment: Optional[str] = Field(None, max_length=500)


class EquipmentInteractionCreate(BaseModel):
    equipment_id: int
    interaction_type: Literal["view", "click", "save", "recommend_impression", "booking_request"]
    metadata_json: Optional[str] = None


# --- Booking Schemas ---

class BookingCreate(BaseModel):
    equipment_id: int
    start_date: date
    end_date: date
    with_operator: bool = False
    booking_type: Literal["rental", "service"] = "rental"
    notes: Optional[str] = Field(None, max_length=1000)

    @field_validator("end_date")
    @classmethod
    def validate_dates(cls, v: date, info) -> date:
        start = info.data.get("start_date")
        if start and v < start:
            raise ValueError("end_date must be on or after start_date")
        return v


class BookingStatusUpdate(BaseModel):
    status: Literal["approved", "rejected", "completed"]
    owner_response_note: Optional[str] = Field(None, max_length=500)


class BookingOut(BaseModel):
    id: int
    equipment_id: int
    equipment_name: str
    equipment_category: str
    equipment_image_url: Optional[str] = None
    equipment_location: str
    farmer_id: int
    farmer_name: str
    farmer_phone: Optional[str] = None
    owner_id: int
    owner_name: str
    start_date: date
    end_date: date
    total_days: int
    daily_rate: float
    total_cost: float
    with_operator: bool = False
    booking_type: str = "rental"
    status: str
    notes: Optional[str] = None
    owner_response_note: Optional[str] = None
    has_review: bool = False
    created_at: datetime
    updated_at: datetime


# --- Review Schemas ---

class ReviewCreate(BaseModel):
    booking_id: int
    rating: int = Field(..., ge=1, le=5)
    comment: str = Field(..., min_length=5, max_length=1000)


class ReviewOut(BaseModel):
    id: int
    booking_id: int
    equipment_id: int
    equipment_name: str
    farmer_id: int
    farmer_name: str
    rating: int
    comment: str
    is_visible: bool
    created_at: datetime


# --- Admin Schemas ---

class DistributionCount(BaseModel):
    label: str
    count: int


class AdminDashboardStats(BaseModel):
    total_farmers: int
    total_owners: int
    total_equipment: int
    active_equipment: int
    total_bookings: int
    pending_bookings: int
    approved_bookings: int
    rejected_bookings: int
    completed_bookings: int
    active_rentals: int
    total_reviews: int
    state_distribution: list[DistributionCount] = []
    district_distribution: list[DistributionCount] = []
    category_distribution: list[DistributionCount] = []


class AdminUserStatusUpdate(BaseModel):
    is_active: bool


class AdminEquipmentStatusUpdate(BaseModel):
    is_active: bool


class AdminReviewVisibilityUpdate(BaseModel):
    is_visible: bool

