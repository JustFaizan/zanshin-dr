"""
tests/test_simulation.py

Sanity checks for the synthetic telemetry generator — mainly ensuring
the schema stays stable, since the hardware reader and UI both depend
on these exact keys.
"""

from app.core.simulation import generate_multi_hazard_frame, generate_synthetic_frame

REQUIRED_KEYS = {
    "node_id",
    "water_depth_cm",
    "flow_rate_mps",
    "battery_v",
    "mesh_rssi_dbm",
    "source",
}

MULTI_HAZARD_KEYS = REQUIRED_KEYS | {"vibration_energy", "gas_ppm_norm", "pm25"}


def test_frame_has_required_keys():
    frame = generate_synthetic_frame()
    assert REQUIRED_KEYS.issubset(frame.keys())


def test_water_depth_is_non_negative():
    frame = generate_synthetic_frame()
    assert frame["water_depth_cm"] >= 0


def test_source_marked_as_simulated():
    frame = generate_synthetic_frame()
    assert "SIMULATED" in frame["source"]


def test_multi_hazard_frame_has_all_channel_keys():
    frame = generate_multi_hazard_frame()
    assert MULTI_HAZARD_KEYS.issubset(frame.keys())


def test_multi_hazard_channels_within_normalized_bounds():
    frame = generate_multi_hazard_frame()
    assert 0.0 <= frame["vibration_energy"] <= 1.0
    assert 0.0 <= frame["gas_ppm_norm"] <= 1.0
    assert frame["pm25"] >= 0.0
