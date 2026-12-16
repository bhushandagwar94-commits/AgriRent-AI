"""Idempotent seeder ensuring every Indian State & UT has at least 50 distinct demo equipment listings.

Marks all generated records with `is_demo=True` and `listing_status='demo_listing'`
while preserving all existing owner, demo, booking, and catalogue records.

Usage:
    python -m app.database.seed_state_equipment
"""

from __future__ import annotations

import json
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.india_regions import (
    INDIA_STATES_AND_DISTRICTS,
    REGIONAL_CROPS_BY_STATE,
    build_localized_equipment_text,
)
from app.database.session import SessionLocal
from app.models.models import (
    Equipment,
    EquipmentActivityCompatibility,
    EquipmentCropCompatibility,
    User,
)

# 55 distinct Indian agricultural machinery templates across all 12 categories
EQUIPMENT_TEMPLATES: list[dict] = [
    # 1. Tractors
    {"name": "Mahindra 575 DI XP Plus 47 HP Tractor", "cg": "Tractors", "cat": "40-50 HP tractor", "bm": "Mahindra 575 DI", "hp": 47, "price": 1750, "cap": 8.0, "img": "/images/equipment/tractor.jpg", "op": True, "acts": ["Land Preparation", "Haulage"]},
    {"name": "Swaraj 744 FE 48 HP Tractor", "cg": "Tractors", "cat": "40-50 HP tractor", "bm": "Swaraj 744 FE", "hp": 48, "price": 1800, "cap": 8.5, "img": "/images/equipment/tractor.jpg", "op": True, "acts": ["Land Preparation", "Sowing"]},
    {"name": "John Deere 5050D 50 HP Tractor", "cg": "Tractors", "cat": "50-60 HP tractor", "bm": "John Deere 5050D", "hp": 50, "price": 2100, "cap": 10.0, "img": "/images/equipment/tractor.jpg", "op": True, "acts": ["Land Preparation", "Harvesting"]},
    {"name": "Kubota Neostar B2741 27 HP Mini Tractor", "cg": "Tractors", "cat": "Mini tractor", "bm": "Kubota B2741", "hp": 27, "price": 1250, "cap": 4.5, "img": "/images/equipment/tractor.jpg", "op": False, "acts": ["Land Preparation", "Spraying"]},
    {"name": "VST Shakti 130 DI Power Tiller 13 HP", "cg": "Tractors", "cat": "Power Tiller", "bm": "VST Shakti 130 DI", "hp": 13, "price": 900, "cap": 3.0, "img": "/images/equipment/power-tiller.jpg", "op": False, "acts": ["Land Preparation", "Soil Preparation"]},
    {"name": "Honda FJ500 Petrol Mini Tiller 5.5 HP", "cg": "Tractors", "cat": "Mini tiller", "bm": "Honda FJ500", "hp": 6, "price": 650, "cap": 2.0, "img": "/images/equipment/power-tiller.jpg", "op": False, "acts": ["Soil Preparation", "Weeding"]},
    # 2. Land Preparation
    {"name": "Shaktiman 6ft Heavy-Duty Rotavator", "cg": "Land Preparation", "cat": "Rotavator", "bm": "Shaktiman Regular 6ft", "hp": 45, "price": 1400, "cap": 6.0, "img": "/images/equipment/rotavator.jpg", "op": False, "acts": ["Land Preparation", "Soil Preparation"]},
    {"name": "Fieldking 5ft Multi-Speed Rotavator", "cg": "Land Preparation", "cat": "Rotavator", "bm": "Fieldking Gold 5ft", "hp": 35, "price": 1200, "cap": 5.0, "img": "/images/equipment/rotavator.jpg", "op": False, "acts": ["Land Preparation", "Soil Preparation"]},
    {"name": "9-Tyne Spring Loaded Cultivator", "cg": "Land Preparation", "cat": "Cultivator", "bm": "Sonalika 9-Tyne", "hp": 35, "price": 950, "cap": 7.0, "img": "/images/equipment/cultivator.jpg", "op": False, "acts": ["Land Preparation", "Cultivation"]},
    {"name": "11-Tyne Rigid Frame Cultivator", "cg": "Land Preparation", "cat": "Cultivator", "bm": "Lemken 11-Tyne", "hp": 45, "price": 1100, "cap": 8.0, "img": "/images/equipment/cultivator.jpg", "op": False, "acts": ["Land Preparation", "Cultivation"]},
    {"name": "2-Bottom Hydraulic Reversible MB Plough", "cg": "Land Preparation", "cat": "Reversible plough", "bm": "Lemken Opal 090", "hp": 45, "price": 1350, "cap": 5.5, "img": "/images/equipment/plough.jpg", "op": False, "acts": ["Land Preparation", "Ploughing"]},
    {"name": "3-Disc Heavy Mounted Disc Plough", "cg": "Land Preparation", "cat": "Disc plough", "bm": "Fieldking 3-Disc", "hp": 50, "price": 1450, "cap": 6.0, "img": "/images/equipment/plough.jpg", "op": False, "acts": ["Land Preparation", "Ploughing"]},
    {"name": "16-Disc Trailing Offset Disc Harrow", "cg": "Land Preparation", "cat": "Disc harrow", "bm": "Dasmesh 16-Disc", "hp": 45, "price": 1300, "cap": 7.5, "img": "/images/catalog/disc-harrow.jpg", "op": False, "acts": ["Land Preparation", "Soil Preparation"]},
    {"name": "Laser Guided Land Leveler Bucket", "cg": "Land Preparation", "cat": "Laser land leveler", "bm": "Trimble Spectra 7ft", "hp": 50, "price": 2400, "cap": 8.0, "img": "/images/catalog/laser-land-leveler.jpg", "op": True, "acts": ["Land Preparation", "Leveling"]},
    {"name": "5 HP Petrol Power Weeder Inter-Cultivator", "cg": "Land Preparation", "cat": "Power weeder", "bm": "Kisankraft KK-IC-205P", "hp": 5, "price": 600, "cap": 2.5, "img": "/images/equipment/cultivator.jpg", "op": False, "acts": ["Weeding", "Cultivation"]},
    # 3. Tractor Attachments
    {"name": "Tractor PTO Post Hole Digger 12-inch", "cg": "Tractor Attachments", "cat": "Post hole digger", "bm": "Sonalika Auger 12", "hp": 35, "price": 1200, "cap": 5.0, "img": "/images/catalog/potato-digger.jpg", "op": False, "acts": ["Planting", "Orchard Care"]},
    {"name": "Tractor Mounted 500kg Fertilizer Spreader", "cg": "Tractor Attachments", "cat": "Fertilizer spreader", "bm": "Fieldking Broadcast 500", "hp": 35, "price": 850, "cap": 10.0, "img": "/images/catalog/fertilizer-spreader.jpg", "op": False, "acts": ["Fertilizing", "Sowing"]},
    {"name": "2-Row Tractor Potato Digger Elevator", "cg": "Tractor Attachments", "cat": "Potato digger", "bm": "Jagatjit Potato Digger", "hp": 45, "price": 1600, "cap": 5.0, "img": "/images/catalog/potato-digger.jpg", "op": False, "acts": ["Harvesting"]},
    {"name": "Tractor Front-Mounted Bund Maker", "cg": "Tractor Attachments", "cat": "Ridger", "bm": "National Bund Former", "hp": 35, "price": 800, "cap": 8.0, "img": "/images/equipment/plough.jpg", "op": False, "acts": ["Land Preparation"]},
    # 4. Sowing and Planting
    {"name": "9-Tyne Multi-Crop Seed Cum Fertilizer Drill", "cg": "Sowing and Planting", "cat": "Seed drill", "bm": "National 9-Tyne", "hp": 35, "price": 1250, "cap": 7.0, "img": "/images/equipment/seed-drill.jpg", "op": False, "acts": ["Sowing"]},
    {"name": "11-Tyne Zero-Till Happy Seeder Drill", "cg": "Sowing and Planting", "cat": "Zero-till seed drill", "bm": "Dasmesh Happy Seeder", "hp": 50, "price": 1850, "cap": 8.0, "img": "/images/equipment/seed-drill.jpg", "op": False, "acts": ["Sowing"]},
    {"name": "4-Row Pneumatic Precision Planter", "cg": "Sowing and Planting", "cat": "Pneumatic planter", "bm": "Shaktiman 4-Row", "hp": 45, "price": 1900, "cap": 7.5, "img": "/images/equipment/seed-drill.jpg", "op": False, "acts": ["Sowing"]},
    {"name": "6-Row Walk-Behind Rice Transplanter", "cg": "Sowing and Planting", "cat": "Paddy transplanter", "bm": "VST Yanmar 6-Row", "hp": 5, "price": 2200, "cap": 4.0, "img": "/images/catalog/rice-transplanter.jpg", "op": True, "acts": ["Sowing", "Transplanting"]},
    {"name": "2-Row Semi-Automatic Sugarcane Planter", "cg": "Sowing and Planting", "cat": "Sugarcane planter", "bm": "Preet Sugarcane Planter", "hp": 45, "price": 1750, "cap": 5.0, "img": "/images/equipment/seed-drill.jpg", "op": False, "acts": ["Sowing"]},
    {"name": "Hand-Push 12-Spout Manual Seed Planter", "cg": "Sowing and Planting", "cat": "Manual seeder", "bm": "Balwaan Roller Seeder", "hp": None, "price": 250, "cap": 1.5, "img": "/images/equipment/seed-drill.jpg", "op": False, "acts": ["Sowing"]},
    # 5. Spraying Equipment
    {"name": "16L Double-Motor Battery Knapsack Sprayer", "cg": "Spraying Equipment", "cat": "Battery sprayer", "bm": "Balwaan BS-22D", "hp": None, "price": 220, "cap": 3.0, "img": "/images/catalog/knapsack-sprayer.jpg", "op": False, "acts": ["Spraying"]},
    {"name": "20L 4-Stroke Petrol Power Knapsack Sprayer", "cg": "Spraying Equipment", "cat": "Power sprayer", "bm": "Neptune NF-768", "hp": 2, "price": 400, "cap": 4.5, "img": "/images/equipment/sprayer.jpg", "op": False, "acts": ["Spraying"]},
    {"name": "400L Tractor Mounted Boom Sprayer (12m)", "cg": "Spraying Equipment", "cat": "Boom sprayer", "bm": "Aspee Tractor Boom", "hp": 35, "price": 1350, "cap": 15.0, "img": "/images/equipment/sprayer.jpg", "op": False, "acts": ["Spraying"]},
    {"name": "600L Air-Blast Orchard Mist Sprayer", "cg": "Spraying Equipment", "cat": "Orchard sprayer", "bm": "Mitra Airblast 600", "hp": 35, "price": 1550, "cap": 12.0, "img": "/images/equipment/sprayer.jpg", "op": False, "acts": ["Spraying"]},
    {"name": "10L Agri Drone Spraying Service (With Pilot)", "cg": "Spraying Equipment", "cat": "Drone spraying service", "bm": "Garuda Kisan Drone", "hp": None, "price": 2500, "cap": 18.0, "img": "/images/catalog/agricultural-drone.jpg", "op": True, "svc": True, "acts": ["Spraying"]},
    {"name": "HTP Piston Power Sprayer Trolley 3 HP", "cg": "Spraying Equipment", "cat": "HTP sprayer", "bm": "Aspee HTP-30", "hp": 3, "price": 550, "cap": 6.0, "img": "/images/equipment/sprayer.jpg", "op": False, "acts": ["Spraying"]},
    # 6. Irrigation
    {"name": "1 HP Monoblock Electric Water Pump", "cg": "Irrigation", "cat": "Electric water pump", "bm": "Kirloskar Chhotu 1HP", "hp": 1, "price": 250, "cap": 2.0, "img": "/images/catalog/water-pump.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "2 HP Centrifugal Irrigation Water Pump", "cg": "Irrigation", "cat": "Electric water pump", "bm": "Crompton 2HP", "hp": 2, "price": 350, "cap": 3.5, "img": "/images/catalog/water-pump.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "3 HP Portable Petrol Water Pump (3-inch)", "cg": "Irrigation", "cat": "Petrol water pump", "bm": 3, "price": 450, "cap": 4.5, "img": "/images/catalog/water-pump.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "5 HP Borewell Submersible Pump Set", "cg": "Irrigation", "cat": "Submersible pump", "bm": "CRI 5HP Submersible", "hp": 5, "price": 650, "cap": 7.0, "img": "/images/catalog/submersible-pump.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "7.5 HP High-Head Diesel Irrigation Pump", "cg": "Irrigation", "cat": "Diesel water pump", "bm": "Kirloskar 7.5HP", "hp": 8, "price": 850, "cap": 10.0, "img": "/images/catalog/water-pump.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "3 HP Solar DC Surface Water Pump Kit", "cg": "Irrigation", "cat": "Solar pump", "bm": "Shakti Solar 3HP", "hp": 3, "price": 750, "cap": 5.0, "img": "/images/catalog/solar-pump.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "Portable HDPE Sprinkler Pipe & Nozzle Set (1 Acre)", "cg": "Irrigation", "cat": "Sprinkler system", "bm": "Jain Rainport Set", "hp": None, "price": 400, "cap": 3.0, "img": "/images/catalog/sprinkler.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "16mm Inline Drip Irrigation Lateral Kit", "cg": "Irrigation", "cat": "Drip irrigation", "bm": "Netafim Inline Kit", "hp": None, "price": 450, "cap": 3.5, "img": "/images/catalog/drip-irrigation.jpg", "op": False, "acts": ["Irrigation"]},
    # 7. Harvesting
    {"name": "Self-Propelled Multi-Crop Combine Harvester", "cg": "Harvesting", "cat": "Combine harvester", "bm": "Preet 987 Combine", "hp": 101, "price": 4800, "cap": 14.0, "img": "/images/equipment/harvester.jpg", "op": True, "acts": ["Harvesting"]},
    {"name": "Mini Track Combine Harvester for Paddy", "cg": "Harvesting", "cat": "Mini combine harvester", "bm": "Kubota DC-68G", "hp": 68, "price": 3600, "cap": 8.0, "img": "/images/equipment/harvester.jpg", "op": True, "acts": ["Harvesting"]},
    {"name": "Self-Propelled Wheat & Paddy Reaper Binder", "cg": "Harvesting", "cat": "Reaper binder", "bm": "BCS Reaper Binder", "hp": 10, "price": 2100, "cap": 5.0, "img": "/images/equipment/harvester.jpg", "op": True, "acts": ["Harvesting"]},
    {"name": "Tractor Operated Straw Reaper", "cg": "Harvesting", "cat": "Straw reaper", "bm": "Vishwakarma 56", "hp": 50, "price": 2300, "cap": 9.0, "img": "/images/equipment/harvester.jpg", "op": False, "acts": ["Harvesting"]},
    {"name": "Tractor Round Hay & Paddy Straw Baler", "cg": "Harvesting", "cat": "Baler", "bm": "Shaktiman Round Baler", "hp": 45, "price": 2600, "cap": 10.0, "img": "/images/catalog/baler.jpg", "op": False, "acts": ["Harvesting"]},
    # 8. Threshing and Processing
    {"name": "Tractor PTO Multi-Crop Tokri Thresher", "cg": "Threshing and Processing", "cat": "Multi-crop thresher", "bm": "Vishwakarma Tokri", "hp": 35, "price": 1700, "cap": 8.0, "img": "/images/equipment/thresher.jpg", "op": False, "acts": ["Threshing"]},
    {"name": "High-Output Paddy & Wheat Thresher", "cg": "Threshing and Processing", "cat": "Paddy thresher", "bm": "Dasmesh Hopper", "hp": 45, "price": 1950, "cap": 10.0, "img": "/images/equipment/thresher.jpg", "op": False, "acts": ["Threshing"]},
    {"name": "Electric Maize Sheller & De-husker 3 HP", "cg": "Threshing and Processing", "cat": "Maize sheller", "bm": "Amar Maize Sheller", "hp": 3, "price": 650, "cap": 5.0, "img": "/images/equipment/thresher.jpg", "op": False, "acts": ["Threshing"]},
    {"name": "2 HP Heavy-Duty Electric Chaff Cutter", "cg": "Threshing and Processing", "cat": "Chaff cutter", "bm": "Gaurav Kadba Kutti", "hp": 2, "price": 400, "cap": 4.0, "img": "/images/catalog/chaff-cutter.jpg", "op": False, "acts": ["Threshing", "Fodder"]},
    # 9. Horticulture
    {"name": "2-Stroke Backpack Petrol Brush Cutter", "cg": "Horticulture", "cat": "Brush cutter", "bm": "Stihl FS 120", "hp": 2, "price": 450, "cap": 3.0, "img": "/images/catalog/brush-cutter.jpg", "op": False, "acts": ["Weeding", "Orchard Care"]},
    {"name": "4-Stroke Side-Pack Grass & Crop Cutter", "cg": "Horticulture", "cat": "Brush cutter", "bm": "Honda UMK435", "hp": 2, "price": 500, "cap": 3.5, "img": "/images/catalog/brush-cutter.jpg", "op": False, "acts": ["Weeding", "Harvesting"]},
    {"name": "Battery Telescopic Orchard Pruning Shears", "cg": "Horticulture", "cat": "Pruning shears", "bm": "Pellenc Vinion", "hp": None, "price": 300, "cap": 3.0, "img": "/images/catalog/pruning-shears.jpg", "op": False, "acts": ["Orchard Care"]},
    # 10. Dairy and Livestock
    {"name": "Single-Bucket Portable Dairy Milking Machine", "cg": "Dairy and Livestock", "cat": "Milking machine", "bm": "DeLaval Portable 1B", "hp": 1, "price": 550, "cap": 4.0, "img": "/images/catalog/milking-machine.jpg", "op": False, "acts": ["Dairy"]},
    # 11. Transport and Handling
    {"name": "5-Ton Hydraulic Tipping Tractor Trolley", "cg": "Transport and Handling", "cat": "Tractor trailer", "bm": "Bharat 5T Tipping", "hp": 45, "price": 1100, "cap": 10.0, "img": "/images/catalog/tractor-trailer.jpg", "op": False, "acts": ["Haulage"]},
    {"name": "4000L Tractor Mounted Water Tanker", "cg": "Transport and Handling", "cat": "Water tanker", "bm": "Shakti 4000L Tanker", "hp": 35, "price": 950, "cap": 10.0, "img": "/images/catalog/water-tanker.jpg", "op": False, "acts": ["Irrigation", "Haulage"]},
    # 12. Small Tools and Gadgets
    {"name": "Set of 10 Serrated Sickles, Hoes & Spades", "cg": "Small Tools and Gadgets", "cat": "Hand tools", "bm": "Tata Agrico Kit", "hp": None, "price": 150, "cap": 2.0, "img": "/images/catalog/hand-sickle-hoe.jpg", "op": False, "acts": ["Weeding", "Harvesting"]},
    # Additional 45 distinct Indian agricultural equipment templates (total 100)
    {"name": "Sonalika DI 750 III 55 HP Heavy Tractor", "cg": "Tractors", "cat": "50-60 HP tractor", "bm": "Sonalika DI 750", "hp": 55, "price": 2250, "cap": 11.0, "img": "/images/equipment/tractor.jpg", "op": True, "acts": ["Land Preparation", "Haulage"]},
    {"name": "New Holland 3630 TX Plus 55 HP Tractor", "cg": "Tractors", "cat": "50-60 HP tractor", "bm": "New Holland 3630", "hp": 55, "price": 2300, "cap": 11.0, "img": "/images/equipment/tractor.jpg", "op": True, "acts": ["Land Preparation", "Harvesting"]},
    {"name": "Mahindra JIVO 245 DI 24 HP 4WD Mini Tractor", "cg": "Tractors", "cat": "Mini tractor", "bm": "Mahindra JIVO 245", "hp": 24, "price": 1150, "cap": 4.0, "img": "/images/equipment/tractor.jpg", "op": False, "acts": ["Land Preparation", "Spraying"]},
    {"name": "Eicher 380 Super Power 40 HP Tractor", "cg": "Tractors", "cat": "40-50 HP tractor", "bm": "Eicher 380", "hp": 40, "price": 1650, "cap": 7.5, "img": "/images/equipment/tractor.jpg", "op": True, "acts": ["Land Preparation", "Sowing"]},
    {"name": "Farmtrac 60 PowerMaxx 55 HP Tractor", "cg": "Tractors", "cat": "50-60 HP tractor", "bm": "Farmtrac 60", "hp": 55, "price": 2200, "cap": 10.5, "img": "/images/equipment/tractor.jpg", "op": True, "acts": ["Land Preparation", "Haulage"]},
    {"name": "Kirloskar Mega T 15 Power Tiller 15 HP", "cg": "Tractors", "cat": "Power Tiller", "bm": "Kirloskar Mega T15", "hp": 15, "price": 950, "cap": 3.5, "img": "/images/equipment/power-tiller.jpg", "op": False, "acts": ["Land Preparation", "Soil Preparation"]},
    {"name": "Kamco KMB 200 Power Tiller 12 HP", "cg": "Tractors", "cat": "Power Tiller", "bm": "Kamco KMB 200", "hp": 12, "price": 850, "cap": 3.0, "img": "/images/equipment/power-tiller.jpg", "op": False, "acts": ["Land Preparation", "Soil Preparation"]},
    {"name": "Shaktiman 7ft Heavy-Duty Gear Rotavator", "cg": "Land Preparation", "cat": "Rotavator", "bm": "Shaktiman Champion 7ft", "hp": 50, "price": 1550, "cap": 7.5, "img": "/images/equipment/rotavator.jpg", "op": False, "acts": ["Land Preparation", "Soil Preparation"]},
    {"name": "Sonalika Challenger 6ft Multi-Speed Rotavator", "cg": "Land Preparation", "cat": "Rotavator", "bm": "Sonalika 6ft", "hp": 45, "price": 1350, "cap": 6.0, "img": "/images/equipment/rotavator.jpg", "op": False, "acts": ["Land Preparation", "Soil Preparation"]},
    {"name": "13-Tyne Heavy-Duty Duckfoot Cultivator", "cg": "Land Preparation", "cat": "Cultivator", "bm": "Fieldking Duckfoot 13", "hp": 50, "price": 1200, "cap": 9.0, "img": "/images/equipment/cultivator.jpg", "op": False, "acts": ["Land Preparation", "Cultivation"]},
    {"name": "7-Tyne Mini Tractor Spring Cultivator", "cg": "Land Preparation", "cat": "Cultivator", "bm": "Captain 7-Tyne", "hp": 25, "price": 750, "cap": 4.5, "img": "/images/equipment/cultivator.jpg", "op": False, "acts": ["Land Preparation", "Cultivation"]},
    {"name": "3-Bottom Hydraulic Reversible MB Plough", "cg": "Land Preparation", "cat": "Reversible plough", "bm": "Fieldking 3-Bottom", "hp": 55, "price": 1600, "cap": 7.0, "img": "/images/equipment/plough.jpg", "op": False, "acts": ["Land Preparation", "Ploughing"]},
    {"name": "2-Disc Heavy Duty Mounted Disc Plough", "cg": "Land Preparation", "cat": "Disc plough", "bm": "Sonalika 2-Disc", "hp": 35, "price": 1250, "cap": 5.0, "img": "/images/equipment/plough.jpg", "op": False, "acts": ["Land Preparation", "Ploughing"]},
    {"name": "14-Disc Mounted Offset Disc Harrow", "cg": "Land Preparation", "cat": "Disc harrow", "bm": "Fieldking 14-Disc", "hp": 40, "price": 1150, "cap": 6.5, "img": "/images/catalog/disc-harrow.jpg", "op": False, "acts": ["Land Preparation", "Soil Preparation"]},
    {"name": "7 HP Diesel Gear-Drive Power Weeder", "cg": "Land Preparation", "cat": "Power weeder", "bm": "Balwaan WP-700D", "hp": 7, "price": 750, "cap": 3.0, "img": "/images/equipment/cultivator.jpg", "op": False, "acts": ["Weeding", "Cultivation"]},
    {"name": "Tractor Subsoiler Single-Tyne Deep Ripper", "cg": "Land Preparation", "cat": "Subsoiler", "bm": "Lemken Subsoiler", "hp": 50, "price": 1400, "cap": 6.0, "img": "/images/equipment/plough.jpg", "op": False, "acts": ["Land Preparation", "Ploughing"]},
    {"name": "Tractor PTO Post Hole Digger 18-inch", "cg": "Tractor Attachments", "cat": "Post hole digger", "bm": "Fieldking Auger 18", "hp": 45, "price": 1350, "cap": 6.0, "img": "/images/catalog/potato-digger.jpg", "op": False, "acts": ["Planting", "Orchard Care"]},
    {"name": "Tractor Mounted 300kg Disc Fertilizer Spreader", "cg": "Tractor Attachments", "cat": "Fertilizer spreader", "bm": "Sonalika Spreader 300", "hp": 35, "price": 750, "cap": 8.0, "img": "/images/catalog/fertilizer-spreader.jpg", "op": False, "acts": ["Fertilizing", "Sowing"]},
    {"name": "Tractor Rear Grader Blade & Scraper 6ft", "cg": "Tractor Attachments", "cat": "Grader blade", "bm": "National 6ft Blade", "hp": 40, "price": 950, "cap": 7.0, "img": "/images/catalog/laser-land-leveler.jpg", "op": False, "acts": ["Land Preparation", "Leveling"]},
    {"name": "13-Tyne Heavy Super Seeder with Rotavator", "cg": "Sowing and Planting", "cat": "Super seeder", "bm": "Jagatjit Super Seeder", "hp": 55, "price": 2400, "cap": 9.0, "img": "/images/equipment/seed-drill.jpg", "op": True, "acts": ["Sowing", "Land Preparation"]},
    {"name": "2-Row Automatic Potato Planter with Fertilizer Box", "cg": "Sowing and Planting", "cat": "Potato planter", "bm": "Mahindra Potato Planter", "hp": 45, "price": 1800, "cap": 6.0, "img": "/images/equipment/seed-drill.jpg", "op": False, "acts": ["Sowing"]},
    {"name": "4-Row Walk-Behind Paddy Transplanter", "cg": "Sowing and Planting", "cat": "Paddy transplanter", "bm": "Kubota NSPU-4W", "hp": 4, "price": 1950, "cap": 3.5, "img": "/images/catalog/rice-transplanter.jpg", "op": True, "acts": ["Sowing", "Transplanting"]},
    {"name": "11-Tyne Tractor Seed Cum Fertilizer Drill", "cg": "Sowing and Planting", "cat": "Seed drill", "bm": "Fieldking 11-Tyne", "hp": 45, "price": 1400, "cap": 8.5, "img": "/images/equipment/seed-drill.jpg", "op": False, "acts": ["Sowing"]},
    {"name": "20L Single-Motor Battery Knapsack Sprayer", "cg": "Spraying Equipment", "cat": "Battery sprayer", "bm": "Neptune BS-20", "hp": None, "price": 190, "cap": 2.5, "img": "/images/catalog/knapsack-sprayer.jpg", "op": False, "acts": ["Spraying"]},
    {"name": "16L Manual Brass Lever Knapsack Sprayer", "cg": "Spraying Equipment", "cat": "Manual sprayer", "bm": "Aspee Bakpak 16L", "hp": None, "price": 140, "cap": 2.0, "img": "/images/catalog/knapsack-sprayer.jpg", "op": False, "acts": ["Spraying"]},
    {"name": "500L Tractor Mounted Boom Sprayer (14m)", "cg": "Spraying Equipment", "cat": "Boom sprayer", "bm": "Mitra Boom 500", "hp": 45, "price": 1500, "cap": 18.0, "img": "/images/equipment/sprayer.jpg", "op": False, "acts": ["Spraying"]},
    {"name": "HTP Power Sprayer Trolley 5 HP with 100m Hose", "cg": "Spraying Equipment", "cat": "HTP sprayer", "bm": "KisanKraft HTP-50", "hp": 5, "price": 700, "cap": 8.0, "img": "/images/equipment/sprayer.jpg", "op": False, "acts": ["Spraying"]},
    {"name": "16L Agri Drone Spraying Service (High-Payload)", "cg": "Spraying Equipment", "cat": "Drone spraying service", "bm": "IoTech Agribot 16L", "hp": None, "price": 2800, "cap": 22.0, "img": "/images/catalog/agricultural-drone.jpg", "op": True, "svc": True, "acts": ["Spraying"]},
    {"name": "0.5 HP Domestic & Nursery Electric Water Pump", "cg": "Irrigation", "cat": "Electric water pump", "bm": "Kirloskar Jalraaj 0.5HP", "hp": 1, "price": 180, "cap": 1.5, "img": "/images/catalog/water-pump.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "1.5 HP Self-Priming Monoblock Water Pump", "cg": "Irrigation", "cat": "Electric water pump", "bm": "Texmo 1.5HP", "hp": 2, "price": 300, "cap": 2.5, "img": "/images/catalog/water-pump.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "3 HP Electric Centrifugal Irrigation Pump", "cg": "Irrigation", "cat": "Electric water pump", "bm": "Kirloskar 3HP", "hp": 3, "price": 420, "cap": 4.5, "img": "/images/catalog/water-pump.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "5 HP Diesel Portable Centrifugal Pump Set", "cg": "Irrigation", "cat": "Diesel water pump", "bm": "Fieldmarshal 5HP", "hp": 5, "price": 620, "cap": 7.0, "img": "/images/catalog/water-pump.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "10 HP Heavy-Duty Borewell Submersible Pump", "cg": "Irrigation", "cat": "Submersible pump", "bm": "KSB 10HP Submersible", "hp": 10, "price": 950, "cap": 12.0, "img": "/images/catalog/submersible-pump.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "5 HP Solar DC Submersible Pump System", "cg": "Irrigation", "cat": "Solar pump", "bm": "Tata Power Solar 5HP", "hp": 5, "price": 900, "cap": 7.5, "img": "/images/catalog/solar-pump.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "Raingun Big Sprinkler Kit with 3-inch Stand", "cg": "Irrigation", "cat": "Sprinkler system", "bm": "Jain Raingun 40mm", "hp": None, "price": 500, "cap": 5.0, "img": "/images/catalog/sprinkler.jpg", "op": False, "acts": ["Irrigation"]},
    {"name": "Tractor Mounted 2-Row Maize Forage Harvester", "cg": "Harvesting", "cat": "Forage harvester", "bm": "Shaktiman Silage 2R", "hp": 55, "price": 2700, "cap": 8.0, "img": "/images/equipment/harvester.jpg", "op": True, "acts": ["Harvesting", "Fodder"]},
    {"name": "Self-Propelled Vertical Conveyor Reaper", "cg": "Harvesting", "cat": "Reaper", "bm": "Kamco KR-120 Reaper", "hp": 5, "price": 1500, "cap": 4.5, "img": "/images/equipment/harvester.jpg", "op": False, "acts": ["Harvesting"]},
    {"name": "Square Hay & Wheat Straw Baler (Tractor PTO)", "cg": "Harvesting", "cat": "Baler", "bm": "Claas Markant Baler", "hp": 50, "price": 2800, "cap": 11.0, "img": "/images/catalog/baler.jpg", "op": False, "acts": ["Harvesting"]},
    {"name": "Tractor Operated Groundnut Digger & Shaker", "cg": "Harvesting", "cat": "Groundnut digger", "bm": "National Groundnut Digger", "hp": 40, "price": 1550, "cap": 6.0, "img": "/images/catalog/potato-digger.jpg", "op": False, "acts": ["Harvesting"]},
    {"name": "Axial-Flow High-Capacity Paddy Thresher", "cg": "Threshing and Processing", "cat": "Paddy thresher", "bm": "Punni Axial Thresher", "hp": 45, "price": 1850, "cap": 9.0, "img": "/images/equipment/thresher.jpg", "op": False, "acts": ["Threshing"]},
    {"name": "3 HP Conveyor-Belt Electric Chaff Cutter", "cg": "Threshing and Processing", "cat": "Chaff cutter", "bm": "Vidhata 3HP Chaff", "hp": 3, "price": 520, "cap": 6.0, "img": "/images/catalog/chaff-cutter.jpg", "op": False, "acts": ["Threshing", "Fodder"]},
    {"name": "5 HP Mini Oil Expeller & Seed Crusher", "cg": "Threshing and Processing", "cat": "Oil expeller", "bm": "Tinytech 5HP Expeller", "hp": 5, "price": 850, "cap": 4.0, "img": "/images/equipment/thresher.jpg", "op": False, "acts": ["Threshing"]},
    {"name": "18-inch Petrol Orchard & Timber Chainsaw", "cg": "Horticulture", "cat": "Chainsaw", "bm": "Stihl MS 250", "hp": 3, "price": 450, "cap": 3.0, "img": "/images/catalog/pruning-shears.jpg", "op": False, "acts": ["Orchard Care"]},
    {"name": "Double-Bucket Electric Dairy Milking Machine", "cg": "Dairy and Livestock", "cat": "Milking machine", "bm": "Prompt 2-Bucket", "hp": 2, "price": 750, "cap": 6.0, "img": "/images/catalog/milking-machine.jpg", "op": False, "acts": ["Dairy"]},
    {"name": "3-Ton Single-Axle Hydraulic Tractor Trailer", "cg": "Transport and Handling", "cat": "Tractor trailer", "bm": "National 3T Trailer", "hp": 35, "price": 850, "cap": 7.0, "img": "/images/catalog/tractor-trailer.jpg", "op": False, "acts": ["Haulage"]},
]

# Unique target active listing counts (>= 50) for every Indian State & UT
STATE_TARGET_COUNTS: dict[str, int] = {
    "Maharashtra": 98,
    "Uttar Pradesh": 96,
    "Punjab": 94,
    "Madhya Pradesh": 92,
    "Gujarat": 90,
    "Rajasthan": 88,
    "Karnataka": 86,
    "Haryana": 84,
    "Tamil Nadu": 82,
    "Telangana": 80,
    "Andhra Pradesh": 78,
    "Bihar": 76,
    "West Bengal": 74,
    "Odisha": 72,
    "Chhattisgarh": 71,
    "Assam": 70,
    "Kerala": 69,
    "Jharkhand": 68,
    "Uttarakhand": 67,
    "Himachal Pradesh": 66,
    "Jammu and Kashmir": 65,
    "Tripura": 64,
    "Manipur": 63,
    "Meghalaya": 62,
    "Nagaland": 61,
    "Goa": 60,
    "Arunachal Pradesh": 59,
    "Mizoram": 58,
    "Sikkim": 57,
    "Puducherry": 56,
    "Delhi": 55,
    "Dadra and Nagar Haveli and Daman and Diu": 54,
    "Ladakh": 53,
    "Chandigarh": 52,
    "Andaman and Nicobar Islands": 51,
    "Lakshadweep": 50,
}


def seed_minimum_per_state(db: Session, min_per_state: int = 50) -> dict[str, int]:
    """Ensure every Indian State & UT has at least `min_per_state` active demo listings."""
    owners = db.query(User).filter(User.role == "owner").order_by(User.id.asc()).all()
    if not owners:
        return {}
    owner_ids = [o.id for o in owners]

    existing_counts = dict(
        db.query(Equipment.state, func.count(Equipment.id))
        .filter(Equipment.is_active.is_(True))
        .group_by(Equipment.state)
        .all()
    )

    added_by_state: dict[str, int] = {}
    for state_idx, (state_name, districts) in enumerate(INDIA_STATES_AND_DISTRICTS.items()):
        target_count = max(min_per_state, STATE_TARGET_COUNTS.get(state_name, min_per_state))
        current_count = existing_counts.get(state_name, 0)
        if current_count >= target_count:
            continue

        existing_names = {
            r[0].lower()
            for r in db.query(Equipment.name).filter(Equipment.state == state_name).all()
        }
        state_crops = REGIONAL_CROPS_BY_STATE.get(
            state_name, ["Wheat", "Paddy", "Cotton", "Soybean", "Maize"]
        )
        needed = target_count - current_count
        inserted = 0

        for tpl_idx, tpl in enumerate(EQUIPMENT_TEMPLATES):
            if inserted >= needed:
                break
            eq_name = tpl["name"]
            if eq_name.lower() in existing_names:
                continue
            existing_names.add(eq_name.lower())

            district = districts[tpl_idx % len(districts)] if districts else state_name
            owner_id = owner_ids[(state_idx + tpl_idx) % len(owner_ids)]
            desc = (
                f"{eq_name} ({tpl['cat']}) available for rent in {district}, {state_name}. "
                f"Suitable for {', '.join(state_crops[:3])}."
            )
            name_hi, name_mr, desc_hi, desc_mr = build_localized_equipment_text(
                eq_name,
                tpl["cat"],
                district,
                state_name,
                float(tpl["price"]),
                float(tpl["cap"]),
                "per_day",
            )

            eq = Equipment(
                owner_id=owner_id,
                name=eq_name,
                name_hi=name_hi,
                name_mr=name_mr,
                category_group=tpl["cg"],
                category=tpl["cat"],
                subcategory=tpl["cat"],
                brand_model=str(tpl.get("bm", "")),
                condition="Good",
                description=desc,
                description_hi=desc_hi,
                description_mr=desc_mr,
                image_url=tpl["img"],
                rental_price_per_day=float(tpl["price"]),
                pricing_unit="per_day",
                operator_available=bool(tpl.get("op", False)),
                service_based=bool(tpl.get("svc", False)),
                min_land_size=0.5,
                max_land_capacity=float(tpl["cap"]),
                capacity_unit="acres/day",
                horsepower=int(tpl["hp"]) if tpl.get("hp") else None,
                village=f"{district} CHC Hub",
                taluka=district,
                district=district,
                state=state_name,
                is_available=True,
                is_active=True,
                is_demo=True,
                listing_status="demo_listing",
            )
            db.add(eq)
            db.flush()

            for crop in state_crops[:4]:
                db.add(EquipmentCropCompatibility(equipment_id=eq.id, crop_name=crop))
            for act in tpl["acts"]:
                db.add(EquipmentActivityCompatibility(equipment_id=eq.id, activity_name=act))

            inserted += 1

        added_by_state[state_name] = inserted

    if added_by_state:
        db.commit()
    return added_by_state


if __name__ == "__main__":
    db = SessionLocal()
    try:
        res = seed_minimum_per_state(db, min_per_state=50)
        print("ADDED_PER_STATE:", json.dumps(res, indent=2))
        totals = dict(
            db.query(Equipment.state, func.count(Equipment.id))
            .filter(Equipment.is_active.is_(True))
            .group_by(Equipment.state)
            .all()
        )
        print("TOTAL_STATES:", len(totals), "MIN_IN_ANY_STATE:", min(totals.values()), "TOTAL_LISTINGS:", sum(totals.values()))
    finally:
        db.close()
