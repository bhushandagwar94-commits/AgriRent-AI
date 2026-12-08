"""Content-Based Filtering Recommendation Engine using Scikit-learn Cosine Similarity."""

import math
from datetime import date
from typing import Any

import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

from app.core.india_regions import (
    ACTIVITY_LABELS_HI,
    ACTIVITY_LABELS_MR,
    CROP_LABELS_HI,
    CROP_LABELS_MR,
)
from app.ml.preprocessing import EquipmentFeaturePreprocessor, clean_equipment_dataframe


def filter_eligible_equipment(
    df: pd.DataFrame,
    crop_type: str,
    land_size_acres: float,
    farming_activity: str,
    max_daily_budget: float,
    unavailable_equipment_ids: set[int] | None = None,
    equipment_category: str | None = None,
    min_hp: float | None = None,
    strict_location: bool = False,
    district: str | None = None,
    state: str | None = None,
) -> pd.DataFrame:
    """Filter equipment listings that satisfy hard eligibility constraints.

    Excludes listings that:
    - Are inactive or marked unavailable
    - Have overlapping approved bookings for the requested dates
    - Do not support the selected farming activity (unless 'Other')
    - Are incompatible with the selected crop (unless 'Other')
    - Cannot handle the farmer's land size requirement
    - Exceed the farmer's maximum daily budget
    """
    if df.empty:
        return df

    unavailable_ids = unavailable_equipment_ids or set()
    crop_lower = crop_type.strip().lower()
    act_lower = farming_activity.strip().lower()
    cat_filter = (equipment_category or "").strip().lower()
    dist_filter = (district or "").strip().lower()
    state_filter = (state or "").strip().lower()

    def _is_eligible(row: pd.Series) -> bool:
        if not bool(row.get("is_active", True)) or not bool(row.get("is_available", True)):
            return False
        if int(row["id"]) in unavailable_ids:
            return False
        if cat_filter and cat_filter != "all":
            row_cat = str(row.get("category", "")).lower()
            row_grp = str(row.get("category_group", "")).lower()
            if cat_filter not in row_cat and cat_filter not in row_grp:
                return False
        if strict_location:
            if dist_filter and dist_filter not in str(row.get("district", "")).lower():
                return False
            if state_filter and state_filter not in str(row.get("state", "")).lower():
                return False
        if min_hp is not None and float(row.get("horsepower") or 0) < float(min_hp):
            return False
        if float(row["rental_price_per_day"]) > float(max_daily_budget):
            return False
            return False
        if float(row["min_land_size"]) > float(land_size_acres):
            return False
        if float(row["max_land_capacity"]) < float(land_size_acres):
            return False

        acts = [a.lower() for a in row["supported_activities"]]
        if act_lower != "other" and act_lower not in acts:
            return False

        crops = [c.lower() for c in row["supported_crops"]]
        if crop_lower != "other" and crops and crop_lower not in crops:
            return False

        return True

    mask = df.apply(_is_eligible, axis=1)
    return df[mask].reset_index(drop=True)


def build_recommendation_reasons(
    row: pd.Series,
    crop_type: str,
    land_size_acres: float,
    farming_activity: str,
    max_daily_budget: float,
    district: str | None,
    state: str | None,
    has_dates: bool,
    lang: str = "en",
    soil_type: str | None = None,
    rental_days: int = 1,
) -> list[str]:
    """Generate clear, honest explanations in English, Hindi, or Marathi."""
    crops_lower = [c.lower() for c in row["supported_crops"]]
    supports_crop = crop_type.strip().lower() == "other" or crop_type.strip().lower() in crops_lower
    in_district = bool(district and district.strip().lower() in str(row["district"]).lower())
    in_state = bool(state and state.strip().lower() in str(row["state"]).lower())

    if lang == "hi":
        act_hi = ACTIVITY_LABELS_HI.get(farming_activity.strip().lower(), farming_activity)
        crop_hi = CROP_LABELS_HI.get(crop_type.strip().lower(), crop_type)
        reasons = [f"यह उपकरण आपकी चुनी गई गतिविधि ({act_hi}) के लिए उपयुक्त है।"]
        if supports_crop:
            reasons.append(f"यह {crop_hi} की खेती के लिए उपयुक्त है।")
        reasons.append(
            f"यह {land_size_acres:g} एकड़ खेत के लिए सही है (क्षमता: {row['max_land_capacity']:g} एकड़/दिन)।"
        )
        reasons.append(
            f"प्रतिदिन किराया ₹{row['rental_price_per_day']:,.0f} आपके ₹{max_daily_budget:,.0f}/दिन के बजट के भीतर है।"
        )
        if in_district:
            reasons.append(f"आपके चुने गए जिले ({row['district']}, {row['state']}) में उपलब्ध है।")
        elif in_state:
            reasons.append(f"आपके राज्य ({row['state']} – {row['district']} जिला) में उपलब्ध है।")
        reasons.append(
            "आपकी चुनी हुई तारीखों पर उपलब्ध है।" if has_dates else "मालिक द्वारा वर्तमान में उपलब्ध बताया गया है।"
        )
        return reasons

    if lang == "mr":
        act_mr = ACTIVITY_LABELS_MR.get(farming_activity.strip().lower(), farming_activity)
        crop_mr = CROP_LABELS_MR.get(crop_type.strip().lower(), crop_type)
        reasons = [f"हे अवजार तुमच्या निवडलेल्या कामासाठी ({act_mr}) योग्य आहे."]
        if supports_crop:
            reasons.append(f"हे {crop_mr} पिकासाठी उपयुक्त आहे.")
        reasons.append(
            f"हे {land_size_acres:g} एकर शेतासाठी योग्य आहे (क्षमता: {row['max_land_capacity']:g} एकर/दिवस)."
        )
        reasons.append(
            f"दररोजचे भाडे ₹{row['rental_price_per_day']:,.0f} तुमच्या ₹{max_daily_budget:,.0f}/दिवस बजेटमध्ये आहे."
        )
        if in_district:
            reasons.append(f"तुमच्या निवडलेल्या जिल्ह्यात ({row['district']}, {row['state']}) उपलब्ध आहे.")
        elif in_state:
            reasons.append(f"तुमच्या राज्यात ({row['state']} – {row['district']} जिल्हा) उपलब्ध आहे.")
        reasons.append(
            "तुमच्या निवडलेल्या तारखांसाठी उपलब्ध आहे." if has_dates else "मालकाकडून सध्या उपलब्ध दर्शवले आहे."
        )
        return reasons

    reasons = [f"Matches the selected farming activity ({farming_activity})."]
    if supports_crop:
        reasons.append(f"Supports {crop_type} cultivation.")
    reasons.append(
        f"Suitable for {land_size_acres:g} acres (capacity: {row['max_land_capacity']:g} acres/day)."
    )
    reasons.append(
        f"Rental price ₹{row['rental_price_per_day']:,.0f}/day is within your ₹{max_daily_budget:,.0f}/day budget."
    )
    if in_district:
        reasons.append(f"Located in your requested district ({row['district']}, {row['state']}).")
    elif in_state:
        reasons.append(f"Available in your state ({row['state']} – {row['district']} district).")
    if has_dates:
        reasons.append("Available for your selected rental dates.")
    else:
        reasons.append("Currently marked available by the owner.")
    if soil_type and soil_type.strip() and soil_type.strip().lower() != "all":
        reasons.append(f"Compatible with {soil_type.strip()} soil field conditions.")
    if rental_days and rental_days > 1:
        est_total = float(row["rental_price_per_day"]) * int(rental_days)
        reasons.append(f"Estimated {rental_days}-day rental total: ₹{est_total:,.0f}.")
    return reasons


