"""Offline demonstration evaluation of the AgriRent AI recommendation engine.

Uses a small, clearly labelled synthetic test dataset and synthetic relevance
judgments (ground-truth suitable equipment IDs per test query) to compute
Precision@K and Recall@K.

IMPORTANT: Results produced by this script are demonstration metrics on synthetic
data only and do not represent production model accuracy.
"""

from pathlib import Path
import sys

# Allow running directly as: python -m app.ml.evaluation
BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.recommendation import recommend_equipment


SYNTHETIC_TEST_EQUIPMENT = [
    {
        "id": 1,
        "name": "Demo Tractor with Rotavator 45HP",
        "category": "Land Preparation",
        "rental_price_per_day": 1800,
        "min_land_size": 1.0,
        "max_land_capacity": 6.0,
        "district": "Wardha",
        "state": "Maharashtra",
        "is_active": True,
        "is_available": True,
        "supported_crops": ["Cotton", "Soybean", "Wheat"],
        "supported_activities": ["Land Preparation", "Soil Preparation"],
    },
    {
        "id": 2,
        "name": "Demo Heavy Rotavator 6ft",
        "category": "Tillage",
        "rental_price_per_day": 1400,
        "min_land_size": 0.5,
        "max_land_capacity": 5.0,
        "district": "Nagpur",
        "state": "Maharashtra",
        "is_active": True,
        "is_available": True,
        "supported_crops": ["Cotton", "Soybean", "Maize"],
        "supported_activities": ["Land Preparation", "Soil Preparation"],
    },
    {
        "id": 3,
        "name": "Demo 9-Tyne Cultivator",
        "category": "Cultivation",
        "rental_price_per_day": 1100,
        "min_land_size": 0.5,
        "max_land_capacity": 7.0,
        "district": "Wardha",
        "state": "Maharashtra",
        "is_active": True,
        "is_available": True,
        "supported_crops": ["Cotton", "Soybean", "Wheat", "Maize"],
        "supported_activities": ["Land Preparation", "Cultivation"],
    },
    {
        "id": 4,
        "name": "Demo Multi-Crop Seed Drill",
        "category": "Sowing",
        "rental_price_per_day": 1300,
        "min_land_size": 1.0,
        "max_land_capacity": 8.0,
        "district": "Amravati",
        "state": "Maharashtra",
        "is_active": True,
        "is_available": True,
        "supported_crops": ["Soybean", "Wheat", "Cotton", "Maize"],
        "supported_activities": ["Sowing"],
    },
    {
        "id": 5,
        "name": "Demo Tractor Mounted Boom Sprayer",
        "category": "Spraying",
        "rental_price_per_day": 1200,
        "min_land_size": 1.0,
        "max_land_capacity": 12.0,
        "district": "Yavatmal",
        "state": "Maharashtra",
        "is_active": True,
        "is_available": True,
        "supported_crops": ["Cotton", "Soybean", "Sugarcane"],
        "supported_activities": ["Spraying"],
    },
    {
        "id": 6,
        "name": "Demo Combine Harvester",
        "category": "Harvesting",
        "rental_price_per_day": 4500,
        "min_land_size": 2.0,
        "max_land_capacity": 15.0,
        "district": "Akola",
        "state": "Maharashtra",
        "is_active": True,
        "is_available": True,
        "supported_crops": ["Wheat", "Rice", "Soybean"],
        "supported_activities": ["Harvesting"],
    },
    {
        "id": 7,
        "name": "Demo Power Tiller 12HP",
        "category": "Tillage",
        "rental_price_per_day": 950,
        "min_land_size": 0.5,
        "max_land_capacity": 2.5,
        "district": "Washim",
        "state": "Maharashtra",
        "is_active": True,
        "is_available": True,
        "supported_crops": ["Cotton", "Soybean", "Rice"],
        "supported_activities": ["Land Preparation", "Cultivation"],
    },
]

SYNTHETIC_QUERIES = [
    {
        "name": "Cotton Land Prep in Wardha (3 acres, ₹2000)",
        "params": {
            "crop_type": "Cotton",
            "land_size_acres": 3.0,
            "farming_activity": "Land Preparation",
            "max_daily_budget": 2000,
            "district": "Wardha",
        },
        "relevant_ids": {1, 2, 3},
    },
    {
        "name": "Soybean Sowing in Amravati (4 acres, ₹1500)",
        "params": {
            "crop_type": "Soybean",
            "land_size_acres": 4.0,
            "farming_activity": "Sowing",
            "max_daily_budget": 1500,
            "district": "Amravati",
        },
        "relevant_ids": {4},
    },
    {
        "name": "Cotton Spraying in Yavatmal (5 acres, ₹1500)",
        "params": {
            "crop_type": "Cotton",
            "land_size_acres": 5.0,
            "farming_activity": "Spraying",
            "max_daily_budget": 1500,
            "district": "Yavatmal",
        },
        "relevant_ids": {5},
    },
    {
        "name": "Wheat Harvesting in Akola (6 acres, ₹5000)",
        "params": {
            "crop_type": "Wheat",
            "land_size_acres": 6.0,
            "farming_activity": "Harvesting",
            "max_daily_budget": 5000,
            "district": "Akola",
        },
        "relevant_ids": {6},
    },
]


