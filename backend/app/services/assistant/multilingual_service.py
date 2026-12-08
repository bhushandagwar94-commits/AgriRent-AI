"""Multilingual language detection and localized response helpers (EN, HI, MR)."""

from __future__ import annotations

import re
from typing import Any

MARATHI_MARKERS = [
    "आहे", "आहेत", "नाही", "करा", "हवा", "हवे", "हवी", "पाहिजे", "भाडे",
    "शेती", "विहीर", "बोअरवेल", "कापूस", "ऊस", "फवारणी", "नांगरणी",
    "पेरणी", "मळणी", "कापणी", "तुमचे", "माझी", "किती", "कसे", "अवजार", "अवजारे",
]

HINDI_MARKERS = [
    "है", "हैं", "नहीं", "करें", "चाहिए", "किराया", "खेती", "कुआं",
    "गेहूं", "धान", "कपास", "गन्ना", "छिड़काव", "जुताई", "बुवाई", "कटाई",
    "मेरा", "मेरी", "कितना", "कैसे", "उपकरण", "सिंचाई",
]


def detect_language(text: str, selected_lang: str = "en") -> str:
    """Detect English, Hindi, or Marathi from incoming text when Devanagari is used."""
    fallback = selected_lang if selected_lang in {"en", "hi", "mr"} else "en"
    if not text:
        return fallback

    has_devanagari = bool(re.search(r"[\u0900-\u097F]", text))
    if not has_devanagari:
        return fallback

    mr_hits = sum(1 for w in MARATHI_MARKERS if w in text)
    hi_hits = sum(1 for w in HINDI_MARKERS if w in text)
    if mr_hits > hi_hits:
        return "mr"
    if hi_hits > mr_hits:
        return "hi"
    return fallback if fallback in {"hi", "mr"} else "hi"


MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "greeting": "Namaste! Welcome to AgriRent AI. Tell me what crop, farming work, or equipment (tractor, water pump, sprayer, rotavator, drip kit, hand tools) you need.",
        "ask_land_area": "Got it — you're looking for {topic}. What is your farm land area (in acres)?",
        "ask_water_source": "Understood ({acres} acres). Is the pump for an open well or a borewell?",
        "ask_budget": "What is your approximate daily budget (in ₹ per day)?",
        "ask_crop_activity": "Which crop and farming activity (e.g., Land Preparation, Sowing, Spraying, Irrigation, Harvesting) is this for?",
        "found_rentals": "Here are {count} matching rental listing(s) from AgriRent AI:",
        "found_catalog": "No live owner rental matched directly, so here are reference items from our Indian Equipment Catalogue (specifications only, not live rental bookings):",
        "no_results": "I couldn't find an exact match for that query right now. You can browse all equipment or run our AI Recommendation tool.",
        "ml_intro": "Based on our ML recommendation engine ({crop}, {acres} acres, {activity}, budget ₹{budget}/day), here are the top matches:",
        "ml_empty": "No rental listings matched those exact constraints. Try increasing your budget or exploring the full equipment list.",
        "price_note_mixed": "Note: Owner rental listings show real availability and rates; reference catalogue items are informational only.",
        "booking_login_required": "Please log in to your Farmer account to check your bookings or submit a booking request.",
        "booking_select_equipment": "Which equipment listing would you like to book? You can click 'Book' on any rental card or share its ID/name.",
        "booking_ask_dates": "Selected: {name} (₹{rate}/{unit}). Please share your rental Start Date and End Date (YYYY-MM-DD to YYYY-MM-DD).",
        "booking_unavailable": "Sorry, {name} is not available for {start} to {end} due to an existing booking or blocked dates.",
        "booking_summary_confirm": "Booking Summary:\n• Equipment: {name}\n• Dates: {start} to {end} ({days} day(s))\n• Rate: ₹{rate}/day | Estimated Total: ₹{total}\n\nReply 'Confirm Booking' to submit this request to the owner (status starts as pending until owner approval).",
        "booking_submitted": "Booking request #{booking_id} submitted for {name} ({start} to {end}). Current status: {status}. It will be confirmed only after the owner approves it.",
        "booking_cancelled_flow": "Okay, I cancelled this booking draft. Let me know if you want to choose different dates or equipment.",
        "compare_need_two": "Please select or mention at least 2 rental listings to compare (up to 3). You can click '+ Compare' on any rental card.",
        "vision_not_configured": "Image upload received ({filename}). Automatic AI equipment recognition from photos is not configured because no vision model API key is set on this server. Please type the equipment name or category (e.g., Water Pump, Rotavator, Sprayer) and I will help right away!",
    },
    "hi": {
        "greeting": "नमस्ते! AgriRent AI में आपका स्वागत है। बताएं आपको किस फसल, खेती के काम या उपकरण (ट्रैक्टर, पानी का पंप, स्प्रेयर, रोटावेटर, ड्रिप किट) की आवश्यकता है?",
        "ask_land_area": "समझ गया — आपको {topic} चाहिए। आपके खेत का क्षेत्रफल कितने एकड़ है?",
        "ask_water_source": "ठीक है ({acres} एकड़)। क्या पंप कुएं (well) के लिए चाहिए या बोरवेल (borewell) के लिए?",
        "ask_budget": "आपका प्रतिदिन का बजट लगभग कितना है (₹ प्रतिदिन)?",
        "ask_crop_activity": "यह किस फसल और किस खेती के काम (जैसे जुताई, बुवाई, छिड़काव, सिंचाई, कटाई) के लिए है?",
        "found_rentals": "AgriRent AI पर आपके लिए {count} किराया लिस्टिंग मिली हैं:",
        "found_catalog": "अभी कोई लाइव किराया लिस्टिंग नहीं मिली, इसलिए भारतीय उपकरण कैटलॉग से संदर्भ विकल्प (केवल जानकारी के लिए):",
        "no_results": "इस खोज के लिए अभी सटीक उपकरण नहीं मिला। कृपया सभी उपकरण देखें या AI सुझाव का उपयोग करें।",
        "ml_intro": "हमारे ML सुझाव इंजन ({crop}, {acres} एकड़, {activity}, बजट ₹{budget}/दिन) के अनुसार सर्वोत्तम उपकरण:",
        "ml_empty": "इन शर्तों पर अभी कोई किराया उपकरण उपलब्ध नहीं मिला। कृपया बजट बढ़ाएं या सभी उपकरण देखें।",
        "price_note_mixed": "नोट: मालिकों की लिस्टिंग वास्तविक किराए के लिए हैं; कैटलॉग आइटम केवल संदर्भ के लिए हैं।",
        "booking_login_required": "अपनी बुकिंग देखने या नई बुकिंग करने के लिए कृपया अपने किसान खाते से लॉगिन करें।",
        "booking_select_equipment": "आप कौन सा उपकरण बुक करना चाहते हैं? किसी भी किराया कार्ड पर 'Book' दबाएं या नाम/ID बताएं।",
        "booking_ask_dates": "चयनित: {name} (₹{rate}/{unit})। कृपया शुरुआती और अंतिम तारीख बताएं (YYYY-MM-DD से YYYY-MM-DD)।",
        "booking_unavailable": "क्षमा करें, {name} तारीख {start} से {end} तक उपलब्ध नहीं है।",
        "booking_summary_confirm": "बुकिंग सारांश:\n• उपकरण: {name}\n• तारीख: {start} से {end} ({days} दिन)\n• दर: ₹{rate}/दिन | अनुमानित कुल: ₹{total}\n\nअनुरोध भेजने के लिए 'Confirm Booking' लिखें (मालिक की मंज़ूरी के बाद ही कन्फर्म होगा)।",
        "booking_submitted": "बुकिंग अनुरोध #{booking_id} ({name}, {start} से {end}) भेज दिया गया है। वर्तमान स्थिति: {status}। मालिक की मंज़ूरी के बाद ही यह पक्की होगी।",
        "booking_cancelled_flow": "ठीक है, यह बुकिंग ड्राफ्ट रद्द कर दिया गया है।",
        "compare_need_two": "तुलना करने के लिए कृपया कम से कम 2 (अधिकतम 3) किराया उपकरण चुनें।",
        "vision_not_configured": "फ़ोटो प्राप्त हुई ({filename})। इस सर्वर पर कोई विज़न AI मॉडल API कुंजी सेट नहीं होने के कारण फ़ोटो से स्वतः पहचान उपलब्ध नहीं है। कृपया उपकरण का नाम लिखें (जैसे पानी का पंप, रोटावेटर, स्प्रेयर)।",
    },
    "mr": {
        "greeting": "नमस्कार! AgriRent AI मध्ये स्वागत आहे. तुम्हाला कोणत्या पिकासाठी, शेतीच्या कामासाठी किंवा अवजारासाठी (ट्रॅक्टर, पाण्याचा पंप, फवारणी यंत्र, रोटाव्हेटर, ठिबक संच) मदत हवी आहे?",
        "ask_land_area": "ठीक आहे — तुम्हाला {topic} हवे आहे. तुमच्या शेताचे क्षेत्रफळ किती एकर आहे?",
        "ask_water_source": "समजले ({acres} एकर). तुम्हाला पंप विहिरीसाठी (well) हवा आहे की बोअरवेलसाठी (borewell)?",
        "ask_budget": "तुमचे दररोजचे बजेट अंदाजे किती आहे (₹ प्रतिदिन)?",
        "ask_crop_activity": "हे कोणत्या पिकासाठी आणि शेतीच्या कोणत्या कामासाठी (नांगरणी, पेरणी, फवारणी, सिंचन, कापणी) हवे आहे?",
        "found_rentals": "AgriRent AI वर तुमच्यासाठी {count} भाड्याची अवजारे सापडली आहेत:",
        "found_catalog": "सध्या थेट भाड्याची लिस्टिंग नाही, म्हणून भारतीय अवजारे कॅटलॉगमधील संदर्भ पर्याय (केवळ माहितीसाठी):",
        "no_results": "सध्या या शोधासाठी नेमके अवजार सापडले नाही. कृपया सर्व अवजारे पहा किंवा AI शिफारस वापरा.",
        "ml_intro": "आमच्या ML शिफारस प्रणालीप्रमाणे ({crop}, {acres} एकर, {activity}, बजेट ₹{budget}/दिवस) सर्वोत्तम पर्याय:",
        "ml_empty": "या अटींनुसार सध्या भाड्याचे अवजार उपलब्ध नाही. कृपया बजेट वाढवून पहा.",
        "price_note_mixed": "टीप: मालकांच्या लिस्टिंग प्रत्यक्ष भाड्यासाठी आहेत; कॅटलॉग नोंदी केवळ माहितीसाठी आहेत.",
        "booking_login_required": "तुमची बुकिंग पाहण्यासाठी किंवा नवीन बुकिंग करण्यासाठी कृपया शेतकरी खात्यातून लॉगिन करा.",
        "booking_select_equipment": "तुम्हाला कोणते अवजार बुक करायचे आहे? कोणत्याही कार्डवर 'Book' दाबा किंवा नाव/ID सांगा.",
        "booking_ask_dates": "निवडलेले: {name} (₹{rate}/{unit}). कृपया सुरुवातीची आणि शेवटची तारीख सांगा (YYYY-MM-DD ते YYYY-MM-DD).",
        "booking_unavailable": "क्षमस्व, {name} तारीख {start} ते {end} दरम्यान उपलब्ध नाही.",
        "booking_summary_confirm": "बुकिंग तपशील:\n• अवजार: {name}\n• तारीख: {start} ते {end} ({days} दिवस)\n• दर: ₹{rate}/दिवस | अंदाजे एकूण: ₹{total}\n\nविनंती पाठवण्यासाठी 'Confirm Booking' लिहा (मालकाच्या मंजुरीनंतरच बुकिंग पक्की होते).",
        "booking_submitted": "बुकिंग विनंती #{booking_id} ({name}, {start} ते {end}) पाठवली आहे. सद्यस्थिती: {status}. मालकाच्या मंजुरीनंतरच ती पक्की होईल.",
        "booking_cancelled_flow": "ठीक आहे, ही बुकिंग प्रक्रिया रद्द केली आहे.",
        "compare_need_two": "तुलना करण्यासाठी कृपया किमान 2 (कमाल 3) भाड्याची अवजारे निवडा.",
        "vision_not_configured": "फोटो मिळाला ({filename}). या सर्व्हरवर व्हिजन AI मॉडेल API की नसल्यामुळे फोटोवरून स्वयंचलित ओळख उपलब्ध नाही. कृपया अवजाराचे नाव टाइप करा (उदा. पाण्याचा पंप, रोटाव्हेटर, फवारणी यंत्र).",
    },
}


def t_msg(lang: str, key: str, **kwargs: Any) -> str:
    bundle = MESSAGES.get(lang, MESSAGES["en"])
    template = bundle.get(key, MESSAGES["en"].get(key, ""))
    return template.format(**kwargs) if kwargs else template


def localize_name(obj: Any, lang: str) -> str:
    if lang == "hi" and getattr(obj, "name_hi", None):
        return obj.name_hi
    if lang == "mr" and getattr(obj, "name_mr", None):
        return obj.name_mr
    return obj.name
