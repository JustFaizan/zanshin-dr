"""
tests/test_rscore.py

Tests for the Response Reliability Score engine — mainly checking the
weighted sum stays in [0, 100] and responds sensibly to incident state.
"""

from app.core.rscore import compute_rscore
from app.core.verify import VerifyState, open_incident, simulate_field_response
from app.config import VERIFY


def _healthy_telemetry():
    return {
        "node_id": "NODE-01-UPSTREAM",
        "water_depth_cm": 40.0,
        "mesh_rssi_dbm": -60,
        "battery_v": 3.9,
    }


def test_rscore_in_valid_range_no_incident():
    breakdown = compute_rscore(_healthy_telemetry(), incident=None)
    assert 0.0 <= breakdown.total <= 100.0


def test_rscore_high_with_no_incident_and_healthy_node():
    breakdown = compute_rscore(_healthy_telemetry(), incident=None)
    assert breakdown.total > 80.0


def test_rscore_drops_while_awaiting_ack():
    incident = open_incident("NODE-01")
    breakdown = compute_rscore(_healthy_telemetry(), incident=incident)
    assert breakdown.acknowledgement == 0.0
    assert breakdown.total < 100.0


def test_rscore_recovers_after_confirmation():
    incident = open_incident("NODE-01")
    ack_time = incident.opened_at + VERIFY.acknowledgement_window_s * 0.4 + 1
    simulate_field_response(incident, now=ack_time)
    confirm_time = incident.opened_at + VERIFY.gps_movement_window_s * 0.6 + 1
    simulate_field_response(incident, now=confirm_time)

    assert incident.state == VerifyState.CONFIRMED
    breakdown = compute_rscore(_healthy_telemetry(), incident=incident)
    assert breakdown.acknowledgement == 100.0


def test_rscore_zero_time_compliance_when_escalated():
    incident = open_incident("NODE-01")
    late = incident.opened_at + VERIFY.escalation_after_s + 5
    simulate_field_response(incident, now=late)

    assert incident.state == VerifyState.ESCALATED
    breakdown = compute_rscore(_healthy_telemetry(), incident=incident)
    assert breakdown.time_compliance == 0.0
    assert breakdown.acknowledgement == 0.0
