"""AgriRent Farmer Assistant chat API backed by real equipment DB, catalogue, and ML engine."""

import re
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.ml.recommendation import recommend_equipment
from app.models.models import (
    Equipment,
    EquipmentCatalogItem,
    EquipmentCategory,
    User,
)

router = APIRouter(prefix="/api/assistant", tags=["Farmer Assistant"])


class ChatMessageItem(BaseModel):
    role: str
    content: str


class AssistantChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    lang: str = "en"
    history: list[ChatMessageItem] = []
    context: dict[str, Any] | None = None


class AssistantEquipmentCard(BaseModel):
    id: int
    source: str  # "rental" | "catalog"
    name: str
    category: str
    price_per_day: float | None = None
    pricing_unit: str | None = None
    location: str | None = None
    is_available: bool | None = None
    is_demo: bool = False
    url: str
    match_score: float | None = None
    reason: str | None = None


class AssistantActionLink(BaseModel):
    label: str
    url: str


class AssistantChatResponse(BaseModel):
    reply: str
    lang: str
    results: list[AssistantEquipmentCard] = []
    actions: list[AssistantActionLink] = []
    follow_up_suggestions: list[str] = []
    context: dict[str, Any] = {}


# Multilingual keyword maps (English, Hindi, Marathi + Maharashtra local terms)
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

STATE_NAMES = [
    "Maharashtra", "Punjab", "Haryana", "Uttar Pradesh", "Madhya Pradesh",
    "Gujarat", "Rajasthan", "Karnataka", "Telangana", "Andhra Pradesh",
    "Tamil Nadu", "Bihar", "West Bengal", "Odisha", "Chhattisgarh",
]

MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "pump_q1": "Sure! Is it for a well or a borewell?",
        "pump_q2": "Got it ({source}). What approximate motor capacity (e.g., 3 HP, 5 HP, 7.5 HP) are you looking for, or would you like me to help you choose?",
        "booking_help": (
            "To rent equipment on AgriRent AI:\n"
            "1. Open any equipment from Browse Equipment or AI Recommendations.\n"
            "2. Select your Start Date and End Date (and optional Operator if available).\n"
            "3. Sign in as a Farmer and click Confirm Booking.\n"
            "4. Track approval status anytime in your Farmer Dashboard. Note: Bookings are only confirmed once approved by the owner."
        ),
        "found_rentals": "Here are {count} matching equipment listing(s) from AgriRent AI:",
        "found_catalog": "Here are matching items from our 1,000+ Indian Equipment Catalogue (reference specifications, not live owner bookings):",
        "no_results": "I couldn't find an exact match for that query right now. You can browse all equipment or run our AI Recommendation tool for crop-based matching.",
        "ml_intro": "Based on our ML recommendation engine ({crop}, {acres} acres, {activity}), here are the top matches:",
        "ml_empty": "No rental listings matched those exact constraints, so try widening your budget or exploring the full equipment list.",
        "price_note_mixed": "Note: Verified owner listings are live rentals; sample/catalogue items are shown for reference.",
        "greeting": "Namaste! Welcome to AgriRent AI. Tell me what crop, farming work, or equipment (tractor, water pump, sprayer, rotavator, drip kit, hand tools) you need.",
    },
    "hi": {
        "pump_q1": "ज़रूर! क्या आपको यह कुएं (well) के लिए चाहिए या बोरवेल (borewell) के लिए?",
        "pump_q2": "समझ गया ({source})। आपको लगभग कितने HP की मोटर चाहिए (जैसे 3 HP, 5 HP, 7.5 HP), या क्या मैं चुनने में आपकी मदद करूँ?",
        "booking_help": (
            "AgriRent AI पर उपकरण किराए पर लेने की प्रक्रिया:\n"
            "1. 'उपकरण खोजें' या 'AI सुझाव' से कोई उपकरण चुनें।\n"
            "2. अपनी शुरुआती और अंतिम तारीख चुनें।\n"
            "3. किसान खाते से लॉगिन करके 'बुकिंग कन्फर्म करें' पर क्लिक करें।\n"
            "4. किसान डैशबोर्ड में स्थिति देखें। बुकिंग मालिक की मंज़ूरी के बाद ही कन्फर्म होती है।"
        ),
        "found_rentals": "AgriRent AI पर आपके लिए {count} उपयुक्त उपकरण मिले हैं:",
        "found_catalog": "हमारे 1,000+ भारतीय उपकरण कैटलॉग से संबंधित विकल्प (केवल जानकारी के लिए):",
        "no_results": "इस खोज के लिए अभी सटीक उपकरण नहीं मिला। कृपया सभी उपकरण देखें या AI सुझाव का उपयोग करें।",
        "ml_intro": "हमारे ML सुझाव इंजन ({crop}, {acres} एकड़, {activity}) के अनुसार सर्वोत्तम उपकरण:",
        "ml_empty": "इन शर्तों पर अभी कोई उपकरण उपलब्ध नहीं मिला, कृपया बजट बढ़ाकर या सभी उपकरण देखकर प्रयास करें।",
        "price_note_mixed": "नोट: सत्यापित मालिकों की लिस्टिंग वास्तविक किराए के लिए हैं; कैटलॉग/नमूना आइटम केवल संदर्भ के लिए हैं।",
        "greeting": "नमस्ते! AgriRent AI में आपका स्वागत है। बताएं आपको किस फसल, खेती के काम या उपकरण (ट्रैक्टर, पानी का पंप, स्प्रेयर, रोटावेटर, ड्रिप किट) की आवश्यकता है?",
    },
    "mr": {
        "pump_q1": "नक्कीच! तुम्हाला हा पंप विहिरीसाठी (well) हवा आहे की बोअरवेलसाठी (borewell)?",
        "pump_q2": "ठीक आहे ({source})। तुम्हाला अंदाजे किती HP ची मोटर हवी आहे (उदा. 3 HP, 5 HP, 7.5 HP), की मी योग्य पर्याय निवडायला मदत करू?",
        "booking_help": (
            "AgriRent AI वर अवजारे भाड्याने घेण्याची प्रक्रिया:\n"
            "1. 'अवजारे पहा' किंवा 'AI शिफारस' मधून योग्य अवजार निवडा.\n"
            "2. सुरुवातीची आणि शेवटची तारीख निवडा.\n"
            "3. शेतकरी खात्यातून लॉगिन करून 'बुकिंग कन्फर्म करा' वर क्लिक करा.\n"
            "4. शेतकरी डॅशबोर्डवर स्थिती पहा. मालकाच्या मंजुरीनंतरच बुकिंग पक्की होते."
        ),
        "found_rentals": "AgriRent AI वर तुमच्यासाठी {count} उपयुक्त अवजारे सापडली आहेत:",
        "found_catalog": "आमच्या 1,000+ भारतीय अवजारे कॅटलॉगमधील संबंधित पर्याय (माहितीसाठी):",
        "no_results": "सध्या या शोधासाठी नेमके अवजार सापडले नाही. कृपया सर्व अवजारे पहा किंवा AI शिफारस वापरा.",
        "ml_intro": "आमच्या ML शिफारस प्रणालीप्रमाणे ({crop}, {acres} एकर, {activity}) सर्वोत्तम पर्याय:",
        "ml_empty": "या अटींनुसार सध्या अवजार उपलब्ध नाही. कृपया बजेट वाढवून किंवा सर्व अवजारे पाहून प्रयत्न करा.",
        "price_note_mixed": "टीप: सत्यापित मालकांच्या लिस्टिंग प्रत्यक्ष भाड्यासाठी आहेत; कॅटलॉग/नमुना नोंदी केवळ माहितीसाठी आहेत.",
        "greeting": "नमस्कार! AgriRent AI मध्ये स्वागत आहे. तुम्हाला कोणत्या पिकासाठी, शेतीच्या कामासाठी किंवा अवजारासाठी (ट्रॅक्टर, पाण्याचा पंप, फवारणी यंत्र, रोटाव्हेटर, ठिबक संच) मदत हवी आहे?",
    },
}


