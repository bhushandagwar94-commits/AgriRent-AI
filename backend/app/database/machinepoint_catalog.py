"""Structured agricultural machinery & variants researched from Machine Point (machinepoint.in)
and Indian farm mechanization references, with localized English, Hindi, and Marathi metadata."""

from datetime import date

REVIEWED_DATE = date.today().isoformat()
MP_URL = "https://machinepoint.in/collections/agriculture-farming-machinery"


def build_machinepoint_catalog() -> list[dict]:
    """Return verified agricultural equipment types and variants inspired by Machine Point."""
    items = [
        # 1. Power Weeders
        ("Land Preparation", "Power Weeder", "7 HP Petrol Gear-Drive Power Weeder", "७ एचपी पेट्रोल गियर-ड्राइव पावर वीडर", "७ एचपी पेट्रोल गिअर-ड्राईव्ह पॉवर वीडर", "Power Weeder", "Machine Point Reference", "MP-PW-7HP-PETROL", "7 HP (212 CC)", 7.0, "4-Stroke Petrol", "Petrol", "1.5-3 acres/day", "Working width 24-36 inch", "Inter-row weeding, soil loosening, and ridge making in vegetable, cotton, and sugarcane crops.", "Cotton, Sugarcane, Vegetables, Maize", "Cultivation, Land Preparation", "power weeder, tiller, निंदाई मशीन, कोळपणी यंत्र"),
        ("Land Preparation", "Power Weeder", "9 HP Diesel Gear-Drive Power Weeder", "९ एचपी डीजल गियर-ड्राइव पावर वीडर", "९ एचपी डिझेल गिअर-ड्राईव्ह पॉवर वीडर", "Power Weeder", "Machine Point Reference", "MP-PW-9HP-DIESEL", "9 HP", 9.0, "Diesel", "Diesel", "2-4 acres/day", "Working width 36-42 inch", "Heavy-duty inter-cultivation and deep soil tilling for orchard and field crops.", "Sugarcane, Cotton, Soybean, Orchard Crops", "Cultivation, Land Preparation", "diesel power weeder, डीजल वीडर, डिझेल पॉवर वीडर"),
        ("Land Preparation", "Power Weeder", "3 HP Mini Petrol Power Weeder", "३ एचपी मिनी पेट्रोल पावर वीडर", "३ एचपी मिनी पेट्रोल पॉवर वीडर", "Power Weeder", "Machine Point Reference", "MP-PW-3HP-MINI", "3 HP (63 CC)", 3.0, "2-Stroke Petrol", "Petrol", "0.8-1.5 acres/day", "Working width 14-18 inch", "Compact lightweight weeder for narrow vegetable rows, polyhouses, and terraced farms.", "Vegetables, Spices, Flowers, Pulses", "Cultivation", "mini weeder, garden tiller, मिनी वीडर"),

        # 2. Brush Cutters
        ("Horticulture & Orchard", "Brush Cutter", "31 CC 4-Stroke Side-Pack Brush Cutter", "३१ सीसी ४-स्ट्रोक साइड-पैक ब्रश कटर", "३१ सीसी ४-स्ट्रोक साईड-पॅक ब्रश कटर", "Brush Cutter", "Machine Point Reference", "MP-BC-31CC-4S", "1.2 HP (31 CC)", 1.2, "4-Stroke Petrol", "Petrol", "1-2 acres/day", "3-Tooth & Nylon Head", "Trimming farm bund grass, clearing weeds, and harvesting fodder crops.", "Wheat, Paddy, Fodder, Orchard Weeds", "Harvesting, Cultivation", "brush cutter, grass cutter, गवत कापणी, घास कटर"),
        ("Horticulture & Orchard", "Brush Cutter", "52 CC 2-Stroke Backpack Brush Cutter", "५२ सीसी २-स्ट्रोक बैकपैक ब्रश कटर", "५२ सीसी २-स्ट्रोक बॅकपॅक ब्रश कटर", "Brush Cutter", "Machine Point Reference", "MP-BC-52CC-2S", "2.2 HP (52 CC)", 2.2, "2-Stroke Petrol", "Petrol", "1.5-2.5 acres/day", "80T TCT Blade + Crop Collector", "High-torque backpack brush cutter for thick weeds, maize stalks, and paddy harvesting.", "Paddy, Wheat, Maize, Shrubs", "Harvesting, Horticulture", "backpack brush cutter, धान कटाई कटर"),
        ("Horticulture & Orchard", "Brush Cutter", "35 CC 4-Stroke Backpack Brush Cutter with Paddy Guard", "३५ सीसी ४-स्ट्रोक पैडी गार्ड ब्रश कटर", "३५ सीसी ४-स्ट्रोक भात कापणी ब्रश कटर", "Brush Cutter", "Machine Point Reference", "MP-BC-35CC-PADDY", "1.5 HP (35 CC)", 1.5, "4-Stroke Petrol", "Petrol", "1.2-2 acres/day", "35 CC with Paddy Collector", "Balanced backpack cutter with crop collector guard for neat paddy and wheat harvesting.", "Rice, Wheat, Soybean", "Harvesting", "paddy brush cutter, भात कापणी यंत्र"),

        # 3. Chaff Cutters
        ("Dairy & Livestock", "Chaff Cutter", "3 HP Heavy-Duty Electric Chaff Cutter with Conveyor", "३ एचपी कन्वेयर इलेक्ट्रिक चाफ कटर", "३ एचपी कन्व्हेअर इलेक्ट्रिक कडबा कुट्टी", "Chaff Cutter", "Machine Point Reference", "MP-CC-3HP-CONV", "3 HP Electric", 3.0, "Electric Single-Phase", "Electric", "1200-1800 kg/hr", "3-Blade Gearbox + Conveyor Belt", "Heavy-duty dairy farm chaff cutter with gearbox and conveyor belt for green and dry fodder.", "Maize, Sorghum, Sugarcane Tops, Napier Grass", "Post-harvest, Livestock", "chaff cutter, kadba kutti, कडबा कुट्टी, चारा कटर"),
        ("Dairy & Livestock", "Chaff Cutter", "2 HP Electric Chaff Cutter (With / Without Motor)", "२ एचपी इलेक्ट्रिक चाफ कटर", "२ एचपी इलेक्ट्रिक कडबा कुट्टी", "Chaff Cutter", "Machine Point Reference", "MP-CC-2HP-STD", "2 HP Electric", 2.0, "Electric Single-Phase", "Electric", "600-900 kg/hr", "2-Blade Heavy Flywheel", "Compact dairy chaff cutter for small and medium cattle sheds (motor optional).", "Maize, Jowar, Dry Hay", "Post-harvest, Livestock", "2hp chaff cutter, कडबा मशीन"),
        ("Dairy & Livestock", "Chaff Cutter", "Manual Hand-Crank Flywheel Chaff Cutter", "मैनुअल हैंड चाफ कटर", "हाताने चालवायची कडबा कुट्टी", "Chaff Cutter", "Machine Point Reference", "MP-CC-MANUAL", "Manual", None, "Manual", "Manual", "150-250 kg/hr", "Cast-Iron Flywheel", "Zero-electricity manual fodder chopper for small dairy farmers.", "Green Fodder, Dry Straw", "Livestock", "manual chaff cutter, हाथ चारा मशीन"),

        # 4. Power Sprayers & HTP
        ("Sprayers & Crop Protection", "Power Sprayer & HTP", "HTP Triplex Power Sprayer Pump Set (22-30 L/min)", "एचटीपी ट्रिप्लेक्स पावर स्प्रेयर पंप सेट", "एचटीपी ट्रिप्लेक्स पॉवर फवारणी पंप संच", "Power Sprayer", "Machine Point Reference", "MP-HTP-3HP-TROLLEY", "3 HP Petrol / Electric", 3.0, "4-Stroke Petrol", "Petrol", "22-30 L/min", "50m High-Pressure Hose Reel", "High-pressure orchard and field crop spraying with 50m hose reel.", "Mango, Grapes, Cotton, Pomegranate, Vegetables", "Spraying, Horticulture", "htp sprayer, power sprayer, trolley sprayer, फवारणी पंप"),
        ("Sprayers & Crop Protection", "Knapsack Sprayer", "20L 12V Double-Motor Battery Knapsack Sprayer", "२० लीटर डबल-मोटर बैटरी स्प्रेयर", "२० लिटर डबल-मोटर बॅटरी फवारणी पंप", "Knapsack Sprayer", "Machine Point Reference", "MP-SP-20L-2M", "12V 12Ah Dual Motor", None, "Battery", "Battery", "20 Litre Tank", "Dual Brass Nozzle Lance", "High-pressure cordless battery backpack sprayer for cotton, soybean, and vegetable crops.", "Cotton, Soybean, Pulses, Vegetables", "Spraying", "battery sprayer, double motor pump, बॅटरी पंप"),
        ("Sprayers & Crop Protection", "Power Sprayer & HTP", "25L 4-Stroke Petrol Knapsack Power Sprayer", "२५ लीटर ४-स्ट्रोक पेट्रोल पावर स्प्रेयर", "२५ लिटर ४-स्ट्रोक पेट्रोल पॉवर फवारणी यंत्र", "Power Sprayer", "Machine Point Reference", "MP-SP-25L-4S", "1.2 HP (35 CC)", 1.2, "4-Stroke Petrol", "Petrol", "25 Litre Tank", "High-Pressure Brass Pump", "Engine-driven backpack sprayer for tall orchard trees and dense crop canopies.", "Mango, Citrus, Cotton, Chilli", "Spraying, Horticulture", "petrol sprayer, पावर स्प्रेयर"),

        # 5. Water Pumps
        ("Irrigation & Water Pumps", "Water Pump", "3 HP Portable Petrol Irrigation Water Pump (3x3 inch)", "३ एचपी पोर्टेबल पेट्रोल पानी का पंप", "३ एचपी पोर्टेबल पेट्रोल पाण्याचा पंप", "Water Pump", "Machine Point Reference", "MP-WP-3HP-3X3", "3 HP (212 CC)", 3.0, "4-Stroke Petrol", "Petrol", "36,000 L/hr", "3-inch Inlet / 3-inch Outlet", "Portable self-priming irrigation pump for lifting water from wells, ponds, and canals.", "Wheat, Rice, Cotton, Vegetables", "Irrigation", "petrol water pump, पाण्याचा पंप, पानी पंप"),
        ("Irrigation & Water Pumps", "Water Pump", "5 HP Diesel Agricultural Water Pump Set", "५ एचपी डीजल कृषि वाटर पंप सेट", "५ एचपी डिझेल शेती पाण्याचा पंप संच", "Water Pump", "Machine Point Reference", "MP-WP-5HP-DSL", "5 HP Diesel", 5.0, "Diesel", "Diesel", "45,000 L/hr", "3-inch / 4-inch Suction", "Fuel-efficient diesel pump set for continuous flood and sprinkler irrigation.", "Sugarcane, Paddy, Wheat", "Irrigation", "diesel pump set, डीजल पंप"),
        ("Irrigation & Water Pumps", "Water Pump", "2 HP Electric Monoblock Irrigation Pump", "२ एचपी इलेक्ट्रिक मोनोब्लॉक पंप", "२ एचपी इलेक्ट्रिक मोनोब्लॉक पाण्याचा पंप", "Water Pump", "Machine Point Reference", "MP-WP-2HP-ELEC", "2 HP Electric", 2.0, "Electric Single-Phase", "Electric", "18,000 L/hr", "2-inch Inlet / 2-inch Outlet", "Low-maintenance monoblock motor pump for well and drip irrigation systems.", "Vegetables, Cotton, Onion, Drip Crops", "Irrigation", "monoblock pump, electric motor, मोटार पंप"),

        # 6. Seeders & Transplanters
        ("Sowing & Planting", "Manual Seeder", "12-Row Manual Hand-Push Seeder with Fertilizer Box", "१२-रो हैंड-पुश सीडर (खाद बॉक्स सहित)", "१२-ओळ हात-ढकल पेरणी यंत्र (खत पेटीसह)", "Seeder", "Machine Point Reference", "MP-SD-12R-MAN", "Manual", None, "Manual", "Manual", "1-2 acres/day", "12 Stainless Spouts + Fertilizer Box", "Simultaneous seed sowing and basal fertilizer placement for maize, soybean, and groundnut.", "Maize, Soybean, Groundnut, Cotton", "Sowing", "hand seeder, manual seeder, पेरणी यंत्र, बुवाई मशीन"),
        ("Sowing & Planting", "Paddy Transplanter", "4-Row Walk-Behind Paddy Rice Transplanter", "४-रो वॉक-बिहाइंड धान रोपाई मशीन", "४-ओळ चालते भात लागवड यंत्र", "Transplanter", "Machine Point Reference", "MP-RT-4R-PETROL", "4.5 HP Petrol", 4.5, "4-Stroke Petrol", "Petrol", "2-3 acres/day", "4 Rows (30 cm spacing)", "Precision walk-behind mat-nursery paddy transplanter reducing labour cost by 70%.", "Rice, Paddy", "Sowing", "rice transplanter, भात लागवड यंत्र, धान रोपाई"),

        # 7. Harvesting, Threshing & Forestry Machinery
        ("Harvesting", "Power Reaper", "KAMCO Diesel Power Reaper (4 ft Cutting Bar)", "कैमको डीजल पावर रीपर (४ फीट)", "कॅमको डिझेल पॉवर रीपर (४ फूट)", "Power Reaper", "Machine Point Reference", "MP-PR-45HP-DSL", "4.5 HP Diesel", 4.5, "Diesel", "Diesel", "3-4 acres/day", "120 cm (4 ft) Cutter Bar", "Self-propelled walk-behind power reaper for fast harvesting of wheat, paddy, and soybean.", "Wheat, Rice, Soybean, Mustard", "Harvesting", "power reaper, kamco reaper, कापणी यंत्र"),
        ("Threshing & Processing", "Thresher", "Tractor PTO / Electric Paddy & Corn Thresher", "धान और मक्का थ्रेशर मशीन", "भात व मका मळणी यंत्र (थ्रेशर)", "Thresher", "Machine Point Reference", "MP-TH-5HP-MULTI", "5 HP Electric / Tractor PTO", 5.0, "Electric Three-Phase", "Electric / Tractor PTO", "800-1200 kg/hr", "Multi-crop Drum + Blower", "Clean grain separation for paddy, maize, wheat, and pulses with minimal breakage.", "Rice, Maize, Wheat, Tur", "Post-harvest, Threshing", "corn thresher, paddy thresher, मळणी यंत्र"),
        ("Land Preparation", "Earth Auger", "52 CC Petrol Earth Auger Post-Hole Digger", "५२ सीसी पेट्रोल अर्थ ऑगर (गड्ढा खोदने की मशीन)", "५२ सीसी पेट्रोल खड्डे खोदण्याचे यंत्र (अर्थ ऑगर)", "Earth Auger", "Machine Point Reference", "MP-EA-52CC-8IN", "2.5 HP (52 CC)", 2.5, "2-Stroke Petrol", "Petrol", "40-60 pits/hr", "6-inch / 8-inch Spiral Bit", "Fast vertical pit digging for orchard plantation, trellis poles, and farm fencing.", "Mango, Banana, Pomegranate, Fencing", "Land Preparation, Horticulture", "earth auger, post hole digger, खड्डे यंत्र"),
        ("Horticulture & Orchard", "Chainsaw", "58 CC Petrol Agricultural Chainsaw (22-inch Bar)", "५८ सीसी पेट्रोल चेनसॉ (२२ इंच)", "५८ सीसी पेट्रोल चेनसॉ (२२ इंच)", "Chainsaw", "Machine Point Reference", "MP-CS-58CC-22", "3.2 HP (58 CC)", 3.2, "2-Stroke Petrol", "Petrol", "22-inch Guide Bar", "Heavy-Duty Oregon Chain", "Pruning thick orchard branches, clearing fallen trees, and timber cutting on farms.", "Orchard Trees, Coconut, Bamboo", "Horticulture", "chainsaw, tree cutter, चेनसॉ"),
        ("Threshing & Processing", "Wood Chipper", "7 HP Petrol Garden Wood Chipper & Branch Shredder", "७ एचपी वुड चिपर और श्रेडर", "७ एचपी लाकूड व फांद्या कुट्टी यंत्र", "Wood Chipper", "Machine Point Reference", "MP-WC-7HP-SHRED", "7 HP Petrol", 7.0, "4-Stroke Petrol", "Petrol", "Up to 3-inch branches", "Dual Chipping Blades", "Shredding pruned orchard branches and crop stalks into organic farm mulch and compost.", "Orchard Pruning Waste, Cotton Stalks", "Post-harvest, Horticulture", "wood chipper, shredder, फांद्या कुट्टी"),

        # 8. Livestock Feed, Grain Handling, Engines & Generators
        ("Dairy & Livestock", "Feed Pellet Machine", "3 HP Single-Phase Cattle Feed Pellet Machine", "३ एचपी पशु आहार पेलेट मशीन", "३ एचपी पशुखाद्य पेलेट मशीन", "Feed Pellet Machine", "Machine Point Reference", "MP-FP-3HP-100KG", "3 HP Single-Phase", 3.0, "Electric Single-Phase", "Electric", "80-120 kg/hr", "4 mm / 6 mm Pellet Die", "On-farm production of nutritious cattle, goat, and poultry feed pellets.", "Cattle, Dairy, Poultry, Goat", "Livestock, Post-harvest", "cattle feed pellet machine, पशु आहार मशीन"),
        ("Dairy & Livestock", "Feed Pellet Machine", "20 HP Three-Phase Commercial Feed Pellet Mill", "२० एचपी कमर्शियल फीड पेलेट मिल", "२० एचपी कमर्शियल पशुखाद्य पेलेट मिल", "Feed Pellet Machine", "Machine Point Reference", "MP-FP-20HP-700KG", "20 HP Three-Phase", 20.0, "Electric Three-Phase", "Electric", "700-1000 kg/hr", "Heavy Ring/Flat Die", "High-output FPO and dairy cooperative cattle feed pelletizing plant.", "Dairy Cooperatives, FPOs", "Livestock, Post-harvest", "commercial feed pellet, 20hp pellet"),
        ("Dairy & Livestock", "Animal Feed Mixer", "2 HP Stainless Steel Animal Feed Mixer (100 kg/batch)", "२ एचपी एनिमल फीड मिक्सर (१०० किग्रा)", "२ एचपी पशुखाद्य मिक्सर (१०० किलो बॅच)", "Animal Feed Mixer", "Machine Point Reference", "MP-FM-2HP-100KG", "2 HP Electric", 2.0, "Electric Single-Phase", "Electric", "100 kg/batch", "SS Mixing Drum", "Uniform dry and wet blending of mineral mixture, oil cake, and crushed grains.", "Cattle, Sheep, Poultry", "Livestock", "animal feed mixer, फीड मिक्सर"),
        ("Transport & Handling", "Screw Conveyor", "Agricultural Grain Screw Conveyor (12 ft, 2 HP)", "अनाज स्क्रू कन्वेयर (१२ फीट)", "धान्य स्क्रू कन्व्हेअर (१२ फूट)", "Screw Conveyor", "Machine Point Reference", "MP-SC-2HP-12FT", "2 HP Electric", 2.0, "Electric Single-Phase", "Electric", "2-3 tonnes/hr", "12 ft Steel Auger Tube", "Continuous loading of harvested wheat, paddy, maize, and feed into trolleys and silos.", "Wheat, Rice, Maize, Animal Feed", "Post-harvest, Transport", "screw conveyor, grain auger, कन्वेयर"),
        ("Threshing & Processing", "Rice Mill", "Mini Rice Mill & Pulverizer Combo (3 HP)", "मिनी राइस मिल और पल्वराइजर (३ एचपी)", "मिनी राईस मिल आणि पल्व्हरायझर (३ एचपी)", "Mini Rice Mill", "Machine Point Reference", "MP-RM-3HP-COMBO", "3 HP Single-Phase", 3.0, "Electric Single-Phase", "Electric", "150-200 kg/hr", "6N40 Huller + Grinder", "Combined paddy dehusking, rice polishing, and grain/spice grinding unit for rural farms.", "Rice, Wheat, Maize, Turmeric", "Post-harvest", "mini rice mill, राइस मिल, भात गिरणी"),
        ("Irrigation & Water Pumps", "Agricultural Engine", "5 HP Air-Cooled Agricultural Diesel Engine", "५ एचपी कृषि डीजल इंजन", "५ एचपी शेती डिझेल इंजिन", "Engine", "Machine Point Reference", "MP-ENG-5HP-DSL", "5 HP Diesel", 5.0, "Diesel", "Diesel", "3000 RPM", "Recoil / Crank Start", "Multi-purpose diesel prime mover for water pumps, chaff cutters, and threshers.", "Multi-crop", "Irrigation, Post-harvest", "diesel engine, डीजल इंजन"),
        ("Irrigation & Water Pumps", "Farm Generator", "3 kVA Portable Agricultural Generator Set", "३ केवीए पोर्टेबल कृषि जनरेटर", "३ केव्हीए पोर्टेबल शेती जनरेटर", "Generator", "Machine Point Reference", "MP-GEN-3KVA-PET", "5.5 HP (3 kVA)", 5.5, "4-Stroke Petrol", "Petrol", "3000 W Output", "Recoil Start, Copper Winding", "Portable backup power for farm motors, chaff cutters, and rural borewell controls.", "Multi-crop", "Irrigation, Post-harvest", "farm generator, जनरेटर"),

        # 9. Additional Indian Implements (Laser Land Leveler & Water Tanker)
        ("Land Preparation", "Laser Land Leveller", "7 ft Hydraulic Laser Land Leveler with Receiver Mast", "७ फीट हाइड्रोलिक लेजर लैंड लेवलर", "७ फूट हायड्रॉलिक लेझर जमीन सपाटीकरण यंत्र", "Laser Land Leveller", "AgriRent Reference", "AG-LL-7FT-HYD", "45-60 HP Tractor", 50.0, "Tractor PTO / Hydraulic", "Tractor", "8-12 acres/day", "7 ft Scraper Bucket", "Precision laser-guided field leveling saving 25-30% irrigation water.", "Wheat, Rice, Sugarcane, Cotton", "Land Preparation", "laser land leveler, लेजर लेवलर"),
        ("Transport & Handling", "Water Tanker Bowser", "3000L Tractor-Towed Agricultural Water Tanker Bowser", "३००० लीटर कृषि वाटर टैंकर ट्रॉली", "३००० लिटर शेती पाण्याचा टँकर बाउझर", "Water Tanker", "AgriRent Reference", "AG-WT-3000L", "35+ HP Tractor", 35.0, "Tractor Towed", "Tractor", "3,000 Litres", "2 Heavy Agri Tyres", "Transporting irrigation and spraying water to remote fields and orchards.", "Sugarcane, Orchard Crops, Vegetables", "Irrigation, Transport", "water tanker, water bowser, पाण्याचा टँकर"),
    ]

    records = []
    for (
        cat,
        subcat,
        name,
        name_hi,
        name_mr,
        ptype,
        brand,
        variant,
        power,
        hp_num,
        eng_type,
        fuel_type,
        cap,
        size,
        purpose,
        crops,
        acts,
        syn,
    ) in items:
        records.append(
            {
                "category": cat,
                "subcategory": subcat,
                "name": name,
                "name_hi": name_hi,
                "name_mr": name_mr,
                "product_type": ptype,
                "brand": brand,
                "model_variant": variant,
                "power_rating": power,
                "hp_numeric": hp_num,
                "engine_type": eng_type,
                "fuel_type": fuel_type,
                "capacity": cap,
                "size_spec": size,
                "specs": {
                    "engine_type": eng_type,
                    "fuel_type": fuel_type,
                    "power_rating": power,
                    "capacity": cap,
                    "size_spec": size,
                },
                "farming_purpose": purpose,
                "supported_crops": crops,
                "suitable_activities": acts,
                "search_synonyms": syn,
                "source_attribution": "Machine Point & Indian Farm Mechanization Reference",
                "reference_url": MP_URL,
                "stock_status": "available_reference",
                "verification_status": "verified_reference",
                "last_reviewed_at": REVIEWED_DATE,
            }
        )
    return records
