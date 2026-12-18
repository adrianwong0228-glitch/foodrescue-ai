"""Shared helpers: distance calculation and impact conversion factors."""
from __future__ import annotations

import math

# --- Impact conversion factors -------------------------------------------
# These are DEMO ASSUMPTIONS for the synthetic dataset, not audited values.
# Meals: 1 meal ≈ 0.45 kg of food — a common food-bank planning convention
# (Feeding America publishes ~1.2 lb ≈ 0.54 kg/meal; we deliberately use the
# more conservative 0.45 kg). The exact figure could not be independently
# verified for all food types, so the UI must present it as a demo assumption.
KG_PER_MEAL = 0.45

# CO2e: avoided food waste ≈ 2.5 kg CO2e per kg of food — an order-of-magnitude
# figure consistent with the wide range (~1–4+ kg CO2e/kg) found in published
# food-waste LCA literature. Food-type-specific verified factors were not
# available offline, so this is presented as a demo assumption, never as an
# agency-verified number.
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