def _t(lang: str, key: str, **kwargs: Any) -> str:
    bundle = MESSAGES.get(lang, MESSAGES["en"])
    text = bundle.get(key, MESSAGES["en"].get(key, ""))
    return text.format(**kwargs) if kwargs else text


def _localize_name(obj: Any, lang: str) -> str:
    if lang == "hi" and getattr(obj, "name_hi", None):
        return obj.name_hi
    if lang == "mr" and getattr(obj, "name_mr", None):
        return obj.name_mr
    return obj.name


def _extract_search_intent(text_lower: str) -> tuple[str | None, str | None]:
    for terms, query_kw, cat_group in KEYWORD_TO_SEARCH:
        if any(term in text_lower for term in terms):
            return query_kw, cat_group
    return None, None


def _extract_hp(text_lower: str) -> float | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:hp|एचपी)", text_lower)
    return float(m.group(1)) if m else None


def _extract_budget(text_lower: str) -> float | None:
    m = re.search(r"(?:under|below|max|budget|rs|₹|रुपये|पर्यंत|खाली)\s*(\d{3,5})", text_lower)
    if m:
        return float(m.group(1))
    return None


def _extract_acres(text_lower: str) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:acre|acres|एकड़|एकर)", text_lower)
    return float(m.group(1)) if m else 3.0


