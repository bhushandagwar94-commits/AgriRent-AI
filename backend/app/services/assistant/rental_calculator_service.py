"""Transparent rental price calculator using real owner listing rates."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.models import Equipment
from app.services.assistant.multilingual_service import localize_name


def calculate_rental_cost(
    db: Session,
    equipment_id: int | None,
    duration_value: int = 1,
    lang: str = "en",
) -> dict | None:
    """Calculate rental estimate from actual listing price & pricing unit without inventing charges."""
    if not equipment_id:
        return None
    eq = db.query(Equipment).filter(Equipment.id == equipment_id, Equipment.is_active.is_(True)).first()
    if not eq:
        return None

    rate = float(eq.rental_price_per_day)
    unit = eq.pricing_unit or "per_day"
    total = round(rate * max(1, duration_value), 2)
    name = localize_name(eq, lang)

    unit_labels = {
        "per_hour": ("hour(s)", "घंटे", "तास"),
        "per_day": ("day(s)", "दिन", "दिवस"),
        "per_week": ("week(s)", "सप्ताह", "आठवडा"),
        "per_month": ("month(s)", "महीने", "महिने"),
        "per_service": ("service(s)", "सेवा", "सेवा"),
    }
    en_u, hi_u, mr_u = unit_labels.get(unit, ("unit(s)", "इकाई", "युनिट"))

    if lang == "hi":
        text = (
            f"{name} का किराया अनुमान:\n"
            f"• वास्तविक दर: ₹{rate:,.0f} ({unit})\n"
            f"• अवधि: {duration_value} {hi_u}\n"
            f"• अनुमानित कुल किराया: ₹{total:,.0f} ({duration_value} × ₹{rate:,.0f})\n"
            f"नोट: इसमें कोई काल्पनिक छूट या अतिरिक्त शुल्क नहीं जोड़ा गया है।"
        )
    elif lang == "mr":
        text = (
            f"{name} साठी भाडे अंदाज:\n"
            f"• प्रत्यक्ष दर: ₹{rate:,.0f} ({unit})\n"
            f"• कालावधी: {duration_value} {mr_u}\n"
            f"• अंदाजे एकूण भाडे: ₹{total:,.0f} ({duration_value} × ₹{rate:,.0f})\n"
            f"टीप: यामध्ये कोणतीही काल्पनिक सूट किंवा अतिरिक्त शुल्क धरलेले नाही."
        )
    else:
        text = (
            f"Rental Cost Estimate for {name}:\n"
            f"• Listed Rate: ₹{rate:,.0f} ({unit})\n"
            f"• Duration: {duration_value} {en_u}\n"
            f"• Estimated Total: ₹{total:,.0f} ({duration_value} × ₹{rate:,.0f})\n"
            f"Note: Calculated directly from the owner's listed rate with no invented discounts or hidden fees."
        )

    if eq.security_deposit is not None and eq.security_deposit > 0:
        text += f"\n• Listed Security Deposit (refundable): ₹{eq.security_deposit:,.0f}"

    return {"text": text, "equipment_id": eq.id, "total": total, "rate": rate, "unit": unit}
