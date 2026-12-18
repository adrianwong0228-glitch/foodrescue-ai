"""Shared helpers: distance calculation and impact conversion factors."""
from __future__ import annotations

import math

# --- Impact conversion factors -------------------------------------------
# These are ESTIMATES using publicly documented factors. Sources must be shown
# in the UI alongside the numbers; we never claim EPA/WRAP unless verified.

# Meals: 1 meal ≈ 0.45 kg of food (common food-bank conversion, e.g. Feeding
# America uses ~1.2 lbs/meal ≈ 0.54 kg; we use 0.45 kg and label it an estimate).
KG_PER_MEAL = 0.45

# CO2e: avoided food waste ≈ 2.5 kg CO2e per kg of food (order-of-magnitude
# estimate consistent with published food-waste LCA ranges of ~1–4+ kg CO2e/kg
# depending on food type). Labelled as a rough estimate, not a specific agency figure.
KG_CO2E_PER_KG_FOOD = 2.5


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance between two points, in km.

    NOTE: this is an ESTIMATED straight-line distance, not actual road distance.
    The UI must label it as such.
    """
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 3)


def meals_from_kg(kg: float) -> float:
    return round(kg / KG_PER_MEAL, 1)


def co2e_from_kg(kg: float) -> float:
    return round(kg * KG_CO2E_PER_KG_FOOD, 1)
