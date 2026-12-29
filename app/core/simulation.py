"""
app/core/simulation.py

Synthetic multi-hazard telemetry generator. This is what runs the demo
when no ESP32 is plugged in — deterministic, time-based waveforms per
hazard channel that reliably cross their critical thresholds, so the
whole pipeline can be exercised without any hardware.

`generate_synthetic_frame()` is the original flood-only generator, kept
unchanged for backward compatibility. `generate_multi_hazard_frame()`
layers in three additional channels (vibration/landslide, gas/smoke,
PM2.5) on independent cycles so multi-hazard fusion can be exercised
rather than flood alone.
"""

from __future__ import annotations

import random
import time

from app.config import APP


def generate_synthetic_frame() -> dict:
    """
    Produce one telemetry frame simulating an upstream cloudburst surge.
    The waveform is a function of wall-clock time (period ~120s) so the
    feed has a predictable rhythm: calm -> rising -> critical -> reset.
    """
    now = time.time()
    surge = max(0.0, (now % 120 - 40) * 1.5)
    base_water = 45.0 + surge + random.uniform(-0.5, 0.5)

    return {
        "node_id": APP.node_id,
        "water_depth_cm": round(base_water, 2),
        "flow_rate_mps": round(1.2 + (surge * 0.05), 2),
        "battery_v": 3.92,
        "mesh_rssi_dbm": -68,
        "source": "SIMULATED_EDGE_MESH (Offline-Active)",
    }


def _vibration_energy(now: float) -> float:
    """
    Normalized (0-1) dominant-band FFT energy simulating a landslide
    precursor — a short sharp spike on a slower period than the flood
    surge so the two hazards don't always crest together.
    """
    spike = max(0.0, (now % 180 - 150) * 0.04)
    return round(min(1.0, 0.12 + spike + random.uniform(-0.02, 0.02)), 3)


def _gas_ppm_norm(now: float) -> float:
    """Normalized (0-1) MQ-2/MQ-135 reading simulating a slow-building smoke event."""
    ramp = max(0.0, (now % 150 - 100) * 0.02)
    return round(min(1.0, 0.10 + ramp + random.uniform(-0.02, 0.02)), 3)


def _pm25(now: float) -> float:
    """PM2.5 (µg/m³) simulating gradually degrading air quality."""
    drift = max(0.0, (now % 200 - 130) * 3.0)
    return round(35.0 + drift + random.uniform(-3.0, 3.0), 1)


def generate_multi_hazard_frame() -> dict:
    """
    Produce one telemetry frame covering all four hazard channels on
    the sensor suite: flood, landslide/vibration, gas/smoke,
    and air quality — each on its own time-based waveform so channels
    cross into WATCH/CRITICAL independently, demonstrating the fusion
    logic in app/core/hazard.py rather than a single-channel alert.
    """
    frame = generate_synthetic_frame()
    now = time.time()
    frame["vibration_energy"] = _vibration_energy(now)
    frame["gas_ppm_norm"] = _gas_ppm_norm(now)
    frame["pm25"] = _pm25(now)
    return frame
