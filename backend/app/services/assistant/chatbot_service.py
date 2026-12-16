"""Main orchestrator for AgriRent Farmer Assistant."""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.models.models import Equipment, EquipmentCatalogItem, User
from app.services.assistant.booking_assistant_service import (
    check_equipment_date_availability,
    create_confirmed_booking,
    get_user_bookings_summary,
)
from app.services.assistant.comparison_service import compare_equipment_listings
from app.services.assistant.equipment_search_service import search_equipment_and_catalog
from app.services.assistant.intent_detection_service import (
    ACTIVITY_ALIASES,
    CROP_ALIASES,
    detect_intent,
    extract_acres,
    extract_budget,
    extract_dates,
    extract_duration_days,
    extract_hp,
    extract_ids,
    extract_search_term,
)
from app.services.assistant.multilingual_service import detect_language, localize_name, t_msg
from app.services.assistant.recommendation_service import run_assistant_ml_recommendations
from app.services.assistant.rental_calculator_service import calculate_rental_cost


def _farming_guidance_response(db: Session, query_term: str | None, lang: str) -> str:
    """Provide grounded educational usage & maintenance info from reference catalogue."""
    ref = None
    if query_term:
        ref = (
            db.query(EquipmentCatalogItem)
            .filter(EquipmentCatalogItem.name.ilike(f"%{query_term}%"))
            .first()
        )
    if ref:
        name = localize_name(ref, lang)
        if lang == "hi":
            return (
                f"{name} के उपयोग और देखभाल की जानकारी:\n"
                f"• मुख्य उपयोग: {ref.farming_purpose}\n"
                f"• उपयुक्त फसलें: {ref.supported_crops}\n"
                f"• सामान्य रखरखाव: उपयोग से पहले बोल्ट, तेल/ईंधन स्तर और फिल्टर जांचें; काम के बाद मिट्टी साफ करें।\n"
                f"नोट: यह सामान्य शैक्षिक मार्गदर्शन है; संचालन से पहले निर्माता की सुरक्षा पुस्तिका अवश्य पढ़ें।"
            )
        if lang == "mr":
            return (
                f"{name} वापर व देखभाल माहिती:\n"
                f"• मुख्य वापर: {ref.farming_purpose}\n"
                f"• उपयुक्त पिके: {ref.supported_crops}\n"
                f"• सामान्य देखभाल: वापरण्यापूर्वी नट-बोल्ट, ऑईल/इंधन व फिल्टर तपासा; कामानंतर माती स्वच्छ करा.\n"
                f"टीप: ही सामान्य शैक्षणिक माहिती आहे; प्रत्यक्ष वापरापूर्वी उत्पादकाच्या सुरक्षा सूचना वाचा."
            )
        return (
            f"Usage & Maintenance Guide for {name}:\n"
            f"• Purpose: {ref.farming_purpose}\n"
            f"• Suitable Crops: {ref.supported_crops}\n"
            f"• General Care: Inspect fasteners, oil/fuel levels, and filters before operation; clean soil residue after use.\n"
            f"Note: This is general educational guidance — always follow official manufacturer operating and safety manuals."
        )

    if lang == "hi":
        return "सामान्य मार्गदर्शन: किसी भी कृषि यंत्र को चलाने से पहले सुरक्षा जांच (तेल, कूलेंट, बेल्ट, प्रेशर) करें और निर्माता निर्देशों का पालन करें। किस उपकरण के बारे में जानना चाहते हैं?"
    if lang == "mr":
        return "सामान्य मार्गदर्शन: कोणतेही कृषी यंत्र वापरण्यापूर्वी सुरक्षितता तपासणी (ऑईल, इंधन, बेल्ट, प्रेशर) करा आणि उत्पादकाच्या सूचनांचे पालन करा. तुम्हाला कोणत्या अवजाराची माहिती हवी आहे?"
    return "General Guidance: Always inspect oil/fuel levels, guards, and fasteners before operating farm machinery, and follow official manufacturer safety instructions. Which equipment would you like guidance for?"


