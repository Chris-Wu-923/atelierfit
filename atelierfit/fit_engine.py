"""Deterministic Geometric & Fabric-Mechanics Fit & Return-Risk Engine.

Computes per-zone ease (shoulder, chest, waist, garment length) across every size
in a garment's measurement specification, accounting for:
  - Target ease envelopes by cut silhouette (Slim / Regular / Oversized)
  - Garment category (outerwear layering allowance vs base tops)
  - Lateral fabric stretch tolerance (effective comfort extension from stretch_pct)
  - Shopper fit preference shift (Tailored / Balanced / Relaxed)
  - Proportioned garment length relative to shopper height
  - Quantified return risk decomposed into Fit Mismatch, Drape Uncertainty, and Bracketing Propensity
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from atelierfit.catalog import SIZES_ORDER, get_garment

# Ideal ease (garment_cm - body_cm) ranges: (min_ideal, target, max_ideal)
EASE_ENVELOPES: Dict[str, Dict[str, Tuple[float, float, float]]] = {
    "Slim": {
        "shoulder": (-0.6, 0.4, 1.8),
        "chest": (2.0, 5.5, 9.5),
        "waist": (3.0, 7.0, 12.0),
    },
    "Regular": {
        "shoulder": (0.2, 1.6, 3.4),
        "chest": (7.0, 12.0, 17.5),
        "waist": (8.0, 14.0, 21.0),
    },
    "Oversized": {
        "shoulder": (2.2, 4.8, 8.0),
        "chest": (14.0, 21.0, 29.0),
        "waist": (14.0, 22.0, 32.0),
    },
}

# Outerwear requires additional layering room across shoulder and chest
OUTERWEAR_LAYER_BONUS: Dict[str, float] = {
    "shoulder": 1.2,
    "chest": 4.0,
    "waist": 4.0,
}

# Shopper preference shift (in cm) applied to target ease
PREFERENCE_SHIFT: Dict[str, Dict[str, float]] = {
    "Tailored": {"shoulder": -0.6, "chest": -2.5, "waist": -2.5},
    "Balanced": {"shoulder": 0.0, "chest": 0.0, "waist": 0.0},
    "Relaxed": {"shoulder": 0.9, "chest": 3.5, "waist": 3.5},
}

# Target garment length ratios relative to shopper height
LENGTH_RATIO_BY_STYLE: Dict[str, Tuple[float, float, float]] = {
    "overcoat": (0.60, 0.645, 0.69),
    "cropped_jacket": (0.34, 0.365, 0.395),
    "poplin_shirt": (0.41, 0.435, 0.465),
    "merino_knit": (0.365, 0.39, 0.42),
    "default_outerwear": (0.42, 0.48, 0.56),
    "default_top": (0.38, 0.415, 0.45),
}


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _validate_positive(name: str, value: float, lo: float, hi: float) -> float:
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a numeric value.") from exc
    if num < lo or num > hi:
        raise ValueError(f"{name} must be between {lo} and {hi} cm (received {num}).")
    return num


def _classify_zone_ease(
    ease_cm: float,
    min_ideal: float,
    target: float,
    max_ideal: float,
    stretch_allowance_cm: float,
) -> Tuple[str, float, float]:
    """Return (status_label, zone_penalty_0_to_100, gauge_position_0_to_100).

    gauge_position: 50 represents exact target ease; <25 is tight; >75 is overly loose.
    """
    effective_min = min_ideal - stretch_allowance_cm
    half_span = max(1.0, (max_ideal - min_ideal) / 2.0)

    if ease_cm < effective_min - 1.5:
        deficit = effective_min - ease_cm
        penalty = _clamp(42.0 + deficit * 11.5, 42.0, 100.0)
        label = "Tight"
    elif ease_cm < min_ideal:
        # Within elastic stretch recovery window — snug/tailored, slight tension penalty
        frac = (min_ideal - ease_cm) / max(0.5, stretch_allowance_cm + 1.5)
        penalty = _clamp(10.0 + frac * 24.0, 8.0, 38.0)
        label = "Tailored"
    elif ease_cm <= max_ideal:
        # Inside ideal silhouette envelope
        dist = abs(ease_cm - target) / half_span
        penalty = _clamp(dist * 10.0, 0.0, 12.0)
        if ease_cm < target - half_span * 0.45:
            label = "Tailored"
        elif ease_cm > target + half_span * 0.45:
            label = "Relaxed"
        else:
            label = "Ideal"
    elif ease_cm <= max_ideal + half_span * 0.9:
        excess = ease_cm - max_ideal
        penalty = _clamp(14.0 + excess * 4.5, 14.0, 44.0)
        label = "Relaxed"
    else:
        excess = ease_cm - max_ideal
        penalty = _clamp(36.0 + excess * 6.5, 36.0, 95.0)
        label = "Oversized"

    # Map ease to 0..100 gauge where 50 = target, 25 = min_ideal, 75 = max_ideal
    norm_offset = (ease_cm - target) / max(1.0, half_span)
    gauge = _clamp(50.0 + norm_offset * 25.0, 4.0, 96.0)
    return label, round(penalty, 1), round(gauge, 1)


def _evaluate_length(
    garment_length_cm: float,
    height_cm: float,
    style_key: str,
    category: str,
) -> Dict[str, Any]:
    ratios = LENGTH_RATIO_BY_STYLE.get(
        style_key,
        LENGTH_RATIO_BY_STYLE["default_outerwear"]
        if category == "outerwear"
        else LENGTH_RATIO_BY_STYLE["default_top"],
    )
    min_len = height_cm * ratios[0]
    target_len = height_cm * ratios[1]
    max_len = height_cm * ratios[2]
    delta = garment_length_cm - target_len
    half_span = max(2.0, (max_len - min_len) / 2.0)

    if garment_length_cm < min_len - 2.0:
        label = "Short"
        penalty = _clamp(28.0 + (min_len - garment_length_cm) * 6.0, 28.0, 85.0)
    elif garment_length_cm < min_len:
        label = "Cropped"
        penalty = _clamp(12.0 + (min_len - garment_length_cm) * 5.0, 12.0, 32.0)
    elif garment_length_cm <= max_len:
        label = "Ideal"
        penalty = _clamp(abs(delta) / half_span * 9.0, 0.0, 10.0)
    elif garment_length_cm <= max_len + 3.0:
        label = "Long"
        penalty = _clamp(14.0 + (garment_length_cm - max_len) * 4.5, 14.0, 32.0)
    else:
        label = "Long"
        penalty = _clamp(28.0 + (garment_length_cm - max_len) * 5.5, 28.0, 85.0)

    gauge = _clamp(50.0 + (delta / half_span) * 25.0, 6.0, 94.0)
    return {
        "zone": "length",
        "label": "Garment Length",
        "garment_cm": round(garment_length_cm, 1),
        "target_cm": round(target_len, 1),
        "delta_cm": round(delta, 1),
        "status": label,
        "penalty": round(penalty, 1),
        "gauge": round(gauge, 1),
    }


def analyze_fit(
    *,
    height_cm: float,
    chest_cm: float,
    shoulder_cm: float,
    waist_cm: float,
    garment_id: Optional[str] = None,
    garment_spec: Optional[Dict[str, Any]] = None,
    silhouette_override: Optional[str] = None,
    stretch_override: Optional[float] = None,
    fit_preference: str = "Balanced",
    tryon_completed: bool = False,
) -> Dict[str, Any]:
    """Evaluate every size for a garment and compute fit scores & return risk."""
    h = _validate_positive("height_cm", height_cm, 135.0, 220.0)
    ch = _validate_positive("chest_cm", chest_cm, 68.0, 150.0)
    sh = _validate_positive("shoulder_cm", shoulder_cm, 32.0, 62.0)
    wa = _validate_positive("waist_cm", waist_cm, 52.0, 145.0)

    garment = dict(garment_spec) if garment_spec else (get_garment(garment_id or "") or {})
    if not garment or "size_chart_cm" not in garment:
        raise ValueError(f"Unknown garment specification: {garment_id!r}")

    silhouette = silhouette_override or garment.get("silhouette", "Regular")
    if silhouette not in EASE_ENVELOPES:
        raise ValueError(f"silhouette must be one of {tuple(EASE_ENVELOPES.keys())}")

    pref = fit_preference if fit_preference in PREFERENCE_SHIFT else "Balanced"
    stretch_pct = float(
        garment.get("stretch_pct", 0.0) if stretch_override is None else stretch_override
    )
    stretch_pct = _clamp(stretch_pct, 0.0, 25.0)

    category = garment.get("category", "top")
    style_key = garment.get("demo_garment_style", "")
    size_chart: Dict[str, Dict[str, float]] = garment["size_chart_cm"]
    layer_bonus = OUTERWEAR_LAYER_BONUS if category == "outerwear" else {"shoulder": 0.0, "chest": 0.0, "waist": 0.0}
    pref_shift = PREFERENCE_SHIFT[pref]

    # Elastic recovery adds comfort margin to tight boundaries (mostly chest/waist)
    chest_stretch_cm = round((ch * (stretch_pct / 100.0)) * 0.42, 2)
    waist_stretch_cm = round((wa * (stretch_pct / 100.0)) * 0.42, 2)
    shoulder_stretch_cm = round((sh * (stretch_pct / 100.0)) * 0.18, 2)

    size_evaluations: List[Dict[str, Any]] = []
    ordered_sizes = [s for s in SIZES_ORDER if s in size_chart] + [
        s for s in size_chart if s not in SIZES_ORDER
    ]

    for size_code in ordered_sizes:
        spec = size_chart[size_code]
        env = EASE_ENVELOPES[silhouette]

        # Shoulder ease
        sh_ease = spec["shoulder"] - sh
        sh_min, sh_tgt, sh_max = (
            env["shoulder"][0] + layer_bonus["shoulder"] + pref_shift["shoulder"],
            env["shoulder"][1] + layer_bonus["shoulder"] + pref_shift["shoulder"],
            env["shoulder"][2] + layer_bonus["shoulder"] + pref_shift["shoulder"],
        )
        sh_status, sh_pen, sh_gauge = _classify_zone_ease(
            sh_ease, sh_min, sh_tgt, sh_max, shoulder_stretch_cm
        )

        # Chest ease
        ch_ease = spec["chest"] - ch
        ch_min, ch_tgt, ch_max = (
            env["chest"][0] + layer_bonus["chest"] + pref_shift["chest"],
            env["chest"][1] + layer_bonus["chest"] + pref_shift["chest"],
            env["chest"][2] + layer_bonus["chest"] + pref_shift["chest"],
        )
        ch_status, ch_pen, ch_gauge = _classify_zone_ease(
            ch_ease, ch_min, ch_tgt, ch_max, chest_stretch_cm
        )

        # Waist ease
        wa_ease = spec["waist"] - wa
        wa_min, wa_tgt, wa_max = (
            env["waist"][0] + layer_bonus["waist"] + pref_shift["waist"],
            env["waist"][1] + layer_bonus["waist"] + pref_shift["waist"],
            env["waist"][2] + layer_bonus["waist"] + pref_shift["waist"],
        )
        wa_status, wa_pen, wa_gauge = _classify_zone_ease(
            wa_ease, wa_min, wa_tgt, wa_max, waist_stretch_cm
        )

        # Length proportion
        len_zone = _evaluate_length(spec["length"], h, style_key, category)

        # Weighted mismatch penalty: chest (0.40), shoulder (0.32), waist (0.16), length (0.12)
        weighted_penalty = (
            ch_pen * 0.40 + sh_pen * 0.32 + wa_pen * 0.16 + len_zone["penalty"] * 0.12
        )
        # Critical tightness safeguard: if chest or shoulder is strictly Tight, penalize strongly
        if ch_status == "Tight" or sh_status == "Tight":
            weighted_penalty = max(weighted_penalty, 46.0 + max(ch_pen, sh_pen) * 0.35)

        fit_score = round(_clamp(100.0 - weighted_penalty, 5.0, 99.0), 1)
        size_evaluations.append(
            {
                "size": size_code,
                "fit_score": fit_score,
                "weighted_penalty": round(weighted_penalty, 1),
                "zones": [
                    {
                        "zone": "shoulder",
                        "label": "Shoulder Seam",
                        "garment_cm": round(spec["shoulder"], 1),
                        "body_cm": round(sh, 1),
                        "ease_cm": round(sh_ease, 1),
                        "target_ease_cm": round(sh_tgt, 1),
                        "status": sh_status,
                        "penalty": sh_pen,
                        "gauge": sh_gauge,
                    },
                    {
                        "zone": "chest",
                        "label": "Chest Volume",
                        "garment_cm": round(spec["chest"], 1),
                        "body_cm": round(ch, 1),
                        "ease_cm": round(ch_ease, 1),
                        "target_ease_cm": round(ch_tgt, 1),
                        "status": ch_status,
                        "penalty": ch_pen,
                        "gauge": ch_gauge,
                    },
                    {
                        "zone": "waist",
                        "label": "Waist Drape",
                        "garment_cm": round(spec["waist"], 1),
                        "body_cm": round(wa, 1),
                        "ease_cm": round(wa_ease, 1),
                        "target_ease_cm": round(wa_tgt, 1),
                        "status": wa_status,
                        "penalty": wa_pen,
                        "gauge": wa_gauge,
                    },
                    len_zone,
                ],
            }
        )

    ranked = sorted(size_evaluations, key=lambda x: (-x["fit_score"], x["weighted_penalty"]))
    best = ranked[0]
    runner_up = ranked[1] if len(ranked) > 1 else None
    margin_over_second = (best["fit_score"] - runner_up["fit_score"]) if runner_up else 20.0

    # Return-Risk Model (0..100%)
    # 1. Geometric fit mismatch risk directly from best size's residual penalty
    fit_mismatch_risk = round(_clamp(best["weighted_penalty"] * 0.82, 3.0, 72.0), 1)

    # 2. Visual drape uncertainty: baseline higher for rigid or oversized outerwear;
    # completing a Clothsy AI virtual try-on cuts visual uncertainty substantially.
    base_drape_uncertainty = 16.0
    if silhouette == "Oversized":
        base_drape_uncertainty += 4.5
    if stretch_pct <= 2.0:
        base_drape_uncertainty += 3.5
    drape_uncertainty_risk = round(
        base_drape_uncertainty * (0.34 if tryon_completed else 1.0), 1
    )

    # 3. Size bracketing propensity (high when best & runner-up are very close)
    if margin_over_second < 4.0:
        bracketing_risk = 12.5
        bracketing_advice = (
            f"Close call between {best['size']} and {runner_up['size']}. "
            f"Compare shoulder and chest ease in the size table."
        )
    elif margin_over_second < 9.0:
        bracketing_risk = 6.5
        bracketing_advice = (
            f"{best['size']} is the clear primary fit ({margin_over_second:.0f} pts ahead of {runner_up['size']}); "
            "ordering a backup size is unnecessary."
        )
    else:
        bracketing_risk = 2.5
        bracketing_advice = (
            f"Size {best['size']} leads by {margin_over_second:.0f} points. Check the zone details before ordering."
        )

    total_return_risk = round(
        _clamp(fit_mismatch_risk + drape_uncertainty_risk + bracketing_risk, 4.0, 95.0), 1
    )
    risk_band = (
        "Low Risk"
        if total_return_risk < 22.0
        else ("Moderate Risk" if total_return_risk < 42.0 else "High Return Risk")
    )

    # Tailoring guidance derived strictly from zone results
    notes: List[str] = []
    zone_map = {z["zone"]: z for z in best["zones"]}
    if zone_map["shoulder"]["status"] == "Tight":
        notes.append("Shoulder seam sits inside your acromion line; consider sizing up or selecting a looser cut.")
    elif zone_map["shoulder"]["status"] == "Oversized":
        notes.append("Deliberately dropped shoulder line (>6 cm beyond natural seam).")
    else:
        notes.append(
            f"Shoulder seam clears cleanly ({zone_map['shoulder']['ease_cm']:+.1f} cm ease)."
        )

    if stretch_pct <= 1.5:
        notes.append(f"Rigid fabric ({stretch_pct:.1f}% stretch) offers minimal give; prioritize chest comfort.")
    elif stretch_pct >= 10.0:
        notes.append(f"High-recovery knit ({stretch_pct:.0f}% stretch) absorbs up to +{chest_stretch_cm:.1f} cm lateral chest tension.")

    len_delta = zone_map["length"]["delta_cm"]
    if abs(len_delta) >= 3.5:
        direction = "longer" if len_delta > 0 else "shorter"
        notes.append(f"Hem falls {abs(len_delta):.1f} cm {direction} than standard proportion for {h:.0f} cm height.")
    else:
        notes.append(f"Hem proportion aligns naturally for {h:.0f} cm stature.")

    return {
        "garment_id": garment.get("id", "custom"),
        "garment_title": garment.get("title", "Custom Garment"),
        "silhouette": silhouette,
        "stretch_pct": round(stretch_pct, 1),
        "fit_preference": pref,
        "tryon_completed": bool(tryon_completed),
        "recommended_size": best["size"],
        "confidence_score": best["fit_score"],
        "runner_up_size": runner_up["size"] if runner_up else None,
        "runner_up_score": runner_up["fit_score"] if runner_up else None,
        "return_risk_pct": total_return_risk,
        "risk_band": risk_band,
        "risk_breakdown": {
            "fit_mismatch": fit_mismatch_risk,
            "drape_uncertainty": drape_uncertainty_risk,
            "bracketing_propensity": bracketing_risk,
        },
        "bracketing_advice": bracketing_advice,
        "tailoring_notes": notes,
        "zones": best["zones"],
        "all_sizes": size_evaluations,
    }
