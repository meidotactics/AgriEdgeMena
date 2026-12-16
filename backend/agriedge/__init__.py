"""Agri-Edge MENA knowledge-based system (tomato, soil-grown only)."""
from .watering import WateringResult, assess_watering

__all__ = ["assess_watering", "WateringResult"]