def process_chat_message(
    db: Session,
    message: str,
    selected_lang: str,
    context: dict[str, Any] | None,
    current_user: User | None = None,
) -> dict[str, Any]:
    """Process a user chat turn using modular services and deterministic fallbacks."""
    msg = message.strip()
    lower = msg.lower()
    lang = detect_language(msg, selected_lang)
    ctx: dict[str, Any] = dict(context or {})

    # Extract any entities present in current message and merge into session context
    acres = extract_acres(lower)
    budget = extract_budget(lower)
    hp = extract_hp(lower)
    duration_days = extract_duration_days(lower)
    start_d, end_d = extract_dates(msg)
    crop_found = next((v for k, v in CROP_ALIASES.items() if k in lower), None)
    act_found = next((v for k, v in ACTIVITY_ALIASES.items() if k in lower), None)
    kw, cat_group = extract_search_term(lower)

    if acres is not None:
        ctx["land_size_acres"] = acres
    if budget is not None:
        ctx["budget"] = budget
    if hp is not None:
        ctx["hp"] = hp
    if duration_days is not None:
        ctx["rental_days"] = duration_days
    if crop_found:
        ctx["crop"] = crop_found
    if act_found:
        ctx["activity"] = act_found
    if kw:
        ctx["equipment_kw"] = kw
        ctx["category_group"] = cat_group

    # 1. Handle active Booking confirmation or date collection flow
    if ctx.get("pending_topic") == "booking_confirm":
        if any(w in lower for w in ["cancel", "no", "stop", "रद्द", "नहीं", "नको"]):
            ctx.pop("pending_topic", None)
            return {"reply": t_msg(lang, "booking_cancelled_flow"), "lang": lang, "context": ctx}
        if any(w in lower for w in ["confirm", "yes", "submit", "ok", "हाँ", "होय", "पक्की"]):
            eq_id = int(ctx.get("booking_equipment_id"))
            s_d = date.fromisoformat(ctx["booking_start_date"])
            e_d = date.fromisoformat(ctx["booking_end_date"])
            ctx.pop("pending_topic", None)
            _, reply_text = create_confirmed_booking(db, current_user, eq_id, s_d, e_d, lang)
            return {
                "reply": reply_text,
                "lang": lang,
                "actions": [{"label": "Farmer Dashboard", "url": "/farmer"}],
                "context": ctx,
            }

    if ctx.get("pending_topic") == "booking_dates" and start_d and end_d:
        eq_id = int(ctx.get("booking_equipment_id"))
        eq = db.query(Equipment).filter(Equipment.id == eq_id).first()
        ok, _ = check_equipment_date_availability(db, eq_id, start_d, end_d)
        if not eq or not ok:
            ctx.pop("pending_topic", None)
            return {
                "reply": t_msg(lang, "booking_unavailable", name=eq.name if eq else f"#{eq_id}", start=start_d, end=end_d),
                "lang": lang,
                "context": ctx,
            }
        days = max(1, (end_d - start_d).days + 1)
        total = round(float(eq.rental_price_per_day) * days, 2)
        ctx["booking_start_date"] = start_d.isoformat()
        ctx["booking_end_date"] = end_d.isoformat()
        ctx["pending_topic"] = "booking_confirm"
        return {
            "reply": t_msg(
                lang,
                "booking_summary_confirm",
                name=localize_name(eq, lang),
                start=start_d,
                end=end_d,
                days=days,
                rate=f"{eq.rental_price_per_day:,.0f}",
                total=f"{total:,.0f}",
            ),
            "lang": lang,
            "follow_up_suggestions": ["Confirm Booking", "Cancel"],
            "context": ctx,
        }

    # 2. Contextual Water Pump multi-turn slot filling (only asks missing slots)
    if ctx.get("pending_topic") == "water_pump_land":
        if ctx.get("land_size_acres"):
            if not ctx.get("water_source"):
                ctx["pending_topic"] = "water_pump_source"
                return {
                    "reply": t_msg(lang, "ask_water_source", acres=ctx["land_size_acres"]),
                    "lang": lang,
                    "follow_up_suggestions": ["Open Well", "Borewell"] if lang == "en" else ["कुआं", "बोरवेल"] if lang == "hi" else ["विहीर", "बोअरवेल"],
                    "context": ctx,
                }
    if ctx.get("pending_topic") == "water_pump_source":
        if any(w in lower for w in ["well", "borewell", "bore", "विहीर", "कुआं", "बोरवेल", "बोअरवेल"]):
            ctx["water_source"] = "borewell" if any(b in lower for b in ["bore", "बोर", "बोअर"]) else "well"
            if not ctx.get("budget"):
                ctx["pending_topic"] = "water_pump_budget"
                return {
                    "reply": t_msg(lang, "ask_budget"),
                    "lang": lang,
                    "follow_up_suggestions": ["₹500/day", "₹800/day", "₹1500/day"],
                    "context": ctx,
                }
    if ctx.get("pending_topic") == "water_pump_budget":
        # User answered budget (or numeric amount like "500")
        if not ctx.get("budget"):
            nums = extract_ids(msg)
            if nums:
                ctx["budget"] = float(nums[0])
        ctx.pop("pending_topic", None)
        query_term = "submersible" if ctx.get("water_source") == "borewell" else "pump"
        search_res = search_equipment_and_catalog(
            db, lang, query_term=query_term, cat_group="Irrigation", hp=ctx.get("hp"), max_budget=ctx.get("budget"), raw_lower=lower
        )
        ctx["last_equipment_ids"] = [c["id"] for c in search_res["cards"] if c["source"] == "rental"]
        reply = t_msg(lang, "found_rentals", count=len(search_res["cards"])) if search_res["has_rentals"] else t_msg(lang, "found_catalog")
        return {
            "reply": reply,
            "lang": lang,
            "results": search_res["cards"],
            "actions": [{"label": "Browse Equipment", "url": "/equipment"}],
            "context": ctx,
        }

    # 3. Intent classification
    intent = detect_intent(lower)

    if intent == "booking_status":
        return {
            "reply": get_user_bookings_summary(db, current_user, lang),
            "lang": lang,
            "actions": [{"label": "Farmer Dashboard", "url": "/farmer"}],
            "context": ctx,
        }

    if intent == "book_equipment":
        if not current_user:
            return {
                "reply": t_msg(lang, "booking_login_required"),
                "lang": lang,
                "actions": [{"label": "Login", "url": "/login"}],
                "context": ctx,
            }
        ids = extract_ids(msg) or ctx.get("last_equipment_ids") or []
        if not ids:
            return {"reply": t_msg(lang, "booking_select_equipment"), "lang": lang, "context": ctx}
        eq = db.query(Equipment).filter(Equipment.id == ids[0], Equipment.is_active.is_(True)).first()
        if not eq:
            return {"reply": t_msg(lang, "booking_select_equipment"), "lang": lang, "context": ctx}
        ctx["booking_equipment_id"] = eq.id
        if start_d and end_d:
            ctx["pending_topic"] = "booking_dates"
            return process_chat_message(db, msg, lang, ctx, current_user)
        ctx["pending_topic"] = "booking_dates"
        return {
            "reply": t_msg(lang, "booking_ask_dates", name=localize_name(eq, lang), rate=f"{eq.rental_price_per_day:,.0f}", unit=eq.pricing_unit),
            "lang": lang,
            "context": ctx,
        }

    if intent == "compare":
        ids = extract_ids(msg)
        if len(ids) < 2:
            ids = ctx.get("last_equipment_ids", [])[:3]
        comp = compare_equipment_listings(db, ids, lang=lang, requested_activity=ctx.get("activity"))
        if not comp:
            return {"reply": t_msg(lang, "compare_need_two"), "lang": lang, "context": ctx}
        return {
            "reply": comp["summary"],
            "lang": lang,
            "comparison": comp["rows"],
            "context": ctx,
        }

    if intent == "calculate_price":
        ids = extract_ids(msg)
        target_id = ids[0] if ids else (ctx.get("last_equipment_ids") or [None])[0]
        calc = calculate_rental_cost(db, target_id, duration_value=duration_days or ctx.get("rental_days") or 1, lang=lang)
        if calc:
            return {"reply": calc["text"], "lang": lang, "context": ctx}
        # Fall back to searching the requested equipment if no ID was active
        search_res = search_equipment_and_catalog(db, lang, query_term=kw, cat_group=cat_group, raw_lower=lower)
        ctx["last_equipment_ids"] = [c["id"] for c in search_res["cards"] if c["source"] == "rental"]
        return {
            "reply": t_msg(lang, "found_rentals", count=len(search_res["cards"])) if search_res["cards"] else t_msg(lang, "no_results"),
            "lang": lang,
            "results": search_res["cards"],
            "context": ctx,
        }

    if intent == "farming_guidance":
        return {"reply": _farming_guidance_response(db, kw, lang), "lang": lang, "context": ctx}

    # Trigger contextual water pump slot collection if user just says "I need a water pump"
    if kw == "pump" and not hp and not budget and not acres and not any(w in lower for w in ["well", "borewell", "विहीर", "कुआं", "बोरवेल"]):
        ctx["pending_topic"] = "water_pump_land"
        return {
            "reply": t_msg(lang, "ask_land_area", topic="Water Pump" if lang == "en" else "पानी का पंप" if lang == "hi" else "पाण्याचा पंप"),
            "lang": lang,
            "follow_up_suggestions": ["2 acres", "5 acres", "10 acres"],
            "context": ctx,
        }

    if intent == "recommend" or (crop_found and act_found):
        crop = ctx.get("crop") or "Cotton"
        activity = ctx.get("activity") or "Land Preparation"
        eff_acres = float(ctx.get("land_size_acres") or 3.0)
        eff_budget = float(ctx.get("budget") or 5000.0)
        ml_res = run_assistant_ml_recommendations(
            db,
            crop_type=crop,
            land_size_acres=eff_acres,
            farming_activity=activity,
            max_daily_budget=eff_budget,
            lang=lang,
            equipment_category=ctx.get("equipment_kw"),
            rental_days=int(ctx.get("rental_days") or 1),
            min_hp=ctx.get("hp"),
            start_date=start_d,
            end_date=end_d,
        )
        ctx["last_equipment_ids"] = [c["id"] for c in ml_res["cards"]]
        from urllib.parse import urlencode
        rec_qs = urlencode({"crop": crop, "acres": f"{eff_acres:g}", "activity": activity, "budget": f"{eff_budget:g}"})
        rec_url = f"/recommend?{rec_qs}"
        if not ml_res["cards"]:
            return {
                "reply": t_msg(lang, "ml_empty"),
                "lang": lang,
                "actions": [{"label": "Open Smart Equipment Finder", "url": rec_url}, {"label": "Browse Equipment", "url": "/equipment"}],
                "context": ctx,
            }
        return {
            "reply": t_msg(lang, "ml_intro", crop=crop, acres=f"{eff_acres:g}", activity=activity, budget=f"{eff_budget:,.0f}"),
            "lang": lang,
            "results": ml_res["cards"],
            "actions": [{"label": "Open Smart Equipment Finder", "url": rec_url}],
            "context": ctx,
        }

    if intent == "search":
        search_res = search_equipment_and_catalog(
            db,
            lang,
            query_term=kw or (msg if len(msg) <= 40 else None),
            cat_group=cat_group,
            hp=hp,
            max_budget=budget,
            raw_lower=lower,
        )
        ctx["last_equipment_ids"] = [c["id"] for c in search_res["cards"] if c["source"] == "rental"]
        if not search_res["cards"]:
            return {
                "reply": t_msg(lang, "no_results"),
                "lang": lang,
                "actions": [{"label": "Browse Equipment", "url": "/equipment"}, {"label": "Master Catalogue", "url": "/catalog"}],
                "context": ctx,
            }
        reply = t_msg(lang, "found_rentals", count=len(search_res["cards"])) if search_res["has_rentals"] else t_msg(lang, "found_catalog")
        if search_res["has_rentals"] and search_res["has_catalog"]:
            reply += "\n" + t_msg(lang, "price_note_mixed")
        return {
            "reply": reply,
            "lang": lang,
            "results": search_res["cards"],
            "actions": [{"label": "Browse Equipment", "url": "/equipment"}],
            "context": ctx,
        }

    return {
        "reply": t_msg(lang, "greeting"),
        "lang": lang,
        "actions": [{"label": "Browse Equipment", "url": "/equipment"}, {"label": "AI Recommendations", "url": "/recommend"}],
        "context": ctx,
    }