def recommend_equipment(
    equipment_records: list[dict[str, Any]],
    crop_type: str,
    land_size_acres: float,
    farming_activity: str,
    max_daily_budget: float,
    district: str | None = None,
    state: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    unavailable_equipment_ids: set[int] | None = None,
    top_k: int = 5,
    lang: str = "en",
    equipment_category: str | None = None,
    soil_type: str | None = None,
    rental_days: int = 1,
    min_hp: float | None = None,
    strict_location: bool = False,
) -> dict[str, Any]:
    """Run Content-Based Filtering with Cosine Similarity to rank eligible equipment."""
    df_clean = clean_equipment_dataframe(equipment_records)
    total_evaluated = len(df_clean)

    if df_clean.empty:
        return {
            "total_evaluated": 0,
            "total_eligible": 0,
            "results": [],
        }

    df_eligible = filter_eligible_equipment(
        df=df_clean,
        crop_type=crop_type,
        land_size_acres=land_size_acres,
        farming_activity=farming_activity,
        max_daily_budget=max_daily_budget,
        unavailable_equipment_ids=unavailable_equipment_ids,
        equipment_category=equipment_category,
        min_hp=min_hp,
        strict_location=strict_location,
        district=district,
        state=state,
    )
    total_eligible = len(df_eligible)

    if df_eligible.empty:
        return {
            "total_evaluated": total_evaluated,
            "total_eligible": 0,
            "results": [],
        }

    preprocessor = EquipmentFeaturePreprocessor()
    equipment_matrix = preprocessor.fit_transform_equipment(
        df=df_eligible,
        target_crop=crop_type,
        target_activity=farming_activity,
        target_district=district,
        target_state=state,
        target_soil=soil_type,
    )
    farmer_vector = preprocessor.transform_farmer_query(
        df_eligible=df_eligible,
        land_size_acres=land_size_acres,
        max_daily_budget=max_daily_budget,
        target_district=district,
        target_state=state,
        target_soil=soil_type,
        preferred_hp=min_hp,
    )

    similarity_scores = cosine_similarity(farmer_vector, equipment_matrix)[0]
    df_eligible = df_eligible.copy()
    df_eligible["match_score"] = [round(float(s) * 100, 1) for s in similarity_scores]

    # Sort by cosine similarity match score descending, then lower price as tie-breaker
    df_ranked = df_eligible.sort_values(
        by=["match_score", "rental_price_per_day"],
        ascending=[False, True],
    ).head(top_k)

    has_dates = start_date is not None and end_date is not None
    results = []
    for _, row in df_ranked.iterrows():
        days_needed = max(1, math.ceil(float(land_size_acres) / float(row["max_land_capacity"])))
        reasons = build_recommendation_reasons(
            row=row,
            crop_type=crop_type,
            land_size_acres=land_size_acres,
            farming_activity=farming_activity,
            max_daily_budget=max_daily_budget,
            district=district,
            state=state,
            has_dates=has_dates,
            lang=lang,
            soil_type=soil_type,
            rental_days=rental_days,
        )
        results.append(
            {
                "equipment_id": int(row["id"]),
                "match_score": float(row["match_score"]),
                "reasons": reasons,
                "estimated_days_needed": days_needed,
            }
        )

    return {
        "total_evaluated": total_evaluated,
        "total_eligible": total_eligible,
        "results": results,
    }

