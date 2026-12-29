"""
tests/test_hazard_multi.py

Tests for the multi-hazard classification and fusion logic added on
top of the original flood-only classifier.
"""

from app.core.hazard import (
    HazardLevel,
    classify_aqi,
    classify_channels,
    classify_gas,
    classify_vibration,
    fuse_hazard_level,
    overall_hazard_level,
)
from app.config import THRESHOLDS


def test_vibration_classification():
    assert classify_vibration(0.1) == HazardLevel.NORMAL
    assert classify_vibration(THRESHOLDS.vibration_watch_energy + 0.01) == HazardLevel.WATCH
    assert classify_vibration(THRESHOLDS.vibration_critical_energy + 0.01) == HazardLevel.CRITICAL


def test_gas_classification():
    assert classify_gas(0.1) == HazardLevel.NORMAL
    assert classify_gas(THRESHOLDS.gas_watch_ppm_norm + 0.01) == HazardLevel.WATCH
    assert classify_gas(THRESHOLDS.gas_critical_ppm_norm + 0.01) == HazardLevel.CRITICAL


def test_aqi_classification():
    assert classify_aqi(20.0) == HazardLevel.NORMAL
    assert classify_aqi(THRESHOLDS.aqi_pm25_watch + 1) == HazardLevel.WATCH
    assert classify_aqi(THRESHOLDS.aqi_pm25_critical + 1) == HazardLevel.CRITICAL


def test_classify_channels_skips_missing_keys():
    telemetry = {"water_depth_cm": 10.0}
    channels = classify_channels(telemetry)
    assert set(channels.keys()) == {"flood"}


def test_classify_channels_all_present():
    telemetry = {
        "water_depth_cm": 10.0,
        "vibration_energy": 0.1,
        "gas_ppm_norm": 0.1,
        "pm25": 20.0,
    }
    channels = classify_channels(telemetry)
    assert set(channels.keys()) == {"flood", "landslide", "gas", "air_quality"}


def test_fuse_hazard_level_most_severe_wins():
    levels = {
        "flood": HazardLevel.NORMAL,
        "landslide": HazardLevel.CRITICAL,
        "gas": HazardLevel.WATCH,
    }
    assert fuse_hazard_level(levels) == HazardLevel.CRITICAL


def test_fuse_hazard_level_empty_is_normal():
    assert fuse_hazard_level({}) == HazardLevel.NORMAL


def test_overall_hazard_level_single_critical_channel():
    telemetry = {
        "water_depth_cm": 10.0,  # normal
        "gas_ppm_norm": THRESHOLDS.gas_critical_ppm_norm + 0.1,  # critical
    }
    assert overall_hazard_level(telemetry) == HazardLevel.CRITICAL
