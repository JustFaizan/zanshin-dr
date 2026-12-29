"""
app/hardware/serial_reader.py

Talks to a real ESP32/Arduino sensor node over USB serial, if one is
plugged in. Returns None (never raises) when no board is present or a
read fails, so the caller can fall back to the simulation engine
without any special-casing.
"""

from __future__ import annotations

import json
from typing import Optional

from app.config import SERIAL


def list_available_ports() -> list[str]:
    """Return device paths for every serial port currently visible to the OS."""
    try:
        import serial.tools.list_ports  # local import: optional dependency
    except ImportError:
        return []

    return [p.device for p in serial.tools.list_ports.comports()]


def read_live_packet(port: str) -> Optional[dict]:
    """
    Attempt a single read of one JSON telemetry packet from the given
    serial port. Returns the parsed dict on success, or None on any
    failure (port busy, malformed line, no data yet, pyserial missing).
    """
    try:
        import serial  # local import: optional dependency
    except ImportError:
        return None

    try:
        with serial.Serial(port, SERIAL.baud_rate, timeout=SERIAL.read_timeout_s) as ser:
            line = ser.readline().decode("utf-8").strip()
    except Exception:
        return None

    if not (line.startswith("{") and line.endswith("}")):
        return None

    try:
        data = json.loads(line)
    except json.JSONDecodeError:
        return None

    data["source"] = f"LIVE_HARDWARE ({port})"
    return data


def try_read_hardware() -> Optional[dict]:
    """
    High-level entry point: checks for any connected serial device and
    attempts to pull one telemetry frame from the first one found.
    Returns None if no hardware is present or nothing usable was read —
    callers should treat None as "fall back to simulation".
    """
    ports = list_available_ports()
    if not ports:
        return None
    return read_live_packet(ports[0])
