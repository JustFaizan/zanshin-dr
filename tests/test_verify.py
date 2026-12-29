"""
tests/test_verify.py

Tests for the closed-loop Verify stage: incident lifecycle from
CRITICAL alert -> acknowledgement -> confirmation, and the escalation
path when no field response lands in time.
"""

from app.config import VERIFY
from app.core.verify import VerifyState, open_incident, simulate_field_response


def test_open_incident_starts_awaiting_ack():
    incident = open_incident("NODE-01-UPSTREAM")
    assert incident.state == VerifyState.AWAITING_ACK
    assert incident.node_id == "NODE-01-UPSTREAM"
    assert len(incident.history) == 1


def test_incident_progresses_to_awaiting_movement():
    incident = open_incident("NODE-01")
    now = incident.opened_at + VERIFY.acknowledgement_window_s * 0.4 + 1
    simulate_field_response(incident, now=now)
    assert incident.state == VerifyState.AWAITING_MOVEMENT
    assert incident.acknowledged_at is not None


def test_incident_confirms_within_window():
    incident = open_incident("NODE-01")
    ack_time = incident.opened_at + VERIFY.acknowledgement_window_s * 0.4 + 1
    simulate_field_response(incident, now=ack_time)

    confirm_time = incident.opened_at + VERIFY.gps_movement_window_s * 0.6 + 1
    simulate_field_response(incident, now=confirm_time)

    assert incident.state == VerifyState.CONFIRMED
    assert incident.confirmed_at is not None


def test_incident_escalates_without_confirmation():
    incident = open_incident("NODE-01")
    # Never acknowledge; jump straight past the escalation deadline
    late = incident.opened_at + VERIFY.escalation_after_s + 5
    simulate_field_response(incident, now=late)
    assert incident.state == VerifyState.ESCALATED
    assert incident.escalated_at is not None


def test_confirmed_incident_is_terminal():
    incident = open_incident("NODE-01")
    ack_time = incident.opened_at + VERIFY.acknowledgement_window_s * 0.4 + 1
    simulate_field_response(incident, now=ack_time)
    confirm_time = incident.opened_at + VERIFY.gps_movement_window_s * 0.6 + 1
    simulate_field_response(incident, now=confirm_time)

    # Calling again later should not change a CONFIRMED incident
    later = confirm_time + 1000
    simulate_field_response(incident, now=later)
    assert incident.state == VerifyState.CONFIRMED


def test_resolved_incident_is_held_then_expires():
    from app.core.verify import is_expired

    incident = open_incident("NODE-01")
    assert is_expired(incident) is False  # still open

    ack = incident.opened_at + VERIFY.acknowledgement_window_s * 0.4 + 1
    simulate_field_response(incident, now=ack)
    confirm = incident.opened_at + VERIFY.gps_movement_window_s * 0.6 + 1
    simulate_field_response(incident, now=confirm)
    assert incident.state == VerifyState.CONFIRMED

    # Regression: the hold is measured from resolution, not from when the
    # alert opened, so a freshly confirmed incident must not expire at once.
    assert is_expired(incident, hold_s=20, now=confirm + 5) is False
    assert is_expired(incident, hold_s=20, now=confirm + 21) is True
