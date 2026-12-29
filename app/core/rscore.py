"""
app/core/rscore.py

Response Reliability Score (Rscore) — the project's central metric,
measuring the system's own performance rather than just the hazard:

    Rscore = w1*D + w2*A + w3*C + w4*T + w5*G

    D = Detection      — accuracy/speed of sensor-to-alert
    A = Acknowledgement — % of alerts confirmed by a responder
    C = Communication   — network uptime / packet delivery
    T = Time Compliance — adherence to golden-hour benchmarks
    G = Coverage        — geographic/last-mile reach

Each sub-score is a 0-100 value; Rscore is their weighted sum (weights
configured in app.config.RSCORE_WEIGHTS, which sum to 1.0), so Rscore
also lands in [0, 100].

This MVP computes each sub-score from the single-node telemetry and
verify-state signals available today. Swap any one `_score_*` function
for a real fleet-wide calculation once multiple nodes and a message
broker exist — the weighted-sum contract stays the same.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.config import RSCORE_WEIGHTS, VERIFY
from app.core.verify import Incident, VerifyState


@dataclass(frozen=True)
class RscoreBreakdown:
    detection: float
    acknowledgement: float
    communication: float
    time_compliance: float
    coverage: float
    total: float


def _score_detection(telemetry: dict) -> float:
    """
    Detection sub-score: proxy for signal quality. Uses mesh RSSI as a
    stand-in for sensor-to-alert confidence — stronger signal, higher
    confidence the reading is trustworthy. Roadmap: replace with actual
    detection-latency measurement once multi-node timestamps exist.
    """
    rssi = telemetry.get("mesh_rssi_dbm", -70)
    # RSSI typically ranges roughly -30 (excellent) to -100 (unusable)
    normalized = max(0.0, min(1.0, (rssi + 100) / 70))
    return round(normalized * 100, 1)


def _score_acknowledgement(incident: Incident | None) -> float:
    """Acknowledgement sub-score: 100 if a responder has acked, 0 if not yet / no incident."""
    if incident is None:
        return 100.0  # no active incident to acknowledge — nothing pending
    if incident.state in (
        VerifyState.AWAITING_MOVEMENT,
        VerifyState.CONFIRMED,
    ):
        return 100.0
    if incident.state == VerifyState.ESCALATED:
        return 0.0
    return 0.0  # still AWAITING_ACK


def _score_communication(telemetry: dict) -> float:
    """
    Communication sub-score: battery voltage as a proxy for node health
    (a dying node drops packets before it dies outright). Roadmap:
    replace with real packet-delivery-ratio once a message broker
    (MQTT) is in the loop.
    """
    battery_v = telemetry.get("battery_v", 3.7)
    # Li-ion nominal range ~3.0 (empty) to 4.2 (full)
    normalized = max(0.0, min(1.0, (battery_v - 3.0) / 1.2))
    return round(normalized * 100, 1)


def _score_time_compliance(incident: Incident | None) -> float:
    """
    Time-compliance sub-score: how close the (simulated) field response
    came to the configured golden-hour-style windows, scored 100 at
    t=0 decaying linearly to 0 at the escalation deadline.
    """
    if incident is None:
        return 100.0
    if incident.state == VerifyState.ESCALATED:
        return 0.0
    if incident.state == VerifyState.CONFIRMED and incident.confirmed_at:
        elapsed = incident.confirmed_at - incident.opened_at
    else:
        elapsed = incident.elapsed_s()
    deadline = VERIFY.escalation_after_s
    normalized = max(0.0, 1.0 - (elapsed / deadline))
    return round(normalized * 100, 1)


def _score_coverage(telemetry: dict) -> float:
    """
    Coverage sub-score: placeholder for last-mile geographic reach.
    A single-node MVP has exactly one node reporting, so this is fixed
    at 100 (that one node is "covered"). Roadmap: real value once a
    fleet of nodes exists — coverage = nodes reporting / nodes expected.
    """
    return 100.0 if telemetry.get("node_id") else 0.0


def compute_rscore(telemetry: dict, incident: Incident | None = None) -> RscoreBreakdown:
    """Compute the full Rscore breakdown for the current telemetry + incident state."""
    d = _score_detection(telemetry)
    a = _score_acknowledgement(incident)
    c = _score_communication(telemetry)
    t = _score_time_compliance(incident)
    g = _score_coverage(telemetry)

    total = (
        RSCORE_WEIGHTS.detection * d
        + RSCORE_WEIGHTS.acknowledgement * a
        + RSCORE_WEIGHTS.communication * c
        + RSCORE_WEIGHTS.time_compliance * t
        + RSCORE_WEIGHTS.coverage * g
    )

    return RscoreBreakdown(
        detection=d,
        acknowledgement=a,
        communication=c,
        time_compliance=t,
        coverage=g,
        total=round(total, 1),
    )
