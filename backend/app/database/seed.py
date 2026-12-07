"""Database seeding utility for AgriRent AI India Edition demo accounts and synthetic dataset."""

import csv
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.india_regions import build_localized_equipment_text, infer_category_group
from app.core.security import hash_password
from app.models.models import (
    Equipment,
    EquipmentActivityCompatibility,
    EquipmentCropCompatibility,
    FarmerProfile,
    OwnerProfile,
    User,
)

CATEGORY_IMAGE_MAP = {
    "tractor": "/images/equipment/tractor.jpg",
    "mini tractor": "/images/equipment/tractor.jpg",
    "20-30 hp tractor": "/images/equipment/tractor.jpg",
    "30-40 hp tractor": "/images/equipment/tractor.jpg",
    "40-50 hp tractor": "/images/equipment/tractor.jpg",
    "50-60 hp tractor": "/images/equipment/tractor.jpg",
    "above 60 hp tractor": "/images/equipment/tractor.jpg",
    "tractor with rotavator": "/images/equipment/rotavator.jpg",
    "rotavator": "/images/equipment/rotavator.jpg",
    "cultivator": "/images/equipment/cultivator.jpg",
    "inter-cultivator": "/images/equipment/cultivator.jpg",
    "power weeder": "/images/equipment/cultivator.jpg",
    "brush cutter": "/images/equipment/power-tiller.jpg",
    "grass cutter": "/images/equipment/power-tiller.jpg",
    "seed drill": "/images/equipment/seed-drill.jpg",
    "zero-till seed drill": "/images/equipment/seed-drill.jpg",
    "multi-crop planter": "/images/equipment/seed-drill.jpg",
    "pneumatic planter": "/images/equipment/seed-drill.jpg",
    "paddy transplanter": "/images/equipment/seed-drill.jpg",
    "sugarcane planter": "/images/equipment/seed-drill.jpg",
    "vegetable transplanter": "/images/equipment/seed-drill.jpg",
    "manual seeder": "/images/equipment/seed-drill.jpg",
    "sprayer": "/images/equipment/sprayer.jpg",
    "hand sprayer": "/images/equipment/sprayer.jpg",
    "knapsack sprayer": "/images/equipment/sprayer.jpg",
    "power sprayer": "/images/equipment/sprayer.jpg",
    "mist blower": "/images/equipment/sprayer.jpg",
    "orchard sprayer": "/images/equipment/sprayer.jpg",
    "tractor-mounted sprayer": "/images/equipment/sprayer.jpg",
    "battery sprayer": "/images/equipment/sprayer.jpg",
    "boom sprayer": "/images/equipment/sprayer.jpg",
    "drone spraying service": "/images/equipment/sprayer.jpg",
    "fertilizer spreader": "/images/equipment/seed-drill.jpg",
    "power tiller": "/images/equipment/power-tiller.jpg",
    "mini tiller": "/images/equipment/power-tiller.jpg",
    "garden tiller": "/images/equipment/power-tiller.jpg",
    "combine harvester": "/images/equipment/harvester.jpg",
    "mini combine harvester": "/images/equipment/harvester.jpg",
    "reaper": "/images/equipment/harvester.jpg",
    "reaper binder": "/images/equipment/harvester.jpg",
    "straw reaper": "/images/equipment/harvester.jpg",
    "sugarcane harvester": "/images/equipment/harvester.jpg",
    "tea harvesting machine": "/images/equipment/harvester.jpg",
    "potato digger": "/images/equipment/plough.jpg",
    "groundnut digger": "/images/equipment/plough.jpg",
    "onion harvester": "/images/equipment/plough.jpg",
    "thresher": "/images/equipment/thresher.jpg",
    "paddy thresher": "/images/equipment/thresher.jpg",
    "wheat thresher": "/images/equipment/thresher.jpg",
    "maize sheller": "/images/equipment/thresher.jpg",
    "grain cleaner": "/images/equipment/thresher.jpg",
    "grading machine": "/images/equipment/thresher.jpg",
    "fruit grading machine": "/images/equipment/thresher.jpg",
    "rice mill": "/images/equipment/thresher.jpg",
    "dal milling machine": "/images/equipment/thresher.jpg",
    "flour mill": "/images/equipment/thresher.jpg",
    "oil extraction machine": "/images/equipment/thresher.jpg",
    "groundnut decorticator": "/images/equipment/thresher.jpg",
    "coffee pulper": "/images/equipment/thresher.jpg",
    "chaff cutter": "/images/equipment/thresher.jpg",
    "fodder cutter": "/images/equipment/thresher.jpg",
    "silage machine": "/images/equipment/thresher.jpg",
    "baler": "/images/equipment/thresher.jpg",
    "fodder baler": "/images/equipment/thresher.jpg",
    "agricultural shredder": "/images/equipment/thresher.jpg",
    "plough": "/images/equipment/plough.jpg",
    "mb plough": "/images/equipment/plough.jpg",
    "reversible plough": "/images/equipment/plough.jpg",
    "chisel plough": "/images/equipment/plough.jpg",
    "disc harrow": "/images/catalog/disc-harrow.jpg",
    "laser land leveller": "/images/catalog/laser-land-leveler.jpg",
    "laser land leveler": "/images/catalog/laser-land-leveler.jpg",
    "water tanker": "/images/catalog/water-tanker.jpg",
    "water bowser": "/images/catalog/water-tanker.jpg",
    "potato planter": "/images/catalog/potato-digger.jpg",
    "post hole digger": "/images/equipment/plough.jpg",
    "forage harvester": "/images/equipment/harvester.jpg",
    "ridger": "/images/equipment/plough.jpg",
    "tractor trolley": "/images/catalog/tractor-trailer.jpg",
    "mini agricultural trailer": "/images/catalog/tractor-trailer.jpg",
    "power cart": "/images/catalog/tractor-trailer.jpg",
    "agricultural loader": "/images/equipment/tractor.jpg",
    "paddy transplanter": "/images/catalog/rice-transplanter.jpg",
    "vegetable transplanter": "/images/catalog/rice-transplanter.jpg",
    "hand sprayer": "/images/catalog/knapsack-sprayer.jpg",
    "knapsack sprayer": "/images/catalog/knapsack-sprayer.jpg",
    "battery sprayer": "/images/catalog/knapsack-sprayer.jpg",
    "drone spraying service": "/images/catalog/agricultural-drone.jpg",
    "fertilizer spreader": "/images/catalog/fertilizer-spreader.jpg",
    "brush cutter": "/images/catalog/brush-cutter.jpg",
    "grass cutter": "/images/catalog/brush-cutter.jpg",
    "pruning tools": "/images/catalog/pruning-shears.jpg",
    "disc harrow": "/images/catalog/disc-harrow.jpg",
    "potato digger": "/images/catalog/potato-digger.jpg",
    "groundnut digger": "/images/catalog/potato-digger.jpg",
    "onion harvester": "/images/catalog/potato-digger.jpg",
    "chaff cutter": "/images/catalog/chaff-cutter.jpg",
    "fodder cutter": "/images/catalog/chaff-cutter.jpg",
    "silage machine": "/images/catalog/chaff-cutter.jpg",
    "baler": "/images/catalog/baler.jpg",
    "fodder baler": "/images/catalog/baler.jpg",
    "milking machine": "/images/catalog/milking-machine.jpg",
    "water pump": "/images/catalog/water-pump.jpg",
    "portable water pump": "/images/catalog/water-pump.jpg",
    "tractor-mounted water pump": "/images/catalog/water-pump.jpg",
    "diesel pump": "/images/catalog/water-pump.jpg",
    "electric pump": "/images/catalog/water-pump.jpg",
    "solar water pump": "/images/catalog/solar-pump.jpg",
    "submersible pump": "/images/catalog/submersible-pump.jpg",
    "sprinkler system": "/images/catalog/sprinkler.jpg",
    "mini sprinklers": "/images/catalog/sprinkler.jpg",
    "rain gun": "/images/catalog/sprinkler.jpg",
    "drip irrigation equipment": "/images/catalog/drip-irrigation.jpg",
    "fertigation equipment": "/images/catalog/drip-irrigation.jpg",
    "agricultural water hose": "/images/catalog/sprinkler.jpg",
    "soil testing device": None,
    "digital moisture meter": None,
    "tarpaulin": None,
    "agricultural weighing scale": None,
    "livestock weighing equipment": None,
}


