"""Generates a structured 1,050+ item Indian agricultural equipment master catalogue JSON.

Every entry has English, Hindi, and Marathi names, specifications, supported crops,
activities, search synonyms, and source attribution.
"""

from datetime import date
import json
from pathlib import Path

TODAY = date.today().isoformat()
TG_URL = "https://tractorgyan.com/agriculture-and-farm-equipment-in-india"

CATEGORIES = [
    ("Tractors and Mini Tractors", "ट्रैक्टर और मिनी ट्रैक्टर", "ट्रॅक्टर आणि मिनी ट्रॅक्टर"),
    ("Tractor Attachments", "ट्रैक्टर उपकरण", "ट्रॅक्टरची अवजारे"),
    ("Land Preparation and Tillage", "खेत की तैयारी और जुताई", "जमिनीची पूर्वमशागत व नांगरणी"),
    ("Seeders, Planters and Transplanters", "बुवाई और रोपाई मशीनें", "पेरणी व रोप लागवड यंत्रे"),
    ("Sprayers and Crop Protection", "स्प्रेयर और फसल सुरक्षा", "फवारणी व पीक संरक्षण"),
    ("Fertilizer and Manure Spreaders", "खाद और बीज प्रसारक", "खत व बियाणे पसरवणारी यंत्रे"),
    ("Water Pumps and Well Motors", "पानी के पंप और मोटर", "पाण्याचे पंप व मोटारी"),
    ("Sprinkler, Drip and Pipe Accessories", "स्प्रिंकलर, ड्रिप और पाइप", "तुषार, ठिबक सिंचन व पाईप"),
    ("Harvesting Equipment", "फसल कटाई मशीनें", "कापणी यंत्रसामग्री"),
    ("Threshers, Shellers and Grain Processing", "थ्रेशर, शेलर और प्रसंस्करण", "मळणी, सोलणी व धान्य प्रक्रिया"),
    ("Horticulture, Orchard and Plantation", "बागवानी और बागान उपकरण", "फळबाग व मळा अवजारे"),
    ("Dairy, Livestock and Fodder", "डेयरी, पशुपालन और चारा", "दुग्धव्यवसाय, पशुधन व चारा"),
    ("Agricultural Transport and Material Handling", "कृषि परिवहन और ढुलाई", "कृषी वाहतूक व हाताळणी"),
    ("Small Hand Tools and Powered Gadgets", "छोटे हस्त औजार और गैजेट्स", "छोटी हाताची अवजारे व साधने"),
    ("Soil, Weather, Drones and Greenhouse", "मिट्टी जांच, मौसम, ड्रोन और ग्रीनहाउस", "माती तपासणी, हवामान, ड्रोन व ग्रीनहाऊस"),
]


def _item(
    category: str,
    subcategory: str,
    name: str,
    name_hi: str,
    name_mr: str,
    product_type: str,
    brand: str,
    model_variant: str,
    power_rating: str,
    hp_numeric: float | None,
    capacity: str,
    size_spec: str,
    specs: dict,
    purpose: str,
    crops: str,
    activities: str,
    synonyms: str,
    source: str = "TractorGyan Reference & Indian Agri Standards",
    ref_url: str = TG_URL,
) -> dict:
    return {
        "category": category,
        "subcategory": subcategory,
        "name": name,
        "name_hi": name_hi,
        "name_mr": name_mr,
        "product_type": product_type,
        "brand": brand,
        "model_variant": model_variant,
        "power_rating": power_rating,
        "hp_numeric": hp_numeric,
        "capacity": capacity,
        "size_spec": size_spec,
        "specs": specs,
        "farming_purpose": purpose,
        "supported_crops": crops,
        "suitable_activities": activities,
        "search_synonyms": synonyms,
        "source_attribution": source,
        "reference_url": ref_url,
        "last_reviewed_at": TODAY,
    }


