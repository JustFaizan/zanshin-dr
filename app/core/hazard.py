"""
app/core/hazard.py

Pure logic for turning a telemetry reading into a hazard state — the
"Understand" stage of the Sense-Understand-Decide-Verify loop. Kept
separate from the UI so the threshold rules can be unit-tested and
reused by any future alert channel (SMS/IVR/siren dispatch) without
touching UI code.

Covers four hazard channels of a multi-hazard sensor array: flood (water depth), landslide/vibration
(FFT band energy from the MPU6050), gas/smoke (MQ-2/MQ-135), and air
quality (PM2.5). Each channel gets its own classifier so a future
Isolation-Forest-based anomaly model can replace any one of them
without touching the others.
"""

from __future__ import annotations

from enum import Enum

from app.config import THRESHOLDS


class HazardLevel(str, Enum):
    NORMAL = "NORMAL"
    WATCH = "WATCH"
    CRITICAL = "CRITICAL"


# Ordering used to fuse multiple channel levels into one overall level —
# the most severe channel always wins. Probabilistic fusion is a roadmap
# item; this is the deterministic, rule-based fail-safe.
_SEVERITY_ORDER = {HazardLevel.NORMAL: 0, HazardLevel.WATCH: 1, HazardLevel.CRITICAL: 2}


def classify_water_depth(water_depth_cm: float) -> HazardLevel:
    """Map a water-depth reading (cm) to a hazard level."""
    if water_depth_cm > THRESHOLDS.water_depth_critical_cm:
        return HazardLevel.CRITICAL
    if water_depth_cm > THRESHOLDS.water_depth_watch_cm:
        return HazardLevel.WATCH
    return HazardLevel.NORMAL


def classify_vibration(vibration_energy: float) -> HazardLevel:
    """
    Map a normalized (0-1) dominant-frequency-band energy reading from
    FFT spectral analysis of MPU6050 data to a hazard level. Elevated
    energy in the landslide-relevant band suggests terrain shift.
    """
    if vibration_energy > THRESHOLDS.vibration_critical_energy:
        return HazardLevel.CRITICAL
    if vibration_energy > THRESHOLDS.vibration_watch_energy:
        return HazardLevel.WATCH
    return HazardLevel.NORMAL


def classify_gas(gas_ppm_norm: float) -> HazardLevel:
    """Map a normalized (0-1) MQ-2/MQ-135 gas/smoke reading to a hazard level."""
    if gas_ppm_norm > THRESHOLDS.gas_critical_ppm_norm:
        return HazardLevel.CRITICAL
    if gas_ppm_norm > THRESHOLDS.gas_watch_ppm_norm:
        return HazardLevel.WATCH
    return HazardLevel.NORMAL


def classify_aqi(pm25: float) -> HazardLevel:
    """Map a PM2.5 reading (µg/m³) to a hazard level using CPCB-aligned bands."""
    if pm25 > THRESHOLDS.aqi_pm25_critical:
        return HazardLevel.CRITICAL
    if pm25 > THRESHOLDS.aqi_pm25_watch:
        return HazardLevel.WATCH
    return HazardLevel.NORMAL


def classify_channels(telemetry: dict) -> dict[str, HazardLevel]:
    """
    Classify every hazard channel present in a telemetry frame. Missing
    keys are skipped rather than raising, since not every node carries
    every sensor.
    """
    levels: dict[str, HazardLevel] = {}
    if "water_depth_cm" in telemetry:
        levels["flood"] = classify_water_depth(telemetry["water_depth_cm"])
    if "vibration_energy" in telemetry:
        levels["landslide"] = classify_vibration(telemetry["vibration_energy"])
    if "gas_ppm_norm" in telemetry:
        levels["gas"] = classify_gas(telemetry["gas_ppm_norm"])
    if "pm25" in telemetry:
        levels["air_quality"] = classify_aqi(telemetry["pm25"])
    return levels


def fuse_hazard_level(channel_levels: dict[str, HazardLevel]) -> HazardLevel:
    """
    Fuse per-channel hazard levels into one overall level using a
    deterministic 'most severe channel wins' rule — a rule-based
    fail-safe that a probabilistic fusion model could later replace.
    Empty input returns NORMAL.
    """
    if not channel_levels:
        return HazardLevel.NORMAL
    return max(channel_levels.values(), key=lambda lvl: _SEVERITY_ORDER[lvl])


def overall_hazard_level(telemetry: dict) -> HazardLevel:
    """Classify every channel in a telemetry frame and fuse to one level."""
    return fuse_hazard_level(classify_channels(telemetry))


def is_critical(telemetry: dict) -> bool:
    """
    Convenience boolean used by the dashboard for banner/map state.
    True if ANY hazard channel in the frame is CRITICAL.
    """
    return overall_hazard_level(telemetry) == HazardLevel.CRITICAL