@router.post("/chat", response_model=AssistantChatResponse)
def farmer_assistant_chat(payload: AssistantChatRequest, db: Session = Depends(get_db)):
    """Grounded AI Farmer Assistant powered by live equipment DB, catalogue, and ML engine."""
    lang = payload.lang if payload.lang in {"en", "hi", "mr"} else "en"
    msg = payload.message.strip()
    lower = msg.lower()
    ctx = dict(payload.context or {})

    # 1. Handle multi-turn Water Pump follow-up flow
    if ctx.get("pending_topic") == "water_pump":
        if any(w in lower for w in ["well", "कुआं", "विहीर", "borewell", "bore", "बोरवेल", "बोअरवेल"]):
            source = "borewell" if any(b in lower for b in ["bore", "बोर", "बोअर"]) else "well"
            ctx["water_source"] = source
            ctx["pending_topic"] = "water_pump_hp"
            return AssistantChatResponse(
                reply=_t(lang, "pump_q2", source=source),
                lang=lang,
                follow_up_suggestions=(
                    ["3 HP", "5 HP", "7.5 HP", "Help me choose"]
                    if lang == "en"
                    else ["3 HP", "5 HP", "7.5 HP", "चुनने में मदद करें"]
                    if lang == "hi"
                    else ["3 HP", "5 HP", "7.5 HP", "निवडायला मदत करा"]
                ),
                context=ctx,
            )

    if ctx.get("pending_topic") == "water_pump_hp":
        hp = _extract_hp(lower)
        ctx.pop("pending_topic", None)
        query_term = "submersible" if ctx.get("water_source") == "borewell" else "pump"
        return _search_equipment_and_catalog(db, lang, query_term, "Irrigation", hp=hp, context=ctx)

    # Trigger water pump follow-up if user asks generally for a water pump without HP/well/borewell
    if (
        any(k in lower for k in ["water pump", "water motor", "पाण्याचा पंप", "पानी का पंप", "पंप चाहिए", "पंप हवा"])
        and not _extract_hp(lower)
        and not any(w in lower for w in ["well", "borewell", "विहीर", "कुआं", "बोअरवेल", "बोरवेल"])
    ):
        ctx["pending_topic"] = "water_pump"
        return AssistantChatResponse(
            reply=_t(lang, "pump_q1"),
            lang=lang,
            follow_up_suggestions=(
                ["For my well", "For borewell"]
                if lang == "en"
                else ["कुएं के लिए", "बोरवेल के लिए"]
                if lang == "hi"
                else ["विहिरीसाठी", "बोअरवेलसाठी"]
            ),
            context=ctx,
        )

    # 2. Booking Help Intent
    if any(k in lower for k in ["how to book", "booking", "book equipment", "बुकिंग", "बुक कसे", "कैसे बुक"]):
        return AssistantChatResponse(
            reply=_t(lang, "booking_help"),
            lang=lang,
            actions=[
                AssistantActionLink(label="Browse Equipment", url="/equipment"),
                AssistantActionLink(label="Farmer Dashboard", url="/farmer"),
            ],
            context=ctx,
        )

    # 3. ML Recommendation Intent
    detected_crop = next((v for k, v in CROP_ALIASES.items() if k in lower), None)
    detected_activity = next((v for k, v in ACTIVITY_ALIASES.items() if k in lower), None)
    wants_recommend = any(k in lower for k in ["recommend", "suggest", "सुझाव", "शिफारस", "best for"]) or (
        detected_crop is not None and detected_activity is not None
    )

    if wants_recommend:
        crop = detected_crop or "Cotton"
        activity = detected_activity or "Land Preparation"
        acres = _extract_acres(lower)
        budget = _extract_budget(lower) or 5000.0
        state = next((s for s in STATE_NAMES if s.lower() in lower), None)

        eq_rows = (
            db.query(Equipment)
            .options(
                joinedload(Equipment.crop_compatibilities),
                joinedload(Equipment.activity_compatibilities),
            )
            .filter(Equipment.is_active.is_(True))
            .all()
        )
        records = [
            {
                "id": eq.id,
                "name": eq.name,
                "category": eq.category,
                "rental_price_per_day": eq.rental_price_per_day,
                "min_land_size": eq.min_land_size,
                "max_land_capacity": eq.max_land_capacity,
                "district": eq.district,
                "state": eq.state,
                "is_active": eq.is_active,
                "is_available": eq.is_available,
                "supported_crops": [c.crop_name for c in eq.crop_compatibilities],
                "supported_activities": [a.activity_name for a in eq.activity_compatibilities],
            }
            for eq in eq_rows
        ]
        ml_out = recommend_equipment(
            equipment_records=records,
            crop_type=crop,
            land_size_acres=acres,
            farming_activity=activity,
            max_daily_budget=budget,
            state=state,
            lang=lang,
        )
        eq_by_id = {eq.id: eq for eq in eq_rows}
        cards: list[AssistantEquipmentCard] = []
        for rec in ml_out.get("results", [])[:4]:
            eq = eq_by_id.get(rec["equipment_id"])
            if not eq:
                continue
            cards.append(
                AssistantEquipmentCard(
                    id=eq.id,
                    source="rental",
                    name=_localize_name(eq, lang),
                    category=eq.category,
                    price_per_day=eq.rental_price_per_day,
                    pricing_unit=eq.pricing_unit,
                    location=f"{eq.district}, {eq.state}",
                    is_available=eq.is_available,
                    is_demo=bool(eq.is_demo),
                    url=f"/equipment/{eq.id}",
                    match_score=rec["match_score"],
                    reason="; ".join(rec.get("reasons", [])[:2]),
                )
            )
        reply_text = (
            _t(lang, "ml_intro", crop=crop, acres=acres, activity=activity)
            if cards
            else _t(lang, "ml_empty")
        )
        return AssistantChatResponse(
            reply=reply_text,
            lang=lang,
            results=cards,
            actions=[AssistantActionLink(label="Open AI Recommendations", url="/recommend")],
            context=ctx,
        )

    # 4. Equipment / Price / Category Search
    kw, cat_group = _extract_search_intent(lower)
    wants_price = any(k in lower for k in ["price", "rate", "cost", "rent", "किराया", "भाव", "दर", "किती"])
    hp = _extract_hp(lower)
    budget = _extract_budget(lower)
    state = next((s for s in STATE_NAMES if s.lower() in lower), None)

    if kw or cat_group or wants_price or budget or state:
        return _search_equipment_and_catalog(
            db,
            lang,
            kw or "",
            cat_group,
            hp=hp,
            max_budget=budget,
            state=state,
            include_price_note=wants_price,
            context=ctx,
        )

    # 5. Friendly Greeting / Default Farmer Help
    return AssistantChatResponse(
        reply=_t(lang, "greeting"),
        lang=lang,
        actions=[
            AssistantActionLink(label="Browse Equipment", url="/equipment"),
            AssistantActionLink(label="AI Recommendations", url="/recommend"),
        ],
        context=ctx,
    )


