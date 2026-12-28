"""AgriRent Farmer Assistant chat & image-check API backed by modular services."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_optional_current_user
from app.database.session import get_db
from app.models.models import User
from app.services.assistant.chatbot_service import process_chat_message
from app.services.assistant.multilingual_service import t_msg

router = APIRouter(prefix="/api/assistant", tags=["Farmer Assistant"])

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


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
    operator_available: bool = False
    image_url: str | None = None
    specs: str | None = None
    url: str
    match_score: float | None = None
    reason: str | None = None


class AssistantActionLink(BaseModel):
    label: str
    url: str


class AssistantChatResponse(BaseModel):
    reply: str
    lang: str
    message: str | None = None
    language: str | None = None
    results: list[AssistantEquipmentCard] = []
    equipment_matches: list[dict[str, Any]] = []
    comparison: list[dict[str, Any]] = []
    actions: list[AssistantActionLink] = []
    suggested_actions: list[str] = []
    follow_up_suggestions: list[str] = []
    context: dict[str, Any] = {}


@router.post("/chat", response_model=AssistantChatResponse)
def farmer_assistant_chat(
    payload: AssistantChatRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
):
    """Grounded AI Farmer Assistant powered by live equipment DB, catalogue, ML engine, and booking API."""
    output = process_chat_message(
        db=db,
        message=payload.message,
        selected_lang=payload.lang,
        context=payload.context,
        current_user=current_user,
    )
    matches = [
        {
            "equipment_id": item.get("id"),
            "listing_id": item.get("id") if item.get("source") == "rental" else None,
            "name": item.get("name"),
            "category": item.get("category"),
            "image": item.get("image_url"),
            "specifications": {"summary": item.get("specs")} if item.get("specs") else {},
            "rental_price": item.get("price_per_day"),
            "availability_status": (
                "available"
                if item.get("source") == "rental" and item.get("is_available")
                else "unavailable"
                if item.get("source") == "rental"
                else "reference_only"
            ),
            "match_score": item.get("match_score"),
        }
        for item in output.get("results", [])
    ]
    return AssistantChatResponse(
        **output,
        message=output.get("reply"),
        language=output.get("lang"),
        equipment_matches=matches,
        suggested_actions=output.get("follow_up_suggestions", []),
    )


@router.post("/identify-image")
async def identify_equipment_image(
    file: UploadFile = File(...),
    lang: str = Query("en"),
):
    """Optional equipment image identification endpoint.

    Honestly reports limitation when no external vision model API key is configured.
    """
    filename = file.filename or "image.jpg"
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_IMAGE_EXTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image format. Allowed: JPG, JPEG, PNG, WEBP.",
        )

    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image exceeds 5 MB limit.",
        )

    eff_lang = lang if lang in {"en", "hi", "mr"} else "en"
    return {
        "recognized": False,
        "reason": "vision_model_not_configured",
        "message": t_msg(eff_lang, "vision_not_configured", filename=filename),
    }