def _seed_equipment_from_csv(db: Session, owner_users: list[User]) -> None:
    """Insert missing synthetic demo equipment rows from dataset/sample_equipment.csv."""
    csv_path = Path(__file__).resolve().parents[3] / "dataset" / "sample_equipment.csv"
    if not csv_path.exists() or not owner_users:
        return

    existing_names = {row[0] for row in db.query(Equipment.name).all()}

    with csv_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            name = row["name"].strip()
            if name in existing_names:
                continue

            owner = owner_users[idx % len(owner_users)]
            category = row["category"].strip()
            cat_group = infer_category_group(category)
            village = row["village"].strip()
            district = row["district"].strip()
            state = row["state"].strip()

            hp = 45 if "tractor" in category.lower() else (12 if "tiller" in category.lower() else None)
            tank = 400 if "sprayer" in category.lower() else None
            price_val = float(row["rental_price_per_day"])
            cap_val = float(row["max_land_capacity"])
            is_service = "drone" in category.lower() or "service" in category.lower()
            p_unit = "per_service" if is_service else "per_day"
            op_avail = is_service or ("tractor" in category.lower()) or ("combine" in category.lower())

            name_hi, name_mr, desc_hi, desc_mr = build_localized_equipment_text(
                name, category, district, state, price_val, cap_val, p_unit
            )

            eq = Equipment(
                owner_id=owner.id,
                name=name,
                name_hi=name_hi,
                name_mr=name_mr,
                category_group=cat_group,
                category=category,
                subcategory=category,
                condition="Good",
                description=row["description"].strip(),
                description_hi=desc_hi,
                description_mr=desc_mr,
                image_url=CATEGORY_IMAGE_MAP.get(category.lower(), "/images/equipment/tractor.jpg"),
                rental_price_per_day=price_val,
                pricing_unit=p_unit,
                operator_available=op_avail,
                service_based=is_service,
                min_land_size=float(row["min_land_size"]),
                max_land_capacity=cap_val,
                capacity_unit="acres/day",
                horsepower=hp,
                tank_capacity_litres=tank,
                village=village,
                taluka=village,
                district=district,
                state=state,
                is_available=row["is_available"].strip().lower() == "true",
                is_active=True,
                is_demo=True,
                listing_status="demo_seed",
            )
            db.add(eq)
            db.flush()

            for crop in row["supported_crops"].split("|"):
                c = crop.strip()
                if c:
                    db.add(EquipmentCropCompatibility(equipment_id=eq.id, crop_name=c))
            for act in row["supported_activities"].split("|"):
                a = act.strip()
                if a:
                    db.add(EquipmentActivityCompatibility(equipment_id=eq.id, activity_name=a))