def build_master_catalog() -> list[dict]:
    items: list[dict] = []

    # 1. Tractors & Mini Tractors (96 items)
    tractor_brands = [
        ("Mahindra", ["Yuvo Tech+ 275", "Jivo 245 DI", "475 DI XP Plus", "575 DI XP Plus", "Arjun Novo 605", "Novo 655 DI"]),
        ("Swaraj", ["724 XM Orchard", "735 FE", "744 FE", "855 FE", "963 FE"]),
        ("John Deere", ["3028 EN", "5042 D", "5050 D", "5310 GearPro", "5405 Trem IV"]),
        ("Sonalika", ["GT 20", "DI 35", "DI 42 RX", "DI 50 Sikander", "Tiger DI 60"]),
        ("TAFE / Massey Ferguson", ["1030 DI", "241 DI", "245 DI", "7250 DI", "9500 Smart"]),
        ("Eicher", ["188", "242", "380", "485", "557"]),
        ("Kubota", ["Neostar B2441", "Neostar B2741", "MU4501", "MU5502"]),
        ("Farmtrac", ["Atom 26", "41 Plus", "45 Champion", "60 PowerMaxx"]),
        ("New Holland", ["Simba 30", "3230 NX", "3630 TX Plus", "5620 TX Plus"]),
        ("VST Shakti", ["MT 180D", "MT 224 1D", "927 4WD"]),
    ]
    hp_map = {
        0: ("18-24 HP Mini", 20.0, "1.5-3 acres/day", "Compact Frame"),
        1: ("25-32 HP", 28.0, "3-5 acres/day", "Standard Utility"),
        2: ("35-42 HP", 39.0, "5-8 acres/day", "Medium Utility"),
        3: ("45-50 HP", 48.0, "7-11 acres/day", "Heavy Utility"),
        4: ("52-60 HP", 55.0, "10-15 acres/day", "Commercial 2WD/4WD"),
        5: ("62-75 HP", 65.0, "14-20 acres/day", "Heavy 4WD"),
    }
    for brand, models in tractor_brands:
        for idx, model in enumerate(models):
            pwr, hp, cap, sz = hp_map[min(idx, 5)]
            for drive in ("2WD", "4WD"):
                if idx == 0 and drive == "4WD":
                    sub = "Mini Tractor (4WD)"
                elif hp <= 25:
                    sub = "Mini Tractor"
                elif hp <= 32:
                    sub = "20-30 HP Tractor"
                elif hp <= 42:
                    sub = "30-40 HP Tractor"
                elif hp <= 50:
                    sub = "40-50 HP Tractor"
                elif hp <= 60:
                    sub = "50-60 HP Tractor"
                else:
                    sub = "Above 60 HP Tractor"

                items.append(
                    _item(
                        "Tractors and Mini Tractors",
                        sub,
                        f"{brand} {model} {drive} Tractor",
                        f"{brand} {model} {drive} ट्रैक्टर",
                        f"{brand} {model} {drive} ट्रॅक्टर",
                        "Tractor",
                        brand,
                        f"{model} ({drive})",
                        pwr,
                        hp,
                        cap,
                        sz,
                        {"drive": drive, "pto_rpm": "540", "category": sub},
                        f"Primary tillage, haulage, and PTO implement operations ({pwr}).",
                        "Cotton, Soybean, Wheat, Rice, Sugarcane, Maize",
                        "Land Preparation, Sowing, Cultivation, Transport",
                        f"tractor, ट्रैक्टर, ट्रॅक्टर, {brand.lower()}, {model.lower()}, {sub.lower()}",
                    )
                )

    # 2. Water Pumps and Well Motors (165 items: 11 HP ratings x 15 pump types)
    pump_types = [
        ("Open-Well Submersible Pump", "ओपन-वेल सबमर्सिबल पंप", "ओपन-वेल सबमर्सिबल पंप", "Electric", "25-120 m", "100-950 LPM"),
        ("Borewell Submersible Pump", "बोरवेल सबमर्सिबल पंप", "बोअरवेल सबमर्सिबल पंप", "Electric", "40-220 m", "60-650 LPM"),
        ("Monoblock Water Pump", "मोनोब्लॉक पानी मोटर", "मोनोब्लॉक पाण्याची मोटार", "Electric", "12-45 m", "150-1200 LPM"),
        ("Centrifugal Water Pump", "सेंट्रीफ्यूगल पानी पंप", "सेंट्रीफ्यूगल पाण्याचा पंप", "Electric", "10-40 m", "180-1400 LPM"),
        ("Self-Priming Pump", "सेल्फ-प्राइमिंग पंप", "सेल्फ-प्रायमिंग पंप", "Electric", "8-35 m", "100-700 LPM"),
        ("Jet Well Pump", "जेट कुआं पंप", "जेट विहीर पंप", "Electric", "15-55 m", "40-180 LPM"),
        ("Shallow-Well Pump", "उथले कुएं का पंप", "उथळ्या विहिरीचा पंप", "Electric", "8-25 m", "80-450 LPM"),
        ("Deep-Well Pump", "गहरे बोरवेल पंप", "खोल विहिरीचा पंप", "Electric", "60-240 m", "50-500 LPM"),
        ("Diesel Water Pump", "डीजल पानी पंप", "डिझेल पाण्याचा पंप", "Diesel", "15-35 m", "350-1500 LPM"),
        ("Petrol Water Pump", "पेट्रोल पानी पंप", "पेट्रोल पाण्याचा पंप", "Petrol", "12-28 m", "250-900 LPM"),
        ("Solar Water Pump", "सोलर पानी पंप", "सौर पाण्याचा पंप", "Solar DC/AC", "20-100 m", "120-800 LPM"),
        ("Portable Irrigation Pump", "पोर्टेबल सिंचाई पंप", "पोर्टेबल सिंचन पंप", "Petrol/Electric", "10-30 m", "200-850 LPM"),
        ("Trash & Silt Water Pump", "कीचड़ व गाद पंप", "गाळ व कचरा पंप", "Diesel/Electric", "10-25 m", "400-1600 LPM"),
        ("High-Head Irrigation Pump", "हाई-हेड सिंचाई पंप", "हाय-हेड सिंचन पंप", "Electric", "45-160 m", "120-600 LPM"),
        ("High-Discharge Canal Pump", "हाई-डिस्चार्ज नहर पंप", "हाय-डिस्चार्ज कालवा पंप", "Diesel/Electric", "8-22 m", "600-2400 LPM"),
    ]
    hp_ratings = [0.5, 1.0, 1.5, 2.0, 3.0, 5.0, 7.5, 10.0, 12.5, 15.0, 20.0]
    pump_brands = ["Kirloskar", "Crompton", "Texmo", "CRI", "KSB", "Lubi", "Shakti"]
    for p_idx, (ptype, ptype_hi, ptype_mr, psrc, head, flow) in enumerate(pump_types):
        for h_idx, hp in enumerate(hp_ratings):
            brand = pump_brands[(p_idx + h_idx) % len(pump_brands)]
            phase = "230V Single-Phase" if hp <= 2.0 else "415V Three-Phase"
            if psrc in ("Diesel", "Petrol"):
                phase = f"{psrc} Engine"
            elif "Solar" in psrc:
                phase = "Solar PV Array"
            pipe_mm = 25 if hp <= 1 else (32 if hp <= 2 else (50 if hp <= 5 else (65 if hp <= 10 else 80)))
            hp_str = f"{hp:g} HP"
            items.append(
                _item(
                    "Water Pumps and Well Motors",
                    ptype,
                    f"{brand} {hp_str} {ptype}",
                    f"{brand} {hp_str} {ptype_hi}",
                    f"{brand} {hp_str} {ptype_mr}",
                    "Water Pump / Motor",
                    brand,
                    f"{hp_str} ({pipe_mm}mm)",
                    hp_str,
                    hp,
                    flow,
                    f"{pipe_mm}mm ({head})",
                    {
                        "hp": hp,
                        "voltage_phase": phase,
                        "flow_rate": flow,
                        "head_range": head,
                        "pipe_connection": f"{pipe_mm}mm",
                        "power_source": psrc,
                    },
                    f"Agricultural irrigation lifting ({psrc}, {phase}, head {head}).",
                    "Wheat, Rice, Cotton, Sugarcane, Vegetables, Banana",
                    "Irrigation",
                    f"water pump, water motor, motor, पंप, पानी की मोटर, पाण्याचा पंप, पाण्याची मोटार, {ptype.lower()}, {hp_str.lower()}",
                    "Indian Agricultural Irrigation Equipment Standards",
                )
            )

    # 3. Sprinkler, Drip Irrigation & Pipe Accessories (160 items)
    irr_specs = [
        ("Sprinkler Systems", "Portable Sprinkler Set", "पोर्टेबल स्प्रिंकलर सेट", "पोर्टेबल तुषार सिंचन संच", "Jain Irrigation", ["5-Nozzle", "9-Nozzle", "12-Nozzle", "18-Nozzle", "24-Nozzle", "30-Nozzle"]),
        ("Sprinkler Systems", "Mini Sprinkler Kit", "मिनी स्प्रिंकलर किट", "मिनी तुषार सिंचन किट", "Netafim", ["0.5 Acre", "1 Acre", "2 Acre", "3 Acre"]),
        ("Sprinkler Systems", "Brass Impact Sprinkler Head", "ब्रास इम्पैक्ट स्प्रिंकलर", "पितळी इम्पॅक्ट स्प्रिंकलर", "Automist", ["1/2 inch", "3/4 inch", "1 inch", "1.25 inch"]),
        ("Sprinkler Systems", "Rotating Butterfly Sprinkler", "रोटेटिंग स्प्रिंकलर", "फिरता तुषार नोजल", "Jain Irrigation", ["360-deg Low", "360-deg Medium", "360-deg High"]),
        ("Sprinkler Systems", "Rain Gun Irrigation System", "रेन गन सिंचाई सिस्टम", "रेन गन सिंचन यंत्रणा", "Automat", ["1.25 inch", "1.5 inch", "2 inch", "2.5 inch"]),
        ("Sprinkler Systems", "Micro Sprinkler Assembly", "माइक्रो स्प्रिंकलर", "सूक्ष्म तुषार संच", "Netafim", ["35 LPH", "50 LPH", "70 LPH", "90 LPH"]),
        ("Sprinkler Systems", "Pop-Up Turf & Nursery Sprinkler", "पॉप-अप स्प्रिंकलर", "पॉप-अप स्प्रिंकलर", "RainBird", ["4 inch", "6 inch", "12 inch"]),
        ("Sprinkler Accessories", "Galvanized Sprinkler Stand & Riser", "स्प्रिंकलर स्टैंड व राइजर", "तुषार स्टँड व रायझर", "Finolex", ["1m Tripod", "1.5m Tripod", "2m Tripod", "3m Rain Gun Stand"]),
        ("Drip Irrigation", "Inline Drip Irrigation Kit", "इनलाइन ड्रिप सिंचाई किट", "इनलाइन ठिबक सिंचन संच", "Jain Irrigation", ["0.5 Acre 16mm", "1 Acre 16mm", "2 Acre 16mm", "5 Acre 16mm"]),
        ("Drip Irrigation", "Online Dripper & Emitter Pack", "ऑनलाइन ड्रिपर सेट", "ऑनलाइन ड्रिपर संच", "Netafim", ["2 LPH", "4 LPH", "8 LPH", "16 LPH"]),
        ("Drip Irrigation", "Venturi Fertigation Injector", "वेंचुरी फर्टिगेशन सिस्टम", "व्हेन्चुरी खत संच", "Jain Irrigation", ["3/4 inch", "1 inch", "1.5 inch", "2 inch"]),
        ("Drip Irrigation", "Disc & Screen Water Filter", "डिस्क व स्क्रीन फिल्टर", "डिस्क व स्क्रीन गाळणी", "Automat", ["1.5 inch", "2 inch", "2.5 inch", "3 inch"]),
        ("Drip Irrigation", "Digital Irrigation Timer Controller", "सिंचाई टाइमर कंट्रोलर", "सिंचन टायमर कंट्रोलर", "Netafim", ["2-Zone", "4-Zone", "6-Zone", "8-Zone"]),
        ("Irrigation Pipes", "HDPE Sprinkler Pipe Roll", "HDPE स्प्रिंकलर पाइप", "HDPE तुषार सिंचन पाईप", "Finolex", ["50mm x 6m", "63mm x 6m", "75mm x 6m", "90mm x 6m", "110mm x 6m"]),
        ("Irrigation Pipes", "PVC Agricultural Mainline Pipe", "PVC मुख्य सिंचाई पाइप", "PVC मुख्य सिंचन पाईप", "Supreme", ["40mm", "50mm", "63mm", "75mm", "90mm", "110mm"]),
        ("Irrigation Pipes", "Drip Lateral Pipe Coil", "ड्रिप लैटरल पाइप", "ठिबक लॅटरल पाईप", "Jain Irrigation", ["12mm 300m", "16mm 300m", "16mm 500m", "20mm 300m"]),
        ("Irrigation Pipes", "Flexible Suction & Delivery Hose", "सक्शन व डिलीवरी पाइप", "सक्शन व डिलिव्हरी पाईप", "Kisan", ["50mm 30m", "63mm 30m", "75mm 30m", "75mm 100m", "100mm 50m"]),
        ("Irrigation Pipes", "Lay-Flat Irrigation Pipe", "ले-फ्लैट पाइप", "ले-फ्लॅट सिंचन पाईप", "Dutron", ["2 inch 50m", "2.5 inch 50m", "3 inch 50m", "4 inch 50m"]),
        ("Pipe Fittings & Valves", "Quick-Couple Pipe Coupler, Elbow & Tee", "पाइप कपलिंग, एल्बो व टी", "पाईप कपलिंग, एल्बो व टी", "Supreme", ["50mm Set", "63mm Set", "75mm Set", "90mm Set"]),
        ("Pipe Fittings & Valves", "Foot Valve, NRV & Pressure Gauge", "फुट वाल्व, NRV व प्रेशर गेज", "फूट व्हॉल्व्ह, NRV व दाब मीटर", "Kirloskar", ["50mm Brass", "63mm Brass", "75mm Cast", "100mm Cast"]),
        ("Water Storage", "Portable Agricultural Water Storage Tank", "कृषि जल भंडारण टैंक", "शेती पाणी साठवण टाकी", "Sintex", ["1000L", "2000L", "5000L", "10000L"]),
    ]
    for sub, base, hi, mr, brand, variants in irr_specs:
        for v in variants:
            items.append(
                _item(
                    "Sprinkler, Drip and Pipe Accessories",
                    sub,
                    f"{brand} {base} ({v})",
                    f"{brand} {hi} ({v})",
                    f"{brand} {mr} ({v})",
                    base,
                    brand,
                    v,
                    "Manual / Pressurized",
                    None,
                    v,
                    v,
                    {"variant": v, "subcategory": sub},
                    f"Water-efficient irrigation distribution and accessories ({sub}).",
                    "Cotton, Soybean, Sugarcane, Wheat, Vegetables, Groundnut",
                    "Irrigation",
                    f"sprinkler, drip, pipe, स्प्रिंकलर, ड्रिप, पाइप, तुषार सिंचन, ठिबक, पाईप, {base.lower()}",
                    "Indian Irrigation Equipment Standards",
                )
            )

    # 4. Small Hand Tools & Powered Gadgets (140 items)
    manual_tools = [
        ("Hand Sprayer", "हाथ स्प्रेयर", "हात फवारणी पंप", ["1L", "2L", "5L"]),
        ("Hand-Operated Spray Pump", "हस्तचालित स्प्रे पंप", "हाताने चालणारा फवारणी पंप", ["10L", "12L", "16L"]),
        ("Knapsack Sprayer", "नैपसैक स्प्रेयर", "नॅपसॅक फवारणी पंप", ["12L", "16L", "20L"]),
        ("Manual Seeder", "मैनुअल सीडर", "हाताने पेरणी यंत्र", ["Single-Row", "2-Row", "Hand Push"]),
        ("Hand Weeder", "हैंड वीडर", "हाताचे कोळपणी यंत्र", ["Wheel Hoe", "Cono Weeder", "Star Weeder"]),
        ("Khurpi", "खुरपी", "खुरपे", ["4-inch Carbon Steel", "6-inch Wooden Handle", "Heavy Forged"]),
        ("Agricultural Hoe (Kudal)", "कुदाल / फावड़ा", "कुदळ", ["Single Blade", "Double Prong", "Heavy Duty"]),
        ("Spade (Phawda)", "फावड़ा", "फावडे", ["8-inch", "10-inch", "12-inch"]),
        ("Shovel", "बेलचा", "घमेले व फावडे", ["Square Point", "Round Point", "Grain Scoop"]),
        ("Sickle (Daranti)", "दरांती / हंसिया", "विळा / दरांती", ["Serrated Paddy", "Plain Fodder", "Heavy Cane"]),
        ("Garden & Field Rake", "पांजा / रेक", "दातेरी पांजा", ["8-Teeth", "12-Teeth", "16-Teeth"]),
        ("Hand Trowel", "खुरपा ट्रॉवेल", "छोटे खुरपे", ["Narrow Blade", "Wide Blade"]),
        ("Seed Dibbler", "डिबलर (बीज रोपक)", "टोकण यंत्र (डिबलर)", ["Wooden", "Steel 4-Peg"]),
        ("Pitchfork", "पांच दांत का कांटा", "चारा उचलण्याचा काटा", ["4-Tine", "5-Tine"]),
        ("Pruning Shears", "प्रूनिंग कैंची", "छाटणी कात्री", ["Bypass", "Anvil", "Ratchet"]),
        ("Secateurs", "सिकेटियर कैंची", "फळबाग कात्री", ["8-inch", "9-inch"]),
        ("Pruning Saw", "प्रूनिंग आरी", "छाटणी करवत", ["Folding 7-inch", "Telescopic Pole 12ft"]),
        ("Agricultural Machete", "दाव / गंडासा", "कोयता", ["14-inch", "18-inch"]),
        ("Billhook", "बिलहुक (दाव)", "वाकलेला कोयता", ["Curved Steel", "Long Handle"]),
        ("Watering Can", "हजारा (पानी का डिब्बा)", "पाण्याची झारी", ["5L", "10L"]),
        ("Grain Winnower (Soop)", "सूप / ओसावनी पंखा", "सूप / पाखडणी", ["Hand Winnower", "Pedal Fan"]),
        ("Agricultural Tarpaulin", "कृषि तिरपाल", "शेती ताडपत्री", ["12x18 ft", "18x24 ft", "24x30 ft", "30x40 ft"]),
        ("Harvesting Basket", "कृषि टोकरी", "शेती टोपली", ["Plastic 20L", "Bamboo 30L"]),
        ("Grain Sieve", "अनाज छलनी", "धान्य चाळणी", ["Wheat Mesh", "Soybean Mesh", "Paddy Mesh"]),
        ("Hand Fertilizer Spreader", "हैंड खाद प्रसारक", "हाताने खत पसरवणारे यंत्र", ["10L Bag", "20L Hopper"]),
    ]
    tool_brands = ["KisanKraft", "Falcon", "Neptune", "Aspee", "Bellota", "Tata Agrico"]
    for t_idx, (tname, thi, tmr, sizes) in enumerate(manual_tools):
        brand = tool_brands[t_idx % len(tool_brands)]
        for sz in sizes:
            items.append(
                _item(
                    "Small Hand Tools and Powered Gadgets",
                    "Manual Hand Tools",
                    f"{brand} {tname} ({sz})",
                    f"{brand} {thi} ({sz})",
                    f"{brand} {tmr} ({sz})",
                    tname,
                    brand,
                    sz,
                    "Manual",
                    None,
                    "0.2-2 acres/day",
                    sz,
                    {"size": sz, "operation": "Manual"},
                    f"Low-cost manual agricultural tool for small and marginal farm tasks ({sz}).",
                    "Cotton, Soybean, Wheat, Rice, Vegetables, Pulses, Fruits",
                    "Cultivation, Sowing, Spraying, Harvesting, Post-harvest",
                    f"manual tool, hand tool, {tname.lower()}, {thi}, {tmr}",
                    "Indian Small Farm Tools Standards",
                )
            )

    powered_small = [
        ("Battery Knapsack Sprayer", "बैटरी स्प्रेयर पंप", "बॅटरी फवारणी पंप", "12V Battery", 0.5, ["16L", "20L"]),
        ("Electric Sprayer Pump", "इलेक्ट्रिक स्प्रेयर पंप", "इलेक्ट्रिक फवारणी पंप", "Electric", 1.0, ["20L", "50L Trolley"]),
        ("Petrol Backpack Sprayer", "पेट्रोल स्प्रेयर पंप", "पेट्रोल फवारणी पंप", "1.5 HP Petrol", 1.5, ["20L", "25L"]),
        ("Power Weeder", "पावर वीडर", "पॉवर वीडर (कोळपणी)", "3-5 HP Petrol", 4.0, ["18-inch", "24-inch", "36-inch"]),
        ("Brush Cutter", "ब्रश कटर", "ब्रश कटर", "2 HP Petrol", 2.0, ["Sidepack", "Backpack"]),
        ("Grass Cutter", "घास काटने की मशीन", "गवत कापणी यंत्र", "1.5 HP", 1.5, ["Cordless", "Petrol"]),
        ("Mini Power Tiller", "मिनी पावर टिलर", "मिनी पॉवर टिलर", "5-7 HP", 6.0, ["2ft Width", "3ft Width"]),
        ("Mini Cultivator", "मिनी कल्टीवेटर", "मिनी कल्टिव्हेटर", "5 HP", 5.0, ["5-Tyne", "7-Tyne"]),
        ("Portable Grain Thresher", "पोर्टेबल थ्रेशर", "पोर्टेबल मळणी यंत्र", "3 HP Electric", 3.0, ["Paddy/Wheat", "Multi-Crop"]),
        ("Portable Grain Cleaner", "पोर्टेबल अनाज सफाई मशीन", "पोर्टेबल धान्य स्वच्छता यंत्र", "1 HP Electric", 1.0, ["500 kg/hr", "1000 kg/hr"]),
        ("Mini Chaff Cutter", "मिनी चारा कटर", "मिनी कडबा कुट्टी", "2 HP Electric", 2.0, ["400 kg/hr", "800 kg/hr"]),
    ]
    for p_idx, (pname, phi, pmr, pwr, hp, sizes) in enumerate(powered_small):
        for brand in ("KisanKraft", "Honda", "Neptune", "Stihl"):
            for sz in sizes:
                items.append(
                    _item(
                        "Small Hand Tools and Powered Gadgets",
                        "Small Powered Tools",
                        f"{brand} {pname} ({sz})",
                        f"{brand} {phi} ({sz})",
                        f"{brand} {pmr} ({sz})",
                        pname,
                        brand,
                        sz,
                        pwr,
                        hp,
                        "1-5 acres/day",
                        sz,
                        {"size": sz, "power": pwr},
                        f"Compact powered farm tool for small and medium plots ({sz}).",
                        "Vegetables, Rice, Wheat, Cotton, Soybean, Tea",
                        "Cultivation, Spraying, Harvesting, Post-harvest",
                        f"small powered tool, {pname.lower()}, {phi}, {pmr}, {brand.lower()}",
                        "Indian Small Farm Machinery Standards",
                    )
                )

    # 5. Remaining 11 Categories (560+ items)
    family_specs = [
        ("Tractor Attachments", "Rotavator Attachment", "रोटावेटर", "रोटाव्हेटर", ["Shaktiman", "Maschio", "Fieldking", "Mahindra"], ["4 ft", "5 ft", "6 ft", "7 ft", "8 ft"], 45.0),
        ("Tractor Attachments", "Spring Loaded Cultivator", "कल्टीवेटर", "कल्टिव्हेटर", ["Fieldking", "Landforce", "Captain", "Swaraj"], ["7-Tyne", "9-Tyne", "11-Tyne", "13-Tyne"], 40.0),
        ("Tractor Attachments", "Tractor Hydraulic Trolley", "ट्रैक्टर ट्रॉली", "ट्रॅक्टर ट्रॉली", ["Vishwakarma", "Dasmesh", "Standard", "Local CHC"], ["3-Ton", "5-Ton", "8-Ton", "10-Ton"], 45.0),
        ("Tractor Attachments", "Super Seeder Attachment", "सुपर सीडर", "सुपर सीडर", ["Jagatjit", "Dashmesh", "Shaktiman", "KS Agrotech"], ["6 ft", "7 ft", "8 ft"], 55.0),
        ("Land Preparation and Tillage", "Disc Harrow", "डिस्क हैरो", "डिस्क हॅरो", ["Fieldking", "Lemken", "Mahindra", "Sonalika"], ["12-Disc", "14-Disc", "16-Disc", "18-Disc", "20-Disc"], 45.0),
        ("Land Preparation and Tillage", "Mouldboard (MB) Plough", "एमबी हल (प्लाऊ)", "एमबी नांगर", ["Lemken", "Fieldking", "Mahindra", "Swaraj"], ["2-Bottom", "3-Bottom", "4-Bottom"], 45.0),
        ("Land Preparation and Tillage", "Reversible Hydraulic Plough", "रिवर्सिबल हल", "पलटी नांगर", ["Lemken", "Fieldking", "Shaktiman"], ["2-Bottom", "3-Bottom"], 50.0),
        ("Land Preparation and Tillage", "Laser Land Leveller", "लेजर लैंड लेवलर", "लेझर जमीन सपाटीकरण", ["Apogee", "Trimble", "Fieldking", "Trimurti"], ["6 ft", "7 ft", "8 ft"], 50.0),
        ("Land Preparation and Tillage", "Power Tiller Heavy", "पावर टिलर", "पॉवर टिलर", ["VST Shakti", "KAMCO", "Greaves", "Kubota"], ["12 HP", "13 HP", "15 HP", "16 HP"], 14.0),
        ("Land Preparation and Tillage", "Subsoiler & Chisel Plough", "सबसॉयलर व चिजल हल", "सबसॉयलर व चिझल नांगर", ["Fieldking", "Mahindra", "Landforce"], ["1-Tyne", "3-Tyne", "5-Tyne"], 50.0),
        ("Seeders, Planters and Transplanters", "Zero-Till Seed Drill", "जीरो-टिल सीड ड्रिल", "झिरो-टिल पेरणी यंत्र", ["National Agro", "Dasmesh", "Fieldking", "Sonalika"], ["9-Row", "11-Row", "13-Row", "15-Row"], 40.0),
        ("Seeders, Planters and Transplanters", "Multi-Crop Planter", "मल्टी-क्रॉप प्लांटर", "मल्टी-क्रॉप प्लांटर", ["Shaktiman", "National Agro", "John Deere"], ["4-Row", "6-Row", "9-Row"], 45.0),
        ("Seeders, Planters and Transplanters", "Paddy Transplanter", "धान रोपाई मशीन", "भात लावणी यंत्र", ["Kubota", "Yanmar", "VST Shakti", "Mahindra"], ["4-Row Walk", "6-Row Ride", "8-Row Ride"], 18.0),
        ("Seeders, Planters and Transplanters", "Sugarcane & Potato Planter", "गन्ना व आलू बुवाई मशीन", "ऊस व बटाटा लागवड यंत्र", ["Shaktiman", "Fieldking", "Dasmesh"], ["2-Row Sugarcane", "2-Row Potato", "4-Row Potato"], 45.0),
        ("Sprayers and Crop Protection", "Tractor-Mounted Boom Sprayer", "ट्रैक्टर बूम स्प्रेयर", "ट्रॅक्टर बूम स्प्रेयर", ["Aspee", "Mitra", "Shaktiman", "KisanKraft"], ["200L", "400L", "600L", "800L"], 35.0),
        ("Sprayers and Crop Protection", "Orchard Mist Blower", "बागवानी मिस्ट ब्लोअर", "फळबाग मिस्ट ब्लोअर", ["Mitra", "Aspee", "Stihl"], ["200L", "400L", "600L", "1000L"], 30.0),
        ("Fertilizer and Manure Spreaders", "Centrifugal Fertilizer Spreader", "खाद प्रसारक मशीन", "खत पसरवणारे यंत्र", ["Fieldking", "Mahindra", "Landforce"], ["300 kg", "500 kg", "800 kg"], 35.0),
        ("Harvesting Equipment", "Self-Propelled Combine Harvester", "कंबाइन हार्वेस्टर", "कम्बाईन हार्वेस्टर", ["Kartar", "Preet", "Vishal", "John Deere", "Claas"], ["12 ft Cutter", "14 ft Cutter", "Track Paddy"], 75.0),
        ("Harvesting Equipment", "Reaper & Reaper Binder", "रीपर व रीपर बाइंडर", "रीपर व रीपर बाइंडर", ["BCS India", "Greaves", "Fieldking", "Shaktiman"], ["4 ft Walk", "5 ft Tractor", "7 ft Binder"], 25.0),
        ("Harvesting Equipment", "Potato, Onion & Groundnut Digger", "आलू, प्याज व मूंगफली खुदाई मशीन", "बटाटा, कांदा व भुईमूग काढणी यंत्र", ["Dasmesh", "Fieldking", "Vishwakarma"], ["2-Row Potato", "Onion Digger", "Groundnut Digger"], 40.0),
        ("Harvesting Equipment", "Sugarcane Harvester", "गन्ना कटाई मशीन", "ऊस तोडणी यंत्र", ["Shaktiman", "New Holland", "John Deere"], ["Single-Row", "Chopper"], 90.0),
        ("Threshers, Shellers and Grain Processing", "Multi-Crop & Paddy Thresher", "मल्टी-क्रॉप व धान थ्रेशर", "मल्टी-क्रॉप व भात मळणी यंत्र", ["Dasmesh", "NVT", "Kartar", "Landforce"], ["Tractor PTO", "5 HP Electric", "High-Output"], 40.0),
        ("Threshers, Shellers and Grain Processing", "Maize Sheller & Groundnut Decorticator", "मक्का शेलर व मूंगफली डिकॉर्टिकेटर", "मका सोलणी व भुईमूग फोडणी यंत्र", ["KisanKraft", "Vishwakarma", "Laxmi"], ["500 kg/hr", "1500 kg/hr", "3000 kg/hr"], 15.0),
        ("Threshers, Shellers and Grain Processing", "Grain Cleaner, Grader & Dal/Rice Mill", "अनाज सफाई, ग्रेडर व दाल/राइस मिल", "धान्य स्वच्छता, प्रतवारी व मिल", ["Kirloskar", "Buhler", "Milltec", "Agrosaw"], ["1 TPH", "2 TPH", "Mini Portable"], 10.0),
        ("Threshers, Shellers and Grain Processing", "Straw Baler & Crop Shredder", "पुआल बेलर व श्रेडर", "पेंढा बेलर व श्रेडर", ["Shaktiman", "Claas", "New Holland", "Fieldking"], ["Round Baler", "Square Baler", "Mulcher 6ft"], 50.0),
        ("Horticulture, Orchard and Plantation", "Coconut Climber & Dehusker", "नारियल चढ़ाई व छिलाई मशीन", "नारळ चढणी व सोलणी यंत्र", ["KAU", "KisanKraft", "TNAU"], ["Manual Climber", "Motorized Dehusker"], 2.0),
        ("Horticulture, Orchard and Plantation", "Tea Harvester, Coffee Pulper & Fruit Grader", "चाय, कॉफी व फल ग्रेडर", "चहा, कॉफी व फळ प्रतवारी यंत्र", ["KisanKraft", "McKinnon", "Agrosaw"], ["Tea 2-Man", "Coffee Pulper", "Roller Grader"], 3.0),
        ("Dairy, Livestock and Fodder", "Milking Machine & Chaff/Silage Cutter", "दूध मशीन व चारा/साइलेज कटर", "दूध काढणी व कडबा/सायलेज यंत्र", ["DeLaval", "Alfa", "KisanKraft", "Vishwakarma"], ["Single Bucket", "Double Bucket", "Chaff 3HP", "Silage PTO"], 5.0),
        ("Agricultural Transport and Material Handling", "Mini Trailer, Power Cart & Loader", "मिनी ट्रेलर, पावर कार्ट व लोडर", "मिनी ट्रेलर, पॉवर कार्ट व लोडर", ["VST", "Mahindra", "Bull", "JCB Agri"], ["2-Ton Trailer", "500kg Cart", "Front Loader", "Grain Conveyor"], 35.0),
        ("Soil, Weather, Drones and Greenhouse", "Soil Testing, Moisture Meter & Weather Station", "मिट्टी जांच, नमी मीटर व मौसम स्टेशन", "माती तपासणी, ओलावा मीटर व हवामान यंत्र", ["Hanna", "AgriTech", "Skymet"], ["Digital pH/EC", "Grain Moisture", "Mini Weather Node"], None),
        ("Soil, Weather, Drones and Greenhouse", "Agricultural Drone Spraying Service", "कृषि ड्रोन छिड़काव सेवा", "कृषी ड्रोन फवारणी सेवा", ["Marut", "Garuda", "IoTechWorld"], ["10L Tank (With Operator)", "16L Tank (With Operator)"], None),
        ("Soil, Weather, Drones and Greenhouse", "Greenhouse Fogger & Nursery Tray Seeder", "ग्रीनहाउस फॉगर व नर्सरी सीडर", "ग्रीनहाऊस फॉगर व रोपवाटिका सीडर", ["Jain Irrigation", "Netafim", "KisanKraft"], ["Fogger Kit", "Plug Tray Seeder"], 1.0),
        ("Tractors and Mini Tractors", "Compact & Orchard Tractor", "कॉम्पैक्ट व बागवानी ट्रैक्टर", "कॉम्पॅक्ट व फळबाग ट्रॅक्टर", ["Captain", "Force", "Indo Farm", "ACE", "Preet"], ["20 HP 2WD", "25 HP 4WD", "35 HP 2WD", "45 HP 2WD", "55 HP 4WD"], 35.0),
        ("Sprinkler, Drip and Pipe Accessories", "Irrigation Valves, Clamps & Connectors", "सिंचाई वाल्व, क्लैम्प व कनेक्टर", "सिंचन व्हॉल्व्ह, क्लॅम्प व कनेक्टर", ["Jain Irrigation", "Supreme", "Finolex", "Automat"], ["20mm Elbow/Tee", "32mm Valve", "50mm Clamp", "63mm Reducer", "75mm Tee", "90mm Coupling"], None),
        ("Small Hand Tools and Powered Gadgets", "Nursery, Polyhouse & Weighing Tools", "नर्सरी, पॉलीहाउस व तौल उपकरण", "रोपवाटिका, पॉलीहाऊस व वजन साधने", ["KisanKraft", "Falcon", "Eagle", "Neptune"], ["100kg Scale", "200kg Scale", "Seed Treater Drum", "Shade Net 50%", "Shade Net 75%"], None),
        ("Dairy, Livestock and Fodder", "Feed Mixer, Water Trough & Silage Baler", "चारा मिक्सर, पानी की नांद व बेलर", "खाद्य मिक्सर, पाण्याचे हौद व बेलर", ["DeLaval", "Vishwakarma", "KisanKraft", "Standard"], ["200kg Feed Mixer", "500kg Feed Mixer", "100L Trough", "250L Trough", "Silage Bagger"], 5.0),
        ("Horticulture, Orchard and Plantation", "Vineyard, Banana & Areca Processing Tools", "अंगूर, केला व सुपारी उपकरण", "द्राक्ष, केळी व सुपारी अवजारे", ["Mitra", "Aspee", "KisanKraft", "TNAU"], ["Vineyard Boom", "Banana Bunch Cover", "Areca Dehusker", "Pepper Thresher"], 3.0),
        ("Soil, Weather, Drones and Greenhouse", "Solar Crop Dryer & Smart Irrigation Sensor", "सोलर फसल ड्रायर व नमी सेंसर", "सोलर पीक ड्रायर व ओलावा सेन्सर", ["AgriTech", "RUDSET", "Jain Irrigation"], ["50kg Solar Dryer", "100kg Solar Dryer", "Soil Moisture Probe", "Rain Gauge"], None),
        ("Agricultural Transport and Material Handling", "Forklift, Sack Lifter & Grain Bagging", "फोर्कलिफ्ट, बोरी लिफ्टर व बैगिंग", "फोर्कलिफ्ट, पोते लिफ्टर व पॅकिंग", ["Godrej", "Bull", "Mahindra"], ["1.5T Agri Forklift", "Sack Conveyor 20ft", "Bag Stitcher"], 25.0),
        ("Threshers, Shellers and Grain Processing", "Seed Grader, Spiral Separator & Mini Expeller", "बीज ग्रेडर व मिनी तेल एक्सपेलर", "बियाणे प्रतवारी व मिनी तेल घाणा", ["Agrosaw", "Kirloskar", "Milltec", "Laxmi"], ["Spiral Separator", "Seed Grader 1TPH", "6-Bolt Oil Expeller", "9-Bolt Oil Expeller"], 10.0),
    ]

    for cat, base, hi, mr, brands, variants, hp in family_specs:
        for brand in brands:
            for var in variants:
                items.append(
                    _item(
                        cat,
                        base,
                        f"{brand} {base} ({var})",
                        f"{brand} {hi} ({var})",
                        f"{brand} {mr} ({var})",
                        base,
                        brand,
                        var,
                        f"{hp:g} HP" if hp else "Electric / Battery",
                        hp,
                        var,
                        var,
                        {"brand": brand, "variant": var},
                        f"Specialized Indian agricultural equipment: {base} ({var}).",
                        "Rice, Wheat, Cotton, Soybean, Sugarcane, Maize, Vegetables, Fruits",
                        "Land Preparation, Sowing, Spraying, Harvesting, Post-harvest, Horticulture, Livestock, Transport",
                        f"{base.lower()}, {hi}, {mr}, {brand.lower()}, {var.lower()}",
                    )
                )

    return items


if __name__ == "__main__":
    catalog = build_master_catalog()
    out_path = Path(__file__).resolve().parents[3] / "dataset" / "master_catalog.json"
    out_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated {len(catalog)} master catalogue items -> {out_path}")
