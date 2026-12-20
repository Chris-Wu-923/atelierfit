"""Curated editorial garment archive with deterministic size charts and fabric specs."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

SIZES_ORDER = ("XS", "S", "M", "L", "XL", "XXL")

CATALOG: List[Dict[str, Any]] = [
    {
        "id": "atelier-wool-coat",
        "sku": "AF-01-OW",
        "title": "Double-Breasted Boiled Wool Overcoat",
        "category": "outerwear",
        "collection": "Autumn / Winter Archive",
        "price_usd": 490,
        "silhouette": "Regular",
        "fabric_name": "82% Virgin Wool, 18% Polyamide Melton",
        "fabric_weight": "Structured Heavy",
        "fabric_weight_gsm": 540,
        "stretch_pct": 1.5,
        "color_name": "Deep Charcoal",
        "color_hex": "#232321",
        "color_hsl": [60, 3, 14],
        "seasons": ["Autumn", "Winter"],
        "occasions": ["Formal", "City", "Work"],
        "drape_note": "Structured canvas shoulder with clean drape over midweight knitwear.",
        "demo_garment_style": "overcoat",
        "public_sample_url": "",
        "size_chart_cm": {
            "XS": {"shoulder": 42.5, "chest": 98.0, "waist": 94.0, "length": 106.0},
            "S": {"shoulder": 44.0, "chest": 104.0, "waist": 100.0, "length": 109.0},
            "M": {"shoulder": 45.8, "chest": 110.0, "waist": 106.0, "length": 112.0},
            "L": {"shoulder": 47.6, "chest": 116.0, "waist": 112.0, "length": 115.0},
            "XL": {"shoulder": 49.4, "chest": 122.0, "waist": 118.0, "length": 117.0},
            "XXL": {"shoulder": 51.2, "chest": 128.0, "waist": 124.0, "length": 119.0},
        },
    },
    {
        "id": "selvedge-cropped-jacket",
        "sku": "AF-02-JK",
        "title": "Boxy Cropped Raw Selvedge Jacket",
        "category": "outerwear",
        "collection": "Atelier Utility",
        "price_usd": 310,
        "silhouette": "Oversized",
        "fabric_name": "100% Organic Japanese Selvedge Cotton",
        "fabric_weight": "Structured Heavy",
        "fabric_weight_gsm": 410,
        "stretch_pct": 0.0,
        "color_name": "Raw Ecru",
        "color_hex": "#DDD6C8",
        "color_hsl": [40, 22, 83],
        "seasons": ["Spring", "Autumn"],
        "occasions": ["Casual", "City", "Creative"],
        "drape_note": "Zero-stretch rigid weave; shoulder seam sits softly past the acromion.",
        "demo_garment_style": "cropped_jacket",
        "public_sample_url": "",
        "size_chart_cm": {
            "XS": {"shoulder": 45.0, "chest": 106.0, "waist": 100.0, "length": 58.0},
            "S": {"shoulder": 47.0, "chest": 112.0, "waist": 106.0, "length": 60.5},
            "M": {"shoulder": 49.0, "chest": 118.0, "waist": 112.0, "length": 63.0},
            "L": {"shoulder": 51.0, "chest": 124.0, "waist": 118.0, "length": 65.5},
            "XL": {"shoulder": 53.0, "chest": 130.0, "waist": 124.0, "length": 67.5},
            "XXL": {"shoulder": 55.0, "chest": 136.0, "waist": 130.0, "length": 69.0},
        },
    },
    {
        "id": "heavy-poplin-shirt",
        "sku": "AF-03-SH",
        "title": "Architectural Heavy Poplin Shirt",
        "category": "top",
        "collection": "Permanent Core",
        "price_usd": 175,
        "silhouette": "Regular",
        "fabric_name": "97% Long-Staple Cotton, 3% Elastane Poplin",
        "fabric_weight": "Midweight",
        "fabric_weight_gsm": 185,
        "stretch_pct": 5.0,
        "color_name": "Chalk Ivory",
        "color_hex": "#F1EFEA",
        "color_hsl": [43, 21, 93],
        "seasons": ["Spring", "Summer", "Autumn", "Winter"],
        "occasions": ["Work", "Formal", "City", "Casual"],
        "drape_note": "Crisp collar stand with micro-stretch across the upper back yoke.",
        "demo_garment_style": "poplin_shirt",
        "public_sample_url": "",
        "size_chart_cm": {
            "XS": {"shoulder": 41.5, "chest": 96.0, "waist": 92.0, "length": 70.0},
            "S": {"shoulder": 43.2, "chest": 102.0, "waist": 98.0, "length": 72.5},
            "M": {"shoulder": 45.0, "chest": 108.0, "waist": 104.0, "length": 75.0},
            "L": {"shoulder": 46.8, "chest": 114.0, "waist": 110.0, "length": 77.5},
            "XL": {"shoulder": 48.6, "chest": 120.0, "waist": 116.0, "length": 79.5},
            "XXL": {"shoulder": 50.4, "chest": 126.0, "waist": 122.0, "length": 81.0},
        },
    },
    {
        "id": "merino-ribbed-knit",
        "sku": "AF-04-KN",
        "title": "Fine-Gauge Sculpted Merino Mockneck",
        "category": "top",
        "collection": "Permanent Core",
        "price_usd": 220,
        "silhouette": "Slim",
        "fabric_name": "92% Extra-Fine Merino Wool, 8% Recycled Nylon",
        "fabric_weight": "Midweight",
        "fabric_weight_gsm": 260,
        "stretch_pct": 14.0,
        "color_name": "Olive Slate",
        "color_hex": "#465145",
        "color_hsl": [115, 8, 29],
        "seasons": ["Autumn", "Winter", "Spring"],
        "occasions": ["Work", "City", "Casual", "Formal"],
        "drape_note": "High lateral rib recovery contours closely without pulling at the chest.",
        "demo_garment_style": "merino_knit",
        "public_sample_url": "",
        "size_chart_cm": {
            "XS": {"shoulder": 39.5, "chest": 88.0, "waist": 82.0, "length": 62.0},
            "S": {"shoulder": 41.2, "chest": 94.0, "waist": 88.0, "length": 64.5},
            "M": {"shoulder": 43.0, "chest": 100.0, "waist": 94.0, "length": 67.0},
            "L": {"shoulder": 44.8, "chest": 106.0, "waist": 100.0, "length": 69.5},
            "XL": {"shoulder": 46.6, "chest": 112.0, "waist": 106.0, "length": 71.5},
            "XXL": {"shoulder": 48.4, "chest": 118.0, "waist": 112.0, "length": 73.0},
        },
    },
]

WARDROBE_BASE_PIECES: List[Dict[str, Any]] = [
    {
        "id": "pleated-wool-trouser",
        "title": "Wide-Leg Double-Pleat Trouser",
        "category": "bottom",
        "silhouette": "Relaxed",
        "color_name": "Warm Taupe",
        "color_hex": "#8B8175",
        "color_hsl": [33, 9, 50],
        "seasons": ["Spring", "Autumn", "Winter"],
        "occasions": ["Work", "Formal", "City"],
        "price_usd": 240,
    },
    {
        "id": "straight-raw-denim",
        "title": "Straight-Cut Obsidian Denim",
        "category": "bottom",
        "silhouette": "Regular",
        "color_name": "Washed Obsidian",
        "color_hex": "#2A2B2E",
        "color_hsl": [225, 5, 17],
        "seasons": ["Spring", "Summer", "Autumn", "Winter"],
        "occasions": ["Casual", "City", "Creative"],
        "price_usd": 195,
    },
    {
        "id": "tailored-midi-skirt",
        "title": "Column Gabardine Midi Skirt",
        "category": "bottom",
        "silhouette": "Slim",
        "color_name": "Sandstone",
        "color_hex": "#C8BFA9",
        "color_hsl": [43, 21, 72],
        "seasons": ["Spring", "Summer", "Autumn"],
        "occasions": ["Work", "Formal", "City"],
        "price_usd": 210,
    },
    {
        "id": "leather-derby-boot",
        "title": "Square-Toe Calfskin Derby",
        "category": "footwear",
        "silhouette": "Regular",
        "color_name": "Espresso",
        "color_hex": "#352822",
        "color_hsl": [19, 22, 17],
        "seasons": ["Spring", "Autumn", "Winter"],
        "occasions": ["Work", "Formal", "City", "Creative"],
        "price_usd": 360,
    },
    {
        "id": "minimal-canvas-runner",
        "title": "Low-Profile Suede & Canvas Trainer",
        "category": "footwear",
        "silhouette": "Regular",
        "color_name": "Bone White",
        "color_hex": "#EAE6DD",
        "color_hsl": [42, 24, 89],
        "seasons": ["Spring", "Summer", "Autumn"],
        "occasions": ["Casual", "City", "Creative"],
        "price_usd": 185,
    },
    {
        "id": "silk-twill-tee",
        "title": "Heavyweight Matte Silk-Cotton Tee",
        "category": "top",
        "silhouette": "Regular",
        "color_name": "Carbon",
        "color_hex": "#1F1F1D",
        "color_hsl": [60, 3, 12],
        "seasons": ["Spring", "Summer", "Autumn", "Winter"],
        "occasions": ["Casual", "City", "Work", "Creative"],
        "price_usd": 95,
    },
]


def get_catalog() -> List[Dict[str, Any]]:
    """Return a shallow copy of the catalog list."""
    return [dict(item) for item in CATALOG]


def get_garment(garment_id: str) -> Optional[Dict[str, Any]]:
    """Look up a catalog garment by its id."""
    for item in CATALOG:
        if item["id"] == garment_id:
            return dict(item)
    return None


def get_wardrobe_base() -> List[Dict[str, Any]]:
    """Return baseline capsule wardrobe pieces for pairing analysis."""
    return [dict(item) for item in WARDROBE_BASE_PIECES]
