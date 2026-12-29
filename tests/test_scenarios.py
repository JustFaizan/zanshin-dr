"""
tests/test_scenarios.py

Each scenario must land in the hazard band it claims to, using the real
thresholds — this is the regression test for the wildfire scenario that
previously set fields the hazard engine never read.
"""

from app.core.hazard import HazardLevel, classify_channels, overall_hazard_level
from app.core.scenarios import Scenario, apply_scenario, parse_scenario

BASE = {
    "node_id": "NODE-01",
    "water_depth_cm": 40.0,
    "flow_rate_mps": 1.2,
    "battery_v": 3.9,
    "mesh_rssi_dbm": -68,
    "source": "SIMULATED",
}


def test_live_passes_frame_through_unchanged():
    assert apply_scenario(BASE, Scenario.LIVE) is BASE


def test_input_frame_is_never_mutated():
    snapshot = dict(BASE)
    for scenario in Scenario:
        apply_scenario(BASE, scenario)
    assert BASE == snapshot


def test_nominal_is_normal_on_every_channel():
    frame = apply_scenario(BASE, Scenario.NOMINAL)
    assert overall_hazard_level(frame) == HazardLevel.NORMAL
    assert set(classify_channels(frame).values()) == {HazardLevel.NORMAL}


def test_flood_is_critical_on_flood_channel():
    frame = apply_scenario(BASE, Scenario.FLOOD)
    assert classify_channels(frame)["flood"] == HazardLevel.CRITICAL
    assert overall_hazard_level(frame) == HazardLevel.CRITICAL


def test_fire_is_critical_on_gas_channel():
    frame = apply_scenario(BASE, Scenario.FIRE)
    assert classify_channels(frame)["gas"] == HazardLevel.CRITICAL
    assert overall_hazard_level(frame) == HazardLevel.CRITICAL


def test_overrides_are_labelled_in_source():
    for scenario in (Scenario.NOMINAL, Scenario.FLOOD, Scenario.FIRE):
        assert apply_scenario(BASE, scenario)["source"].startswith("OVERRIDE")


def test_untouched_fields_survive():
    frame = apply_scenario(BASE, Scenario.FIRE)
    assert frame["node_id"] == "NODE-01"
    assert frame["battery_v"] == 3.9


def test_parse_scenario():
    assert parse_scenario("flood") == Scenario.FLOOD
    assert parse_scenario("nope") is None


def test_fire_isolates_the_gas_channel():
    frame = apply_scenario({**BASE, "water_depth_cm": 160.0}, Scenario.FIRE)
    assert classify_channels(frame)["flood"] == HazardLevel.NORMAL
