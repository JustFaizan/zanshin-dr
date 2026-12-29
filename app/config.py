"""
app/config.py

Central place for every tunable constant. Nothing else in the codebase
should hardcode a threshold, baud rate, or map coordinate — import it
from here so the whole system can be re-tuned from one file.

All thresholds are illustrative defaults, not calibrated to any real
site or standard. See DISCLAIMER.md.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SerialConfig:
    baud_rate: int = 115200
    read_timeout_s: float = 0.2


@dataclass(frozen=True)
class HazardThresholds:
    # Water depth (cm) above which a node is considered in flood-critical state
    water_depth_critical_cm: float = 75.0
    # Water depth (cm) above which a node is "watch" (elevated but not critical)
    water_depth_watch_cm: float = 55.0

    # Vibration / landslide — dominant FFT frequency band energy (0-1 normalized)
    vibration_critical_energy: float = 0.75
    vibration_watch_energy: float = 0.50

    # Gas/smoke — MQ-2/MQ-135 style analog reading (0-1 normalized)
    gas_critical_ppm_norm: float = 0.80
    gas_watch_ppm_norm: float = 0.55

    # Air quality — PM2.5 (µg/m³), CPCB-aligned bands
    aqi_pm25_critical: float = 250.0
    aqi_pm25_watch: float = 120.0


@dataclass(frozen=True)
class VerifyConfig:
    """
    Parameters for the closed-loop Verify stage: after a CRITICAL alert
    (and simulated evacuation order), the system expects field
    confirmation — e.g. GPS movement or a responder acknowledgement —
    within a bounded window. No confirmation within that window
    triggers an escalation.
    """
    acknowledgement_window_s: float = 45.0
    gps_movement_window_s: float = 90.0
    escalation_after_s: float = 90.0


@dataclass(frozen=True)
class RscoreWeights:
    """
    Weights for the Response Reliability Score:
        Rscore = w1*D + w2*A + w3*C + w4*T + w5*G
    D=Detection, A=Acknowledgement, C=Communication, T=Time Compliance, G=Coverage.
    Must sum to 1.0 for Rscore to land in [0, 100].
    """
    detection: float = 0.25       # w1
    acknowledgement: float = 0.20  # w2
    communication: float = 0.20    # w3
    time_compliance: float = 0.20  # w4
    coverage: float = 0.15         # w5


@dataclass(frozen=True)
class MapConfig:
    # Default map center — Indore, MP (change to your own site)
    center_lat: float = 22.7196
    center_lon: float = 75.8577
    zoom_start: int = 14
    tiles: str = "CartoDB positron"
    inundation_radius_m: int = 450


@dataclass(frozen=True)
class AppConfig:
    project_name: str = "ZANSHIN-DR"
    project_full_name: str = (
        "Zero-latency Autonomous Network for Situational Hydrological "
        "Inundation and Disaster Response"
    )
    node_id: str = "NODE-01-UPSTREAM"
    telemetry_log_max_frames: int = 30
    refresh_interval_s: float = 1.0


SERIAL = SerialConfig()
THRESHOLDS = HazardThresholds()
VERIFY = VerifyConfig()
RSCORE_WEIGHTS = RscoreWeights()
MAP = MapConfig()
APP = AppConfig()
