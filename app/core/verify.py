"""
app/core/verify.py

The "Verify" stage of the Sense-Understand-Decide-Verify loop — the
core idea of the project: an alert is not "done" when it fires, only
when a field response is confirmed. This module tracks one
open incident at a time (sufficient for a single-node prototype) through:

    CRITICAL alert fires
      -> Decide: evacuation order issued (simulated)
      -> Verify: waiting for acknowledgement / GPS movement
      -> either CONFIRMED (within window) or ESCALATED (window elapsed)

No real GPS or responder device is wired in yet, so confirmation is
simulated via `simulate_field_response()` — swap that one function for
a real GPS-delta or responder-ack check when the handheld Mesh Receiver
unit exists, and the rest of this module is unchanged.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum

from app.config import VERIFY


class VerifyState(str, Enum):
    IDLE = "IDLE"                  # no active incident
    AWAITING_ACK = "AWAITING_ACK"  # alert fired, waiting on responder ack
    AWAITING_MOVEMENT = "AWAITING_MOVEMENT"  # acked, waiting on GPS confirmation
    CONFIRMED = "CONFIRMED"        # closed loop: response verified
    ESCALATED = "ESCALATED"        # window elapsed without confirmation


@dataclass
class Incident:
    opened_at: float
    node_id: str
    state: VerifyState = VerifyState.AWAITING_ACK
    acknowledged_at: float | None = None
    confirmed_at: float | None = None
    escalated_at: float | None = None
    history: list[str] = field(default_factory=list)

    def elapsed_s(self, now: float | None = None) -> float:
        return (now if now is not None else time.time()) - self.opened_at


def resolved_at(incident: Incident) -> float | None:
    """Timestamp at which the incident reached a terminal state, if it has."""
    if incident.state == VerifyState.CONFIRMED:
        return incident.confirmed_at
    if incident.state == VerifyState.ESCALATED:
        return incident.escalated_at
    return None


def is_expired(incident: Incident, hold_s: float = 20.0, now: float | None = None) -> bool:
    """
    True once an incident has been resolved (confirmed or escalated) for
    longer than `hold_s` seconds. Callers keep a resolved incident on
    screen for the hold period, then drop it so a later CRITICAL reading
    can open a fresh one.
    """
    done = resolved_at(incident)
    if done is None:
        return False
    return (now if now is not None else time.time()) - done > hold_s


def open_incident(node_id: str) -> Incident:
    """Start tracking a new incident when a CRITICAL alert fires (Decide stage)."""
    incident = Incident(opened_at=time.time(), node_id=node_id)
    incident.history.append(f"Alert fired at t=0s — evacuation order issued to {node_id}")
    return incident


def simulate_field_response(incident: Incident, now: float | None = None) -> None:
    """
    Stand-in for real GPS/responder telemetry. Deterministically resolves
    an open incident based on elapsed time, so the demo has a
    predictable rhythm: most runs confirm within the window, occasional
    runs escalate — showing both paths without relying on real hardware.

    Escalation is checked first and wins over a same-tick ack/confirm:
    if the escalation deadline has already passed by the time this is
    called (e.g. a single big time jump, or the sim was never ticked
    in between), the incident is ESCALATED regardless of what a later
    stage's window would otherwise have allowed — an alert that only
    "would have" been confirmed in time is not the same as one that was.

    Replace this function's body with a real check (GPS delta since
    evac order, or a responder device ack over LoRa) once that hardware
    exists; `verify_incident()` below doesn't need to change.
    """
    if incident.state in (VerifyState.CONFIRMED, VerifyState.ESCALATED):
        return

    t = now if now is not None else time.time()
    elapsed = incident.elapsed_s(t)

    if elapsed >= VERIFY.escalation_after_s:
        incident.state = VerifyState.ESCALATED
        incident.escalated_at = t
        incident.history.append(
            f"No confirmation by t={elapsed:.0f}s — ESCALATING to higher command"
        )
        return

    if incident.state == VerifyState.AWAITING_ACK:
        if elapsed >= VERIFY.acknowledgement_window_s * 0.4:
            # Deterministic-ish: ack lands a bit before its window closes
            incident.state = VerifyState.AWAITING_MOVEMENT
            incident.acknowledged_at = t
            incident.history.append(
                f"Responder acknowledged at t={elapsed:.0f}s"
            )
            return

    if incident.state == VerifyState.AWAITING_MOVEMENT:
        if elapsed >= VERIFY.gps_movement_window_s * 0.6:
            incident.state = VerifyState.CONFIRMED
            incident.confirmed_at = t
            incident.history.append(
                f"GPS movement confirmed at t={elapsed:.0f}s — closed loop verified"
            )
            return


def verify_incident(incident: Incident, now: float | None = None) -> Incident:
    """
    Advance an incident's verification state by one tick. Pure function
    over the Incident dataclass — safe to call every UI refresh.
    """
    simulate_field_response(incident, now)
    return incident
