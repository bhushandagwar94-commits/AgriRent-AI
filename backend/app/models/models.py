"""SQLAlchemy ORM models for AgriRent AI."""

from datetime import datetime, date, timezone
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False, index=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # farmer, owner, admin
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    farmer_profile: Mapped["FarmerProfile | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    owner_profile: Mapped["OwnerProfile | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    equipment_listings: Mapped[list["Equipment"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="farmer", cascade="all, delete-orphan"
    )
    reviews: Mapped[list["Review"]] = relationship(
        back_populates="farmer", cascade="all, delete-orphan"
    )


class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    village: Mapped[str | None] = mapped_column(String(100), nullable=True)
    taluka: Mapped[str | None] = mapped_column(String(100), nullable=True)
    district: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    pin_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    farm_size_acres: Mapped[float | None] = mapped_column(Float, nullable=True)
    primary_crops: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="farmer_profile")


class OwnerProfile(Base):
    __tablename__ = "owner_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    business_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    is_chc: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    village: Mapped[str | None] = mapped_column(String(100), nullable=True)
    taluka: Mapped[str | None] = mapped_column(String(100), nullable=True)
    district: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    pin_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="owner_profile")


class Equipment(Base):
    __tablename__ = "equipment"
    __table_args__ = (
        CheckConstraint("rental_price_per_day > 0", name="ck_equipment_price_positive"),
        CheckConstraint("max_land_capacity > 0", name="ck_equipment_capacity_positive"),
        Index("ix_equipment_location", "district", "state"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    owner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    name_hi: Mapped[str | None] = mapped_column(String(200), nullable=True)
    name_mr: Mapped[str | None] = mapped_column(String(200), nullable=True)
    category_group: Mapped[str] = mapped_column(String(80), default="Land Preparation", nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    subcategory: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    brand_model: Mapped[str | None] = mapped_column(String(150), nullable=True)
    condition: Mapped[str] = mapped_column(String(50), default="Good", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    description_hi: Mapped[str | None] = mapped_column(Text, nullable=True)
    description_mr: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    rental_price_per_day: Mapped[float] = mapped_column(Float, nullable=False)
    pricing_unit: Mapped[str] = mapped_column(String(30), default="per_day", nullable=False, index=True)
    security_deposit: Mapped[float | None] = mapped_column(Float, nullable=True)
    operator_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    service_based: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    min_land_size: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    max_land_capacity: Mapped[float] = mapped_column(Float, nullable=False)
    capacity_unit: Mapped[str] = mapped_column(String(40), default="acres/day", nullable=False)
    horsepower: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tank_capacity_litres: Mapped[int | None] = mapped_column(Integer, nullable=True)
    village: Mapped[str] = mapped_column(String(100), nullable=False)
    taluka: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    pin_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    listing_status: Mapped[str] = mapped_column(String(30), default="unverified_owner", nullable=False, index=True)
    catalog_item_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    owner: Mapped["User"] = relationship(back_populates="equipment_listings")
    crop_compatibilities: Mapped[list["EquipmentCropCompatibility"]] = relationship(
        back_populates="equipment", cascade="all, delete-orphan"
    )
    activity_compatibilities: Mapped[list["EquipmentActivityCompatibility"]] = relationship(
        back_populates="equipment", cascade="all, delete-orphan"
    )
    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="equipment", cascade="all, delete-orphan"
    )
    reviews: Mapped[list["Review"]] = relationship(
        back_populates="equipment", cascade="all, delete-orphan"
    )
    images: Mapped[list["EquipmentImage"]] = relationship(
        back_populates="equipment",
        cascade="all, delete-orphan",
        order_by="EquipmentImage.sort_order",
    )


class EquipmentImage(Base):
    __tablename__ = "equipment_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    equipment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True
    )
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    equipment: Mapped["Equipment"] = relationship(back_populates="images")


class EquipmentCropCompatibility(Base):
    __tablename__ = "equipment_crop_compatibility"
    __table_args__ = (
        UniqueConstraint("equipment_id", "crop_name", name="uq_equipment_crop"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    equipment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True
    )
    crop_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)

    equipment: Mapped["Equipment"] = relationship(back_populates="crop_compatibilities")


class EquipmentActivityCompatibility(Base):
    __tablename__ = "equipment_activity_compatibility"
    __table_args__ = (
        UniqueConstraint("equipment_id", "activity_name", name="uq_equipment_activity"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    equipment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True
    )
    activity_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)

    equipment: Mapped["Equipment"] = relationship(back_populates="activity_compatibilities")


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="ck_booking_dates"),
        CheckConstraint("total_days >= 1", name="ck_booking_days_positive"),
        CheckConstraint("total_cost >= 0", name="ck_booking_cost_nonneg"),
        Index("ix_bookings_equipment_dates", "equipment_id", "start_date", "end_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    equipment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True
    )
    farmer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_days: Mapped[int] = mapped_column(Integer, nullable=False)
    daily_rate: Mapped[float] = mapped_column(Float, nullable=False)
    total_cost: Mapped[float] = mapped_column(Float, nullable=False)
    with_operator: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    booking_type: Mapped[str] = mapped_column(String(30), default="rental", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_response_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    equipment: Mapped["Equipment"] = relationship(back_populates="bookings")
    farmer: Mapped["User"] = relationship(back_populates="bookings")
    review: Mapped["Review | None"] = relationship(
        back_populates="booking", uselist=False, cascade="all, delete-orphan"
    )


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_review_rating_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    booking_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    equipment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True
    )
    farmer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    booking: Mapped["Booking"] = relationship(back_populates="review")
    equipment: Mapped["Equipment"] = relationship(back_populates="reviews")
    farmer: Mapped["User"] = relationship(back_populates="reviews")


class SavedEquipment(Base):
    __tablename__ = "saved_equipment"
    __table_args__ = (
        UniqueConstraint("farmer_id", "equipment_id", name="uq_farmer_saved_equipment"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    farmer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    equipment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class EquipmentCategory(Base):
    __tablename__ = "equipment_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    name_hi: Mapped[str] = mapped_column(String(150), nullable=False)
    name_mr: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    subcategories: Mapped[list["EquipmentSubcategory"]] = relationship(
        back_populates="category", cascade="all, delete-orphan"
    )


class EquipmentSubcategory(Base):
    __tablename__ = "equipment_subcategories"
    __table_args__ = (
        UniqueConstraint("category_id", "name", name="uq_cat_subcat"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment_categories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    name_hi: Mapped[str] = mapped_column(String(150), nullable=False)
    name_mr: Mapped[str] = mapped_column(String(150), nullable=False)

    category: Mapped["EquipmentCategory"] = relationship(back_populates="subcategories")


class EquipmentCatalogItem(Base):
    __tablename__ = "equipment_catalog"
    __table_args__ = (
        UniqueConstraint("name", "brand", "model_variant", name="uq_catalog_name_brand_variant"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment_categories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subcategory_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment_subcategories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    name_hi: Mapped[str] = mapped_column(String(220), nullable=False)
    name_mr: Mapped[str] = mapped_column(String(220), nullable=False)
    product_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    brand: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    model_variant: Mapped[str] = mapped_column(String(120), nullable=False)
    power_rating: Mapped[str | None] = mapped_column(String(80), nullable=True)
    hp_numeric: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    engine_type: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    fuel_type: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)
    capacity: Mapped[str | None] = mapped_column(String(100), nullable=True)
    size_spec: Mapped[str | None] = mapped_column(String(100), nullable=True)
    specs_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    farming_purpose: Mapped[str] = mapped_column(Text, nullable=False)
    supported_crops: Mapped[str] = mapped_column(String(500), nullable=False)
    suitable_activities: Mapped[str] = mapped_column(String(300), nullable=False)
    search_synonyms: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_attribution: Mapped[str | None] = mapped_column(String(255), nullable=True)
    reference_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reference_price_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    stock_status: Mapped[str] = mapped_column(String(40), default="available_reference", nullable=False)
    verification_status: Mapped[str] = mapped_column(String(40), default="verified_reference", nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_reviewed_at: Mapped[str | None] = mapped_column(String(30), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    category: Mapped["EquipmentCategory"] = relationship()
    subcategory: Mapped["EquipmentSubcategory"] = relationship()
    image_mappings: Mapped[list["EquipmentImageMap"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )


class EquipmentImageMap(Base):
    __tablename__ = "equipment_images_map"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment_catalog.id", ondelete="CASCADE"), nullable=False, index=True
    )
    image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    image_source: Mapped[str | None] = mapped_column(String(255), nullable=True)
    image_license: Mapped[str | None] = mapped_column(String(120), nullable=True)
    image_type: Mapped[str] = mapped_column(String(40), default="category_fallback", nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    alt_en: Mapped[str | None] = mapped_column(String(255), nullable=True)
    alt_hi: Mapped[str | None] = mapped_column(String(255), nullable=True)
    alt_mr: Mapped[str | None] = mapped_column(String(255), nullable=True)

    product: Mapped["EquipmentCatalogItem"] = relationship(back_populates="image_mappings")


# ============================================================================
# Extended Normalized Models (Supabase PostgreSQL + SQLite Compatible)
# ============================================================================

class AdminProfile(Base):
    __tablename__ = "admin_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    department: Mapped[str] = mapped_column(String(120), default="Platform Operations", nullable=False)
    designation: Mapped[str] = mapped_column(String(120), default="Catalogue & Marketplace Admin", nullable=False)
    can_manage_catalog: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    can_manage_users: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class State(Base):
    __tablename__ = "states"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    is_union_territory: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class District(Base):
    __tablename__ = "districts"
    __table_args__ = (UniqueConstraint("state_id", "name", name="uq_state_district"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    state_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("states.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class Taluka(Base):
    __tablename__ = "talukas"
    __table_args__ = (UniqueConstraint("district_id", "name", name="uq_district_taluka"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    district_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("districts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class Village(Base):
    __tablename__ = "villages"
    __table_args__ = (UniqueConstraint("taluka_id", "name", name="uq_taluka_village"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    taluka_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("talukas.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    pin_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class Location(Base):
    __tablename__ = "locations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    state_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("states.id", ondelete="CASCADE"), nullable=False, index=True
    )
    district_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    taluka_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("talukas.id", ondelete="SET NULL"), nullable=True
    )
    village_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("villages.id", ondelete="SET NULL"), nullable=True
    )
    pin_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class EquipmentSource(Base):
    __tablename__ = "equipment_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(60), default="manufacturer_doc", nullable=False)
    reference_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class EquipmentMaster(Base):
    __tablename__ = "equipment_master"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    standard_code: Mapped[str | None] = mapped_column(String(60), unique=True, nullable=True)
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment_categories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subcategory_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment_subcategories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("equipment_sources.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    name_hi: Mapped[str] = mapped_column(String(220), nullable=False)
    name_mr: Mapped[str] = mapped_column(String(220), nullable=False)
    product_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    farming_purpose: Mapped[str] = mapped_column(Text, nullable=False)
    applicable_activities: Mapped[str] = mapped_column(Text, nullable=False)
    relevant_crops: Mapped[str] = mapped_column(Text, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(40), default="unverified", nullable=False)
    last_reviewed_at: Mapped[str | None] = mapped_column(String(30), nullable=True)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    import_batch_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class EquipmentVariant(Base):
    __tablename__ = "equipment_variants"
    __table_args__ = (
        UniqueConstraint("master_id", "brand", "model_variant", name="uq_master_brand_variant"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    master_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment_master.id", ondelete="CASCADE"), nullable=False, index=True
    )
    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    model_variant: Mapped[str] = mapped_column(String(120), nullable=False)
    power_rating: Mapped[str | None] = mapped_column(String(80), nullable=True)
    hp_numeric: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    engine_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    fuel_type: Mapped[str | None] = mapped_column(String(60), nullable=True)
    capacity: Mapped[str | None] = mapped_column(String(100), nullable=True)
    size_spec: Mapped[str | None] = mapped_column(String(100), nullable=True)
    reference_price_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    stock_status: Mapped[str] = mapped_column(String(40), default="available_reference", nullable=False)
    verification_status: Mapped[str] = mapped_column(String(40), default="unverified", nullable=False)
    last_reviewed_at: Mapped[str | None] = mapped_column(String(30), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class EquipmentSpecification(Base):
    __tablename__ = "equipment_specifications"
    __table_args__ = (UniqueConstraint("variant_id", "spec_key", name="uq_variant_spec_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    variant_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment_variants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    spec_key: Mapped[str] = mapped_column(String(100), nullable=False)
    spec_value: Mapped[str] = mapped_column(String(255), nullable=False)
    spec_unit: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class EquipmentAlias(Base):
    __tablename__ = "equipment_aliases"
    __table_args__ = (UniqueConstraint("master_id", "alias_text", "language", name="uq_master_alias_lang"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    master_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment_master.id", ondelete="CASCADE"), nullable=False, index=True
    )
    alias_text: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)


class ListingAvailability(Base):
    __tablename__ = "listing_availability"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    listing_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True
    )
    available_from: Mapped[date] = mapped_column(Date, nullable=False)
    available_to: Mapped[date] = mapped_column(Date, nullable=False)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class RentalPrice(Base):
    __tablename__ = "rental_prices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    listing_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True
    )
    pricing_unit: Mapped[str] = mapped_column(String(30), default="per_day", nullable=False)
    amount_inr: Mapped[float] = mapped_column(Float, nullable=False)
    includes_operator: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    includes_fuel: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class BookingStatusHistory(Base):
    __tablename__ = "booking_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    booking_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    previous_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    new_status: Mapped[str] = mapped_column(String(20), nullable=False)
    changed_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class FarmerPreference(Base):
    __tablename__ = "farmer_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    farmer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    preferred_crops: Mapped[str | None] = mapped_column(String(255), nullable=True)
    preferred_activities: Mapped[str | None] = mapped_column(String(255), nullable=True)
    soil_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    land_size_acres: Mapped[float | None] = mapped_column(Float, nullable=True)
    budget_per_day: Mapped[float | None] = mapped_column(Float, nullable=True)
    preferred_district: Mapped[str | None] = mapped_column(String(100), nullable=True)
    preferred_state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    version_tag: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    algorithm_name: Mapped[str] = mapped_column(String(120), nullable=False)
    features_json: Mapped[str] = mapped_column(Text, nullable=False)
    hyperparameters_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class RecommendationHistory(Base):
    __tablename__ = "recommendation_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    farmer_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    model_version_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("model_versions.id", ondelete="SET NULL"), nullable=True
    )
    crop_type: Mapped[str] = mapped_column(String(80), nullable=False)
    farming_activity: Mapped[str] = mapped_column(String(80), nullable=False)
    soil_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    land_size_acres: Mapped[float] = mapped_column(Float, nullable=False)
    max_daily_budget: Mapped[float] = mapped_column(Float, nullable=False)
    rental_days: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    district: Mapped[str | None] = mapped_column(String(100), nullable=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    total_evaluated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_eligible: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    recommended_ids_json: Mapped[str] = mapped_column(Text, nullable=False)
    request_payload_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class RecommendationFeedback(Base):
    __tablename__ = "recommendation_feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    recommendation_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("recommendation_history.id", ondelete="CASCADE"), nullable=True, index=True
    )
    farmer_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    equipment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True
    )
    feedback_type: Mapped[str] = mapped_column(String(30), nullable=False)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class EquipmentInteraction(Base):
    __tablename__ = "equipment_interactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    equipment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True
    )
    interaction_type: Mapped[str] = mapped_column(String(40), nullable=False)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class ModelEvaluationResult(Base):
    __tablename__ = "model_evaluation_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    model_version_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_name: Mapped[str] = mapped_column(String(150), nullable=False)
    dataset_type: Mapped[str] = mapped_column(String(40), nullable=False)
    sample_size: Mapped[int] = mapped_column(Integer, nullable=False)
    k_value: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    precision_at_k: Mapped[float | None] = mapped_column(Float, nullable=True)
    recall_at_k: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


