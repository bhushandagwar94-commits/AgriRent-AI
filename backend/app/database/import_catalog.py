"""Repeatable, idempotent importer for the 1,000+ item Indian agricultural equipment master catalogue."""

import json
from pathlib import Path
import re

from sqlalchemy.orm import Session, joinedload

from app.database.catalog_builder import CATEGORIES
from app.database.machinepoint_catalog import build_machinepoint_catalog
from app.models.models import (
    EquipmentCatalogItem,
    EquipmentCategory,
    EquipmentImageMap,
    EquipmentSubcategory,
)

BASE_EQUIPMENT_IMAGES = {
    "tractor": ("/images/equipment/tractor.jpg", "AgriRent AI Local Asset", "Project Generated", "generated_photo"),
    "rotavator": ("/images/equipment/rotavator.jpg", "AgriRent AI Local Asset", "Project Generated", "generated_photo"),
    "cultivator": ("/images/equipment/cultivator.jpg", "AgriRent AI Local Asset", "Project Generated", "generated_photo"),
    "seed-drill": ("/images/equipment/seed-drill.jpg", "AgriRent AI Local Asset", "Project Generated", "generated_photo"),
    "sprayer": ("/images/equipment/sprayer.jpg", "AgriRent AI Local Asset", "Project Generated", "generated_photo"),
    "power-tiller": ("/images/equipment/power-tiller.jpg", "AgriRent AI Local Asset", "Project Generated", "generated_photo"),
    "harvester": ("/images/equipment/harvester.jpg", "AgriRent AI Local Asset", "Project Generated", "generated_photo"),
    "thresher": ("/images/equipment/thresher.jpg", "AgriRent AI Local Asset", "Project Generated", "generated_photo"),
    "plough": ("/images/equipment/plough.jpg", "AgriRent AI Local Asset", "Project Generated", "generated_photo"),
}


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _resolve_image_mapping(item: dict, wiki_attr: dict) -> tuple[str | None, str, str, str]:
    """Map an equipment item to a category-appropriate image or explicit category fallback."""
    text = f"{item['subcategory']} {item['name']}".lower()

    wiki_rules = [
        ("solar water", "solar-pump"),
        ("submersible", "submersible-pump"),
        ("water pump", "water-pump"),
        ("monoblock", "water-pump"),
        ("centrifugal", "water-pump"),
        ("self-priming", "water-pump"),
        ("jet well", "water-pump"),
        ("shallow-well", "water-pump"),
        ("deep-well", "submersible-pump"),
        ("diesel water", "water-pump"),
        ("petrol water", "water-pump"),
        ("trash & silt", "water-pump"),
        ("high-head", "water-pump"),
        ("high-discharge", "water-pump"),
        ("drip", "drip-irrigation"),
        ("fertigation", "drip-irrigation"),
        ("pipe", "sprinkler"),
        ("hose", "sprinkler"),
        ("coupler", "sprinkler"),
        ("elbow", "sprinkler"),
        ("valve", "sprinkler"),
        ("sprinkler", "sprinkler"),
        ("rain gun", "sprinkler"),
        ("hand sprayer", "knapsack-sprayer"),
        ("hand-operated spray", "knapsack-sprayer"),
        ("knapsack", "knapsack-sprayer"),
        ("battery", "knapsack-sprayer"),
        ("fertilizer spreader", "fertilizer-spreader"),
        ("hand fertilizer", "fertilizer-spreader"),
        ("soil testing", "soil-meter"),
        ("moisture", "soil-meter"),
        ("ph", "soil-meter"),
        ("pruning", "pruning-shears"),
        ("secateur", "pruning-shears"),
        ("sickle", "sickle"),
        ("brush cutter", "brush-cutter"),
        ("grass cutter", "brush-cutter"),
        ("milking", "milking-machine"),
        ("trolley", "tractor-trailer"),
        ("trailer", "tractor-trailer"),
        ("disc harrow", "disc-harrow"),
        ("potato", "potato-digger"),
        ("groundnut digger", "potato-digger"),
        ("onion harvester", "potato-digger"),
        ("transplanter", "rice-transplanter"),
        ("chaff", "chaff-cutter"),
        ("fodder", "chaff-cutter"),
        ("baler", "baler"),
        ("laser land", "laser-land-leveler"),
        ("water tanker", "water-tanker"),
        ("water bowser", "water-tanker"),
        ("wood chipper", "chaff-cutter"),
        ("feed pellet", "milking-machine"),
        ("feed mixer", "milking-machine"),
        ("screw conveyor", "tractor-trailer"),
        ("chainsaw", "brush-cutter"),
        ("earth auger", "plough"),
        ("drone", "agricultural-drone"),
        ("khurpi", "hand-sickle-hoe"),
        ("hoe", "hand-sickle-hoe"),
        ("spade", "hand-sickle-hoe"),
        ("shovel", "hand-sickle-hoe"),
        ("weeder", "hand-sickle-hoe"),
    ]
    for kw, slug in wiki_rules:
        if kw in text and slug in wiki_attr:
            info = wiki_attr[slug]
            return info["image_path"], info["image_source"], info["image_license"], info["image_type"]

    local_rules = [
        ("rotavator", "rotavator"),
        ("cultivator", "cultivator"),
        ("seed drill", "seed-drill"),
        ("planter", "seed-drill"),
        ("seeder", "seed-drill"),
        ("sprayer", "sprayer"),
        ("mist blower", "sprayer"),
        ("power tiller", "power-tiller"),
        ("mini tiller", "power-tiller"),
        ("garden tiller", "power-tiller"),
        ("combine", "harvester"),
        ("reaper", "harvester"),
        ("harvester", "harvester"),
        ("thresher", "thresher"),
        ("sheller", "thresher"),
        ("cleaner", "thresher"),
        ("grader", "thresher"),
        ("mill", "thresher"),
        ("plough", "plough"),
        ("leveller", "plough"),
        ("tractor", "tractor"),
    ]
    for kw, key in local_rules:
        if kw in text and key in BASE_EQUIPMENT_IMAGES:
            return BASE_EQUIPMENT_IMAGES[key]

    return None, "Category Fallback", "N/A", "category_fallback"


