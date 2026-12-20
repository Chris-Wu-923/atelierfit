"""Capsule Wardrobe Compatibility Scorer & Merchant Return-Cost Impact Calculator."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from atelierfit.catalog import get_garment, get_wardrobe_base


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _color_harmony_score(hsl_a: List[float], hsl_b: List[float]) -> float:
    """Compute editorial palette harmony (0..100) favoring tonal neutrals and clean value contrast."""
    h1, s1, l1 = float(hsl_a[0]), float(hsl_a[1]), float(hsl_a[2])
    h2, s2, l2 = float(hsl_b[0]), float(hsl_b[1]), float(hsl_b[2])

    # Low-saturation architectural neutrals harmonize effortlessly when value contrast exists
    lightness_diff = abs(l1 - l2)
    if s1 <= 25 and s2 <= 25:
        if 18 <= lightness_diff <= 78:
            return 94.0
        if lightness_diff < 12:
            # Monochrome tonal dressing
            return 84.0
        return 88.0

    hue_diff = abs(h1 - h2)
    hue_diff = min(hue_diff, 360.0 - hue_diff)
    if hue_diff <= 35:
        base = 88.0  # Analogous
    elif 150 <= hue_diff <= 210:
        base = 82.0  # Complementary editorial contrast
    elif hue_diff <= 75:
        base = 76.0
    else:
        base = 66.0

    contrast_bonus = 6.0 if 20 <= lightness_diff <= 65 else 0.0
    return _clamp(base + contrast_bonus, 40.0, 98.0)


def _proportion_balance_score(cat_a: str, sil_a: str, cat_b: str, sil_b: str) -> float:
    """Evaluate silhouette balance between paired garment categories."""
    if cat_a == cat_b:
        return 60.0  # Same slot items don't usually layer together directly

    pair = {sil_a, sil_b}
    # Classic tailoring rule: balance volume (Oversized/Relaxed + Slim/Regular)
    if pair in ({"Oversized", "Slim"}, {"Oversized", "Regular"}, {"Relaxed", "Slim"}):
        return 94.0
    if pair == {"Regular"}:
        return 90.0
    if pair == {"Relaxed", "Regular"}:
        return 88.0
    if pair == {"Slim"}:
        return 83.0
    if pair == {"Oversized", "Relaxed"} or pair == {"Oversized"}:
        return 76.0  # High-fashion directional volume, slightly harder everyday balance
    return 82.0


def evaluate_capsule_compatibility(
    *,
    garment_id: str,
    selected_wardrobe_ids: Optional[List[str]] = None,
    projected_wears_per_year: int = 36,
) -> Dict[str, Any]:
    """Score how well a candidate garment integrates into the user's capsule wardrobe."""
    candidate = get_garment(garment_id)
    if not candidate:
        raise ValueError(f"Unknown garment_id: {garment_id!r}")

    base_wardrobe = get_wardrobe_base()
    if selected_wardrobe_ids is not None:
        selected_set = set(selected_wardrobe_ids)
        wardrobe = [p for p in base_wardrobe if p["id"] in selected_set]
    else:
        wardrobe = base_wardrobe

    if not wardrobe:
        return {
            "garment_id": candidate["id"],
            "garment_title": candidate["title"],
            "overall_score": 0.0,
            "outfits_unlocked": 0,
            "cost_per_wear_usd": round(candidate["price_usd"] / max(1, projected_wears_per_year), 2),
            "pairings": [],
            "verdict": "Select at least one wardrobe piece to score capsule compatibility.",
        }

    pairings: List[Dict[str, Any]] = []
    cand_seasons = set(candidate.get("seasons", []))
    cand_occasions = set(candidate.get("occasions", []))

    for piece in wardrobe:
        color_s = _color_harmony_score(candidate["color_hsl"], piece["color_hsl"])
        prop_s = _proportion_balance_score(
            candidate["category"],
            candidate["silhouette"],
            piece["category"],
            piece["silhouette"],
        )
        piece_seasons = set(piece.get("seasons", []))
        piece_occasions = set(piece.get("occasions", []))
        season_overlap = len(cand_seasons & piece_seasons) / max(1, len(cand_seasons))
        occasion_overlap = len(cand_occasions & piece_occasions) / max(1, len(cand_occasions))
        context_s = _clamp((season_overlap * 0.55 + occasion_overlap * 0.45) * 100.0, 25.0, 100.0)

        pair_score = round(color_s * 0.42 + prop_s * 0.33 + context_s * 0.25, 1)
        pairings.append(
            {
                "piece_id": piece["id"],
                "title": piece["title"],
                "category": piece["category"],
                "color_name": piece["color_name"],
                "color_hex": piece["color_hex"],
                "silhouette": piece["silhouette"],
                "score": pair_score,
                "color_harmony": round(color_s, 1),
                "proportion_balance": round(prop_s, 1),
                "shared_occasions": sorted(cand_occasions & piece_occasions),
            }
        )

    pairings.sort(key=lambda p: -p["score"])
    overall = round(sum(p["score"] for p in pairings) / len(pairings), 1)

    # Compute full-outfit combinations unlocked (candidate + compatible bottom + compatible footwear/top)
    compat_bottoms = [p for p in pairings if p["category"] == "bottom" and p["score"] >= 75.0]
    compat_footwear = [p for p in pairings if p["category"] == "footwear" and p["score"] >= 75.0]
    compat_tops = [p for p in pairings if p["category"] == "top" and p["score"] >= 75.0]

    if candidate["category"] == "outerwear":
        tops_factor = max(1, len(compat_tops))
        outfits_unlocked = len(compat_bottoms) * max(1, len(compat_footwear)) * tops_factor
    else:
        outfits_unlocked = len(compat_bottoms) * max(1, len(compat_footwear))

    # Effective annual wears scale with wardrobe versatility
    wears = max(1, int(projected_wears_per_year))
    versatility_multiplier = _clamp(0.75 + (overall / 100.0) * 0.45, 0.75, 1.2)
    adjusted_wears = max(1, round(wears * versatility_multiplier))
    cost_per_wear = round(candidate["price_usd"] / adjusted_wears, 2)

    if overall >= 86.0:
        verdict = "Core capsule anchor — pairs seamlessly across your existing silhouettes."
    elif overall >= 76.0:
        verdict = "High wardrobe utility — strong tonal cohesion with selected staples."
    else:
        verdict = "Statement piece — consider pairing with cleaner neutral foundations."

    return {
        "garment_id": candidate["id"],
        "garment_title": candidate["title"],
        "garment_price_usd": candidate["price_usd"],
        "overall_score": overall,
        "outfits_unlocked": outfits_unlocked,
        "estimated_annual_wears": adjusted_wears,
        "cost_per_wear_usd": cost_per_wear,
        "verdict": verdict,
        "pairings": pairings,
    }


