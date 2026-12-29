"""
tests/test_hazard.py

Unit tests for the pure hazard-classification logic. Run with:
    pytest
"""

from app.core.hazard import HazardLevel, classify_water_depth, is_critical
from app.config import THRESHOLDS


def test_normal_below_watch_threshold():
    assert classify_water_depth(30.0) == HazardLevel.NORMAL


def test_watch_between_thresholds():
    midpoint = (THRESHOLDS.water_depth_watch_cm + THRESHOLDS.water_depth_critical_cm) / 2
    assert classify_water_depth(midpoint) == HazardLevel.WATCH


def test_critical_above_threshold():
    assert classify_water_depth(THRESHOLDS.water_depth_critical_cm + 0.1) == HazardLevel.CRITICAL


def test_boundary_is_not_critical():
    # Exactly at threshold should not yet be CRITICAL (strictly greater-than semantics)
    assert classify_water_depth(THRESHOLDS.water_depth_critical_cm) != HazardLevel.CRITICAL


def test_is_critical_helper():
    telemetry = {"water_depth_cm": THRESHOLDS.water_depth_critical_cm + 5}
    assert is_critical(telemetry) is True

    telemetry_normal = {"water_depth_cm": 10.0}
    assert is_critical(telemetry_normal) is False