def import_master_catalog(db: Session) -> dict[str, int]:
    """Import master_catalog.json into equipment_categories, subcategories, catalog, and image map."""
    root = Path(__file__).resolve().parents[3]
    catalog_path = root / "dataset" / "master_catalog.json"
    attr_path = root / "dataset" / "image_attribution.json"

    if not catalog_path.exists():
        return {"categories": 0, "items_inserted": 0}

    records = json.loads(catalog_path.read_text(encoding="utf-8"))
    seen_keys = {(r["name"], r["brand"], r["model_variant"]) for r in records}
    for mp_rec in build_machinepoint_catalog():
        k = (mp_rec["name"], mp_rec["brand"], mp_rec["model_variant"])
        if k not in seen_keys:
            seen_keys.add(k)
            records.append(mp_rec)
    wiki_attr = json.loads(attr_path.read_text(encoding="utf-8")) if attr_path.exists() else {}

    # 1. Ensure categories
    cat_map: dict[str, EquipmentCategory] = {
        c.name: c for c in db.query(EquipmentCategory).all()
    }
    for name, hi, mr in CATEGORIES:
        if name not in cat_map:
            cat = EquipmentCategory(name=name, name_hi=hi, name_mr=mr, slug=_slugify(name))
            db.add(cat)
            db.flush()
            cat_map[name] = cat

    # 2. Ensure subcategories
    sub_map: dict[tuple[int, str], EquipmentSubcategory] = {
        (s.category_id, s.name): s for s in db.query(EquipmentSubcategory).all()
    }

    existing_items = {
        (item.name, item.brand, item.model_variant): item
        for item in db.query(EquipmentCatalogItem)
        .options(joinedload(EquipmentCatalogItem.image_mappings))
        .all()
    }

    inserted = 0
    for rec in records:
        cat_name = rec["category"]
        cat_obj = cat_map.get(cat_name)
        if not cat_obj:
            cat_obj = EquipmentCategory(
                name=cat_name,
                name_hi=cat_name,
                name_mr=cat_name,
                slug=_slugify(cat_name),
            )
            db.add(cat_obj)
            db.flush()
            cat_map[cat_name] = cat_obj

        sub_name = rec["subcategory"]
        sub_key = (cat_obj.id, sub_name)
        sub_obj = sub_map.get(sub_key)
        if not sub_obj:
            sub_obj = EquipmentSubcategory(
                category_id=cat_obj.id,
                name=sub_name,
                name_hi=sub_name,
                name_mr=sub_name,
            )
            db.add(sub_obj)
            db.flush()
            sub_map[sub_key] = sub_obj

        item_key = (rec["name"], rec["brand"], rec["model_variant"])
        img_path, img_src, img_lic, img_type = _resolve_image_mapping(rec, wiki_attr)
        specs_dict = rec.get("specs", {}) or {}
        eng_val = rec.get("engine_type") or specs_dict.get("engine_type")
        fuel_val = rec.get("fuel_type") or specs_dict.get("fuel_type") or (
            "Petrol" if "petrol" in rec["name"].lower() else
            "Diesel" if "diesel" in rec["name"].lower() else
            "Electric" if "electric" in rec["name"].lower() else
            "Battery" if "battery" in rec["name"].lower() else
            "Solar" if "solar" in rec["name"].lower() else
            "Manual" if "manual" in rec["name"].lower() else None
        )
        if item_key in existing_items:
            existing_obj = existing_items[item_key]
            if not existing_obj.engine_type and eng_val:
                existing_obj.engine_type = eng_val
            if not existing_obj.fuel_type and fuel_val:
                existing_obj.fuel_type = fuel_val
            if existing_obj.image_mappings:
                m = existing_obj.image_mappings[0]
                if m.image_path != img_path or m.image_type != img_type:
                    m.image_path = img_path
                    m.image_source = img_src
                    m.image_license = img_lic
                    m.image_type = img_type
            continue

        item = EquipmentCatalogItem(
            category_id=cat_obj.id,
            subcategory_id=sub_obj.id,
            name=rec["name"],
            name_hi=rec["name_hi"],
            name_mr=rec["name_mr"],
            product_type=rec["product_type"],
            brand=rec["brand"],
            model_variant=rec["model_variant"],
            power_rating=rec.get("power_rating"),
            hp_numeric=rec.get("hp_numeric"),
            engine_type=eng_val,
            fuel_type=fuel_val,
            capacity=rec.get("capacity"),
            size_spec=rec.get("size_spec"),
            specs_json=json.dumps(specs_dict, ensure_ascii=False),
            farming_purpose=rec["farming_purpose"],
            supported_crops=rec["supported_crops"],
            suitable_activities=rec["suitable_activities"],
            search_synonyms=rec.get("search_synonyms"),
            source_attribution=rec.get("source_attribution"),
            reference_url=rec.get("reference_url"),
            reference_price_inr=rec.get("reference_price_inr"),
            stock_status=rec.get("stock_status", "available_reference"),
            verification_status=rec.get("verification_status", "verified_reference"),
            is_published=True,
            is_archived=False,
            last_reviewed_at=rec.get("last_reviewed_at"),
        )
        db.add(item)
        db.flush()

        db.add(
            EquipmentImageMap(
                product_id=item.id,
                image_path=img_path,
                image_source=img_src,
                image_license=img_lic,
                image_type=img_type,
                is_primary=True,
                alt_en=f"{rec['name']} – {rec['category']}",
                alt_hi=f"{rec['name_hi']} – {cat_obj.name_hi}",
                alt_mr=f"{rec['name_mr']} – {cat_obj.name_mr}",
            )
        )
        inserted += 1

    db.commit()
    return {"categories": len(cat_map), "items_inserted": inserted}