def precision_at_k(recommended_ids: list[int], relevant_ids: set[int], k: int) -> float:
    if k <= 0 or not recommended_ids:
        return 0.0
    top_k = recommended_ids[:k]
    hits = sum(1 for eq_id in top_k if eq_id in relevant_ids)
    return hits / len(top_k)


def recall_at_k(recommended_ids: list[int], relevant_ids: set[int], k: int) -> float:
    if not relevant_ids:
        return 0.0
    top_k = recommended_ids[:k]
    hits = sum(1 for eq_id in top_k if eq_id in relevant_ids)
    return hits / len(relevant_ids)


def hit_rate_at_k(recommended_ids: list[int], relevant_ids: set[int], k: int) -> float:
    if not relevant_ids or not recommended_ids:
        return 0.0
    top_k = recommended_ids[:k]
    return 1.0 if any(eq_id in relevant_ids for eq_id in top_k) else 0.0


def _baseline_price_rank(params: dict, top_k: int) -> list[int]:
    """Simple baseline: filter eligible items and sort strictly by lowest daily price."""
    from app.ml.preprocessing import clean_equipment_dataframe
    from app.ml.recommendation import filter_eligible_equipment

    df_clean = clean_equipment_dataframe(SYNTHETIC_TEST_EQUIPMENT)
    df_elig = filter_eligible_equipment(
        df=df_clean,
        crop_type=params["crop_type"],
        land_size_acres=params["land_size_acres"],
        farming_activity=params["farming_activity"],
        max_daily_budget=params["max_daily_budget"],
    )
    if df_elig.empty:
        return []
    return [int(x) for x in df_elig.sort_values("rental_price_per_day", ascending=True)["id"].head(top_k).tolist()]


def run_evaluation(k_values: tuple[int, ...] = (3, 5)) -> dict[str, float]:
    """Run Precision@K, Recall@K, Hit Rate@K, Coverage, and Baseline comparison."""
    print("=== AgriRent AI Recommendation Evaluation (Synthetic Test Set) ===")
    print("Note: Metrics below are demonstration results on synthetic data only.\n")

    aggregates: dict[str, list[float]] = {
        f"{metric}@{k}": [] for k in k_values for metric in ("precision", "recall", "hit_rate", "baseline_precision", "baseline_recall")
    }
    recommended_pool: set[int] = set()

    for q in SYNTHETIC_QUERIES:
        output = recommend_equipment(
            equipment_records=SYNTHETIC_TEST_EQUIPMENT,
            top_k=max(k_values),
            **q["params"],
        )
        rec_ids = [r["equipment_id"] for r in output["results"]]
        base_ids = _baseline_price_rank(q["params"], max(k_values))
        recommended_pool.update(rec_ids)

        print(f"Query: {q['name']}")
        print(f"  Expected relevant IDs: {sorted(q['relevant_ids'])}")
        print(f"  ML Recommended IDs:    {rec_ids}")
        print(f"  Price Baseline IDs:    {base_ids}")
        for k in k_values:
            p = precision_at_k(rec_ids, q["relevant_ids"], k)
            r = recall_at_k(rec_ids, q["relevant_ids"], k)
            hr = hit_rate_at_k(rec_ids, q["relevant_ids"], k)
            bp = precision_at_k(base_ids, q["relevant_ids"], k)
            br = recall_at_k(base_ids, q["relevant_ids"], k)
            aggregates[f"precision@{k}"].append(p)
            aggregates[f"recall@{k}"].append(r)
            aggregates[f"hit_rate@{k}"].append(hr)
            aggregates[f"baseline_precision@{k}"].append(bp)
            aggregates[f"baseline_recall@{k}"].append(br)
            print(f"  ML P@{k}: {p:.2f} R@{k}: {r:.2f} HR@{k}: {hr:.2f} | Baseline P@{k}: {bp:.2f}")
        print()

    summary = {
        metric: round(sum(vals) / len(vals), 4) if vals else 0.0
        for metric, vals in aggregates.items()
    }
    summary["recommendation_coverage"] = round(
        len(recommended_pool) / max(1, len(SYNTHETIC_TEST_EQUIPMENT)), 4
    )
    print("Average Metrics Across Synthetic Queries:")
    for metric, value in summary.items():
        print(f"  {metric}: {value:.4f}")
    return summary


if __name__ == "__main__":
    run_evaluation()