def seed_initial_data(db: Session) -> None:
    """Seed demo users and synthetic India equipment listings."""
    if db.query(User).count() == 0:
        admin = User(
            full_name="AgriRent Demo Admin",
            email="admin@agrirent.in",
            phone="9000000001",
            password_hash=hash_password("Admin@123"),
            role="admin",
            is_active=True,
        )
        db.add(admin)

        farmer = User(
            full_name="Ramesh Patil (Demo Farmer)",
            email="farmer@agrirent.in",
            phone="9000000002",
            password_hash=hash_password("Farmer@123"),
            role="farmer",
            is_active=True,
        )
        db.add(farmer)
        db.flush()
        db.add(
            FarmerProfile(
                user_id=farmer.id,
                village="Seloo",
                taluka="Seloo",
                district="Wardha",
                state="Maharashtra",
                pin_code="442104",
                farm_size_acres=3.5,
                primary_crops="Cotton, Soybean",
            )
        )

        demo_owners_spec = [
            ("Vidarbha Custom Hiring Centre (Demo)", "owner1@agrirent.in", "9000000003", "Wardha", True),
            ("Nagpur Agro Rentals (Demo)", "owner2@agrirent.in", "9000000004", "Nagpur", False),
            ("Berar Krishi Seva CHC (Demo)", "owner3@agrirent.in", "9000000005", "Amravati", True),
        ]
        owner_users: list[User] = []
        for name, email, phone, district, is_chc in demo_owners_spec:
            owner = User(
                full_name=name,
                email=email,
                phone=phone,
                password_hash=hash_password("Owner@123"),
                role="owner",
                is_active=True,
            )
            db.add(owner)
            db.flush()
            db.add(
                OwnerProfile(
                    user_id=owner.id,
                    business_name=name,
                    is_chc=is_chc,
                    village=district,
                    taluka=district,
                    district=district,
                    state="Maharashtra",
                    address=f"Demo Agricultural Center, {district}, Maharashtra",
                )
            )
            owner_users.append(owner)
    else:
        # Migrate legacy .local demo emails to .in so EmailStr validation accepts them
        for u in db.query(User).all():
            if u.email.endswith("@agrirent.local"):
                u.email = u.email.replace("@agrirent.local", "@agrirent.in")
        owner_users = db.query(User).filter(User.role == "owner").all()
        # Backfill category_group on existing equipment rows if needed
        seen_eq_names: set[str] = set()
        for eq in db.query(Equipment).order_by(Equipment.id.asc()).all():
            eq.category_group = infer_category_group(eq.category)
            if not eq.subcategory:
                eq.subcategory = eq.category
            if not eq.taluka:
                eq.taluka = eq.village
            if eq.name.startswith("Demo "):
                eq.name = eq.name[5:].strip()
            if eq.name in seen_eq_names and eq.is_demo:
                db.delete(eq)
                continue
            seen_eq_names.add(eq.name)
            if eq.description.startswith("Synthetic demo listing: "):
                eq.description = eq.description.replace("Synthetic demo listing: ", "", 1).strip()
            if eq.is_demo:
                eq.listing_status = "demo_seed"
                name_hi, name_mr, desc_hi, desc_mr = build_localized_equipment_text(
                    eq.name,
                    eq.category,
                    eq.district,
                    eq.state,
                    eq.rental_price_per_day,
                    eq.max_land_capacity,
                    eq.pricing_unit or "per_day",
                )
                eq.name_hi = name_hi
                eq.name_mr = name_mr
                eq.description_hi = desc_hi
                eq.description_mr = desc_mr
                eq.image_url = CATEGORY_IMAGE_MAP.get(eq.category.lower())
            if not eq.name_hi or not eq.description_hi:
                name_hi, name_mr, desc_hi, desc_mr = build_localized_equipment_text(
                    eq.name,
                    eq.category,
                    eq.district,
                    eq.state,
                    eq.rental_price_per_day,
                    eq.max_land_capacity,
                )
                eq.name_hi = name_hi
                eq.name_mr = name_mr
                eq.description_hi = desc_hi
                eq.description_mr = desc_mr

    _seed_equipment_from_csv(db, owner_users)
    db.commit()
