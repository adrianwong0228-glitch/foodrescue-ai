"""SQLAlchemy models for FoodRescue AI."""
from __future__ import annotations

import datetime as dt
import pathlib

from sqlalchemy import (Boolean, Column, DateTime, Float, ForeignKey, Integer,
                        String, create_engine)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

DB_PATH = pathlib.Path(__file__).parent / "foodrescue.db"
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    # "restaurant" | "supermarket" (donors) | "charity" | "shelter" | "foodbank" (recipients)
    org_type = Column(String, nullable=False)
    role = Column(String, nullable=False)  # "donor" | "recipient"
    address = Column(String, default="")
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    # recipient-only attributes
    demand_kg_week = Column(Float, default=0.0)     # weekly demand
    storage_capacity_kg = Column(Float, default=0.0)
    storage_used_kg = Column(Float, default=0.0)
    cold_chain = Column(Boolean, default=False)     # refrigerated storage
    contact = Column(String, default="")
    is_active = Column(Boolean, default=True)
    is_synthetic = Column(Boolean, default=True)    # marks seed/demo data

    donations = relationship("Donation", back_populates="donor")


class Donation(Base):
    __tablename__ = "donations"

    id = Column(Integer, primary_key=True)
    donor_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    title = Column(String, nullable=False)
    # e.g. "produce" | "bakery" | "dairy" | "prepared_meals" | "packaged" | "frozen"
    category = Column(String, nullable=False)
    quantity_kg = Column(Float, nullable=False)
    # remaining quantity after partial assignments
    remaining_kg = Column(Float, nullable=False)
    needs_cold_chain = Column(Boolean, default=False)
    # when the food becomes unsafe / unusable
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=lambda: dt.datetime.now(dt.UTC))
    # "available" | "partially_matched" | "fully_matched" | "expired" | "flagged"
    status = Column(String, default="available")
    notes = Column(String, default="")
    is_synthetic = Column(Boolean, default=True)

    donor = relationship("Organization", back_populates="donations")
    assignments = relationship("Assignment", back_populates="donation")


class RecipientNeed(Base):
    """A recipient's registered requirement (category-level demand)."""
    __tablename__ = "recipient_needs"

    id = Column(Integer, primary_key=True)
    recipient_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    category = Column(String, nullable=False)
    demand_kg = Column(Float, nullable=False)          # outstanding demand
    accepts_cold_chain = Column(Boolean, default=True)  # can store refrigerated food
    created_at = Column(DateTime, default=lambda: dt.datetime.now(dt.UTC))


class Assignment(Base):
    """A match of (part of) a donation to a recipient."""
    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True)
    donation_id = Column(Integer, ForeignKey("donations.id"), nullable=False)
    recipient_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    quantity_kg = Column(Float, nullable=False)
    match_score = Column(Float, nullable=False)         # 0-100
    score_breakdown = Column(String, default="{}")      # JSON dict of factor scores
    explanation = Column(String, default="")            # human-readable reasons
    # "recommended" | "accepted" | "flagged_manual_review" | "rejected" | "completed"
    status = Column(String, default="recommended")
    flagged_reason = Column(String, default="")
    created_at = Column(DateTime, default=lambda: dt.datetime.now(dt.UTC))

    donation = relationship("Donation", back_populates="assignments")


class ImpactLog(Base):
    """Aggregated impact per completed assignment (estimates, clearly labelled)."""
    __tablename__ = "impact_logs"

    id = Column(Integer, primary_key=True)
    assignment_id = Column(Integer, ForeignKey("assignments.id"), nullable=True)
    rescued_kg = Column(Float, nullable=False)
    meals_equivalent = Column(Float, nullable=False)    # estimate
    co2e_kg_avoided = Column(Float, nullable=False)     # estimate
    distance_km = Column(Float, default=0.0)
    created_at = Column(DateTime, default=lambda: dt.datetime.now(dt.UTC))


class SurplusHistory(Base):
    """Historical weekly surplus per donor — training data for prediction."""
    __tablename__ = "surplus_history"

    id = Column(Integer, primary_key=True)
    donor_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    category = Column(String, nullable=False)
    week_start = Column(DateTime, nullable=False)       # Monday of that week
    surplus_kg = Column(Float, nullable=False)
    is_synthetic = Column(Boolean, default=True)


def init_db() -> None:
    Base.metadata.create_all(engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
