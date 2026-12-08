"""Intent detection and agricultural entity extraction (EN, HI, MR)."""

from __future__ import annotations

import re
from datetime import date

KEYWORD_TO_SEARCH: list[tuple[list[str], str, str | None]] = [
    (["water pump", "water motor", "submersible", "monoblock", "solar pump", "पंप", "मोटर", "मोटार", "पाण्याचा पंप", "पानी का पंप"], "pump", "Irrigation"),
    (["drip", "ठिबक", "टपक", "सिंचन"], "drip", "Irrigation"),
    (["sprinkler", "तुषार", "फव्वारा"], "sprinkler", "Irrigation"),
    (["sprayer", "knapsack", "boom sprayer", "drone", "फवारणी", "स्प्रेयर", "छिड़काव", "कीटकनाशक"], "sprayer", "Spraying Equipment"),
    (["rotavator", "रोटावेटर", "रोटाव्हेटर"], "rotavator", "Land Preparation"),
    (["cultivator", "कल्टीवेटर", "कल्टिव्हेटर", "कुळव"], "cultivator", "Land Preparation"),
    (["plough", "plow", "mb plough", "नांगर", "हल"], "plough", "Land Preparation"),
    (["power tiller", "tiller", "पॉवर टिलर", "टिलर"], "tiller", "Tractors"),
    (["seed drill", "planter", "transplanter", "पेरणी", "बुवाई", "लागवड"], "seed", "Sowing and Planting"),
    (["harvester", "reaper", "combine", "कापणी", "हार्वेस्टर", "कटाई"], "harvester", "Harvesting"),
    (["thresher", "sheller", "chaff cutter", "मळणी", "थ्रेशर", "कडबा कुट्टी"], "thresher", "Threshing and Processing"),
    (["fertilizer", "spreader", "खत", "खाद"], "spreader", "Tractor Attachments"),
    (["milking", "dairy", "livestock", "chaff", "दूध", "दुग्ध", "पशु", "चारा"], "milking", "Dairy and Livestock"),
    (["sickle", "hoe", "spade", "khurpi", "hand tool", "खुरपी", "कोयता", "फावडा", "विळा", "औजार", "अवजारे"], "sickle", "Small Tools and Gadgets"),
    (["trailer", "trolley", "ट्रॉली", "ट्रेलर"], "trailer", "Transport and Handling"),
    (["tractor", "ट्रॅक्टर", "ट्रैक्टर"], "tractor", "Tractors"),
]

CROP_ALIASES: dict[str, str] = {
    "cotton": "Cotton", "kapas": "Cotton", "कापूस": "Cotton", "कपास": "Cotton",
    "soybean": "Soybean", "soya": "Soybean", "सोयाबीन": "Soybean",
    "wheat": "Wheat", "गहू": "Wheat", "गेहूं": "Wheat",
    "rice": "Rice", "paddy": "Paddy", "धान": "Paddy", "भात": "Paddy",
    "sugarcane": "Sugarcane", "ऊस": "Sugarcane", "गन्ना": "Sugarcane",
    "tur": "Tur (Pigeon Pea)", "toor": "Tur (Pigeon Pea)", "तूर": "Tur (Pigeon Pea)",
    "maize": "Maize", "corn": "Maize", "मका": "Maize", "मक्का": "Maize",
    "onion": "Onion", "कांदा": "Onion", "प्याज": "Onion",
    "gram": "Gram (Chana)", "chana": "Gram (Chana)", "हरभरा": "Gram (Chana)", "चना": "Gram (Chana)",
}

ACTIVITY_ALIASES: dict[str, str] = {
    "land preparation": "Land Preparation", "ploughing": "Land Preparation", "tillage": "Land Preparation", "नांगरणी": "Land Preparation", "जुताई": "Land Preparation",
    "sowing": "Sowing", "planting": "Sowing", "पेरणी": "Sowing", "बुवाई": "Sowing",
    "spraying": "Spraying", "फवारणी": "Spraying", "छिड़काव": "Spraying",
    "irrigation": "Irrigation", "सिंचन": "Irrigation", "सिंचाई": "Irrigation",
    "harvesting": "Harvesting", "कापणी": "Harvesting", "कटाई": "Harvesting",
    "threshing": "Threshing", "मळणी": "Threshing",
}


def extract_search_term(lower: str) -> tuple[str | None, str | None]:
    for terms, kw, cat_group in KEYWORD_TO_SEARCH:
        if any(term in lower for term in terms):
            return kw, cat_group
    return None, None


def extract_hp(lower: str) -> float | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:hp|एचपी)", lower)
    return float(m.group(1)) if m else None


def extract_acres(lower: str) -> float | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:acre|acres|एकड़|एकर)", lower)
    return float(m.group(1)) if m else None


def extract_budget(lower: str) -> float | None:
    m = re.search(r"(?:under|below|max|budget|rs|₹|रुपये|पर्यंत|खाली)\s*(\d{2,6})", lower)
    if m:
        return float(m.group(1))
    m2 = re.search(r"(\d{3,5})\s*(?:per day|/day|rs|₹|रुपये)", lower)
    return float(m2.group(1)) if m2 else None


def extract_duration_days(lower: str) -> int | None:
    m = re.search(r"(\d+)\s*(?:day|days|दिन|दिवस)", lower)
    if m:
        return max(1, int(m.group(1)))
    m_wk = re.search(r"(\d+)\s*(?:week|weeks|सप्ताह|आठवडा)", lower)
    if m_wk:
        return max(1, int(m_wk.group(1)) * 7)
    m_mo = re.search(r"(\d+)\s*(?:month|months|महीने|महिने)", lower)
    if m_mo:
        return max(1, int(m_mo.group(1)) * 30)
    return None


def extract_dates(text: str) -> tuple[date | None, date | None]:
    found = re.findall(r"\b(20\d{2}-\d{2}-\d{2})\b", text)
    if len(found) >= 2:
        try:
            d1 = date.fromisoformat(found[0])
            d2 = date.fromisoformat(found[1])
            return (d1, d2) if d2 >= d1 else (d2, d1)
        except ValueError:
            return None, None
    return None, None


def extract_ids(text: str) -> list[int]:
    return [int(x) for x in re.findall(r"#?(\d+)\b", text) if 1 <= int(x) <= 100000]


def detect_intent(lower: str) -> str:
    if any(k in lower for k in ["my booking", "booking status", "track booking", "माझी बुकिंग", "मेरी बुकिंग", "बुकिंग स्थिति"]):
        return "booking_status"
    if any(k in lower for k in ["compare", "difference", "vs", "तुलना", "फरक", "अंतर"]):
        return "compare"
    if any(k in lower for k in ["calculate", "cost", "total rent", "estimate", "rental price for", "किती खर्च", "कितना खर्च", "भाडे किती"]):
        return "calculate_price"
    if any(k in lower for k in ["book ", "reserve", "confirm booking", "बुक करा", "बुक करें", "किराए पर लेना"]):
        return "book_equipment"
    if any(k in lower for k in ["how to use", "maintenance", "safety", "uses of", "guide", "देखभाल", "कसे वापरावे", "कैसे इस्तेमाल"]):
        return "farming_guidance"
    if any(k in lower for k in ["recommend", "suggest", "सुझाव", "शिफारस", "best for"]):
        return "recommend"
    kw, _ = extract_search_term(lower)
    if kw or any(k in lower for k in ["find", "search", "show", "price", "rent", "available", "खोजें", "दाखवा", "दिखाएं", "पाहिजे", "चाहिए", "हवा", "हवी"]):
        return "search"
    return "greeting"
