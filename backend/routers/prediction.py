"""Prediction API (Milestone 4)."""
from __future__ import annotations

from fastapi import APIRouter

from ml.predict import train_and_evaluate

router = APIRouter(prefix="/api/predict", tags=["prediction"])


@router.get("")
@router.get("/")
def run_prediction():
    """Train on history, evaluate on held-out weeks, forecast next 4 weeks.

    Runs on request (fast on this dataset size) so judges always see fresh,
    honest metrics computed from the current database.
    """
    return train_and_evaluate()