def _search_equipment_and_catalog(
    db: Session,
    lang: str,
    query_kw: str,
    cat_group: str | None,
    hp: float | None = None,
    max_budget: float | None = None,
    state: str | None = None,
    include_price_note: bool = False,
    context: dict[str, Any] | None = None,
) -> AssistantChatResponse:
    q = db.query(Equipment).filter(Equipment.is_active.is_(True))
    if query_kw:
        pattern = f"%{query_kw}%"
        q = q.filter(
            or_(
                Equipment.name.ilike(pattern),
                Equipment.category.ilike(pattern),
                Equipment.subcategory.ilike(pattern),
                Equipment.description.ilike(pattern),
            )
        )
    elif cat_group:
        q = q.filter(Equipment.category_group.ilike(f"%{cat_group}%"))

    if max_budget:
        q = q.filter(Equipment.rental_price_per_day <= max_budget)
    if state:
        q = q.filter(Equipment.state.ilike(f"%{state}%"))
    if hp:
        q = q.filter(or_(Equipment.horsepower >= hp - 2, Equipment.horsepower.is_(None)))

    rentals = q.order_by(Equipment.is_demo.asc(), Equipment.is_available.desc()).limit(4).all()

    cards: list[AssistantEquipmentCard] = [
        AssistantEquipmentCard(
            id=eq.id,
            source="rental",
            name=_localize_name(eq, lang),
            category=eq.category,
            price_per_day=eq.rental_price_per_day,
            pricing_unit=eq.pricing_unit,
            location=f"{eq.district}, {eq.state}",
            is_available=eq.is_available,
            is_demo=bool(eq.is_demo),
            url=f"/equipment/{eq.id}",
        )
        for eq in rentals
    ]

    if cards:
        reply = _t(lang, "found_rentals", count=len(cards))
        if include_price_note:
            reply += "\n" + _t(lang, "price_note_mixed")
        browse_url = "/equipment" + (f"?search={query_kw}" if query_kw else "")
        return AssistantChatResponse(
            reply=reply,
            lang=lang,
            results=cards,
            actions=[AssistantActionLink(label="View All Matching Equipment", url=browse_url)],
            context=context or {},
        )

    # Fallback to Master Catalogue items if no rental rows matched
    cq = db.query(EquipmentCatalogItem).options(joinedload(EquipmentCatalogItem.category))
    if query_kw:
        pattern = f"%{query_kw}%"
        cq = cq.filter(
            or_(
                EquipmentCatalogItem.name.ilike(pattern),
                EquipmentCatalogItem.product_type.ilike(pattern),
                EquipmentCatalogItem.farming_purpose.ilike(pattern),
            )
        )
    elif cat_group:
        cq = cq.join(EquipmentCategory).filter(EquipmentCategory.name.ilike(f"%{cat_group}%"))
    if hp:
        cq = cq.filter(or_(EquipmentCatalogItem.hp_numeric >= hp - 2, EquipmentCatalogItem.hp_numeric.is_(None)))

    cat_items = cq.limit(4).all()
    if cat_items:
        cat_cards = [
            AssistantEquipmentCard(
                id=c.id,
                source="catalog",
                name=_localize_name(c, lang),
                category=c.category.name if c.category else c.product_type,
                is_demo=False,
                url=f"/catalog/{c.id}",
                reason=c.power_rating or c.capacity or c.size_spec,
            )
            for c in cat_items
        ]
        return AssistantChatResponse(
            reply=_t(lang, "found_catalog"),
            lang=lang,
            results=cat_cards,
            actions=[AssistantActionLink(label="Open Master Catalogue", url="/catalog")],
            context=context or {},
        )

    return AssistantChatResponse(
        reply=_t(lang, "no_results"),
        lang=lang,
        actions=[
            AssistantActionLink(label="Browse Equipment", url="/equipment"),
            AssistantActionLink(label="AI Recommendations", url="/recommend"),
        ],
        context=context or {},
    )