def calculate_return_impact(
    *,
    monthly_orders: int,
    avg_order_value_usd: float,
    baseline_return_rate_pct: float = 32.0,
    processing_cost_per_return_usd: float = 18.5,
    tryon_adoption_pct: float = 48.0,
    fit_return_reduction_pct: float = 35.0,
    co2e_kg_per_return: float = 4.2,
) -> Dict[str, Any]:
    """Quantify annual return reduction, net margin recovery, and reverse-logistics CO2e avoided.

    Uses transparent formula parameters so merchants and judges can inspect every assumption:
      - Fit & drape uncertainty accounts for 68% of returns in this example scenario.
      - Adopted shoppers who complete visual try-on + deterministic sizing reduce fit-related
        returns by `fit_return_reduction_pct`.
    """
    orders = max(1, int(monthly_orders))
    aov = max(10.0, float(avg_order_value_usd))
    return_rate = _clamp(float(baseline_return_rate_pct), 0.0, 75.0)
    proc_cost = max(0.0, float(processing_cost_per_return_usd))
    adoption = _clamp(float(tryon_adoption_pct), 0.0, 100.0)
    reduction = _clamp(float(fit_return_reduction_pct), 0.0, 75.0)
    co2_per_ret = max(0.1, float(co2e_kg_per_return))

    fit_share_of_returns = 0.68
    annual_orders = orders * 12
    baseline_annual_returns = annual_orders * (return_rate / 100.0)
    fit_driven_returns = baseline_annual_returns * fit_share_of_returns

    # Avoided returns = fit-driven returns * adoption rate * reduction among adopters
    avoided_annual_returns = fit_driven_returns * (adoption / 100.0) * (reduction / 100.0)
    new_return_rate_pct = ((baseline_annual_returns - avoided_annual_returns) / annual_orders) * 100.0

    # Net financial impact: direct reverse-logistics handling saved + markdown/restocking loss avoided (~14% of AOV)
    markdown_loss_saved_per_return = aov * 0.14
    unit_value_saved = proc_cost + markdown_loss_saved_per_return
    annual_savings_usd = avoided_annual_returns * unit_value_saved
    quarterly_savings_usd = annual_savings_usd / 4.0
    avoided_co2e_kg = avoided_annual_returns * co2_per_ret

    return {
        "inputs": {
            "monthly_orders": orders,
            "avg_order_value_usd": round(aov, 2),
            "baseline_return_rate_pct": round(return_rate, 1),
            "processing_cost_per_return_usd": round(proc_cost, 2),
            "tryon_adoption_pct": round(adoption, 1),
            "fit_return_reduction_pct": round(reduction, 1),
            "co2e_kg_per_return": round(co2_per_ret, 2),
        },
        "annual_orders": annual_orders,
        "baseline_annual_returns": round(baseline_annual_returns),
        "avoided_annual_returns": round(avoided_annual_returns),
        "projected_return_rate_pct": round(new_return_rate_pct, 1),
        "return_rate_delta_pts": round(return_rate - new_return_rate_pct, 1),
        "quarterly_savings_usd": round(quarterly_savings_usd),
        "annual_savings_usd": round(annual_savings_usd),
        "avoided_co2e_kg": round(avoided_co2e_kg, 1),
        "avoided_co2e_tonnes": round(avoided_co2e_kg / 1000.0, 2),
        "methodology_note": (
            "Scenario assumptions include 68% fit-related returns, "
            f"fit-related reduction of {reduction:g}% at {adoption:g}% adoption, "
            f"14% markdown loss plus handling and {co2_per_ret:g} kg CO₂e per return."
        ),
    }
