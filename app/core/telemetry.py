"""
app/core/telemetry.py

Single entry point the UI calls to get one telemetry frame — the top of
the "Sense" stage. Tries live hardware first, silently fails over to
the multi-hazard simulation engine. Nothing here raises: a bad,
partial, or absent sensor read simply becomes a clean switch to
synthetic data.

A live ESP32 node may only report a subset of channels (e.g. water
depth only, per the original firmware). That's fine: app/core/hazard.py
classifies whatever channels are present and skips the rest, so a
partial live frame still degrades gracefully instead of crashing.
"""

from __future__ import annotations

from app.core.simulation import generate_multi_hazard_frame
from app.hardware.serial_reader import try_read_hardware


def get_telemetry() -> dict:
    """
    Return one telemetry frame: real hardware data if a board is
    connected and produced a valid packet, otherwise a synthetic
    multi-hazard simulation frame (flood, landslide/vibration,
    gas/smoke, air quality). Never raises.
    """
    live = try_read_hardware()
    if live is not None:
        return live
    return generate_multi_hazard_frame()
