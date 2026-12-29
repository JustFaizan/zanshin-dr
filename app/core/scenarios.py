"""
app/core/scenarios.py

Operator-selectable scenario overrides, shared by both front ends
(Streamlit and the FastAPI web console) so they behave identically.

A scenario takes the telemetry frame coming from the Sense stage and
overwrites the fields needed to reproduce a situation on demand:

    live     pass the frame through untouched (hardware, or the
             auto-cycling simulation)
    nominal  force calm, in-band readings on every channel
    flood    force a flash-flood surge on the water channel
    fire     force a smoke / thermal event on the gas channel

The input frame is never mutated; a modified copy is returned.
"""

from __future__ import annotations

from enum import Enum


class Scenario(str, Enum):
    LIVE = "live"
    NOMINAL = "nominal"
    FLOOD = "flood"
    FIRE = "fire"


_OVERRIDES: dict[Scenario, dict] = {
    Scenario.NOMINAL: {
        "water_depth_cm": 32.0,
        "flow_rate_mps": 1.1,
        "vibration_energy": 0.10,
        "gas_ppm_norm": 0.08,
        "gas_smoke_ppm": 15.0,
        "pm25": 30.0,
        "temp_c": 28.5,
        "source": "OVERRIDE: NOMINAL_BASELINE",
    },
    Scenario.FLOOD: {
        "water_depth_cm": 168.45,
        "flow_rate_mps": 6.82,
        "source": "OVERRIDE: FLASH_FLOOD_SURGE",
    },
    Scenario.FIRE: {
        # gas_ppm_norm is the field the hazard engine classifies; the
        # ppm and temperature values are display-only extras.
        "water_depth_cm": 32.0,
        "flow_rate_mps": 1.1,
        "gas_ppm_norm": 0.92,
        "gas_smoke_ppm": 420.0,
        "temp_c": 52.3,
        "source": "OVERRIDE: THERMAL_WILDFIRE",
    },
}


def parse_scenario(value: str) -> Scenario | None:
    """Return the Scenario for a string value, or None if it is not one."""
    try:
        return Scenario(value)
    except ValueError:
        return None


def apply_scenario(telemetry: dict, scenario: Scenario) -> dict:
    """Return `telemetry` with the scenario's overrides applied."""
    if scenario == Scenario.LIVE:
        return telemetry
    frame = dict(telemetry)
    frame.update(_OVERRIDES[scenario])
    return frame
