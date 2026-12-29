"""
app/ui/dashboard.py

Streamlit rendering helpers: alert banner, hazard-channel cards, KPI
row, live trend chart, and the Verify / Rscore panels.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from app.config import THRESHOLDS
from app.core.hazard import HazardLevel, classify_channels, overall_hazard_level
from app.core.rscore import RscoreBreakdown
from app.core.verify import Incident, VerifyState

_CHANNEL_LABELS = {
    "flood": "🌊 Flood Stage",
    "landslide": "⛰️ Seismic / Vibration",
    "gas": "🔥 Gas / Smoke PPM",
    "air_quality": "🌫️ Air Quality Index",
}


def _plain(channel: str) -> str:
    """Channel label without its emoji prefix."""
    return _CHANNEL_LABELS.get(channel, channel).split(" ", 1)[-1]


def hazard_level_for(telemetry: dict) -> HazardLevel:
    """Overall fused hazard level across every channel present in the frame."""
    return overall_hazard_level(telemetry)


def render_alert_banner(telemetry: dict, level: HazardLevel) -> None:
    depth = telemetry.get("water_depth_cm", 0.0)
    source = telemetry.get("source", "Node 01")
    channels = classify_channels(telemetry)
    critical_names = ", ".join(_plain(c) for c, l in channels.items() if l == HazardLevel.CRITICAL)
    watch_names = ", ".join(_plain(c) for c, l in channels.items() if l == HazardLevel.WATCH)

    if level == HazardLevel.CRITICAL:
        st.markdown(
            f"""
            <div style="background: linear-gradient(135deg, rgba(217,83,79,0.15), rgba(217,83,79,0.25)); 
                        border-left: 6px solid #d9534f; padding: 1.2rem; border-radius: 8px; margin-bottom: 1.5rem;
                        box-shadow: 0 4px 16px rgba(217, 83, 79, 0.15);">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                    <div>
                        <h3 style="color: #a94442; margin: 0; font-size: 1.25rem;">🚨 CRITICAL EMERGENCY ACTIVE — EVACUATION PROTOCOL ENGAGED</h3>
                        <p style="color: #333333; margin: 4px 0 0 0; font-size: 0.95rem;">
                            Critical threshold exceeded on: <b>{critical_names}</b>. Water stage {depth} cm (critical above {THRESHOLDS.water_depth_critical_cm} cm). Closed-loop verification active. Source: <code>{source}</code>
                        </p>
                    </div>
                    <span style="background: #d9534f; color: white; padding: 6px 14px; border-radius: 20px; font-weight: bold; font-size: 0.85rem; letter-spacing: 1px;">LEVEL 3 BREACH</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    elif level == HazardLevel.WATCH:
        st.markdown(
            f"""
            <div style="background: linear-gradient(135deg, rgba(240,173,78,0.15), rgba(240,173,78,0.25)); 
                        border-left: 6px solid #f0ad4e; padding: 1.2rem; border-radius: 8px; margin-bottom: 1.5rem;
                        box-shadow: 0 4px 16px rgba(240, 173, 78, 0.15);">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                    <div>
                        <h3 style="color: #8a6d3b; margin: 0; font-size: 1.25rem;">⚠️ WATCH ADVISORY — ELEVATED SENSOR THRESHOLDS</h3>
                        <p style="color: #333333; margin: 4px 0 0 0; font-size: 0.95rem;">
                            Elevated readings on: <b>{watch_names}</b>. Water stage {depth} cm. Monitoring continues; no evacuation order issued. Source: <code>{source}</code>
                        </p>
                    </div>
                    <span style="background: #f0ad4e; color: #fff; padding: 6px 14px; border-radius: 20px; font-weight: bold; font-size: 0.85rem; letter-spacing: 1px;">LEVEL 2 WATCH</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"""
            <div style="background: linear-gradient(135deg, rgba(92,184,92,0.15), rgba(92,184,92,0.25)); 
                        border-left: 6px solid #5cb85c; padding: 1.2rem; border-radius: 8px; margin-bottom: 1.5rem;
                        box-shadow: 0 4px 16px rgba(92, 184, 92, 0.15);">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                    <div>
                        <h3 style="color: #3c763d; margin: 0; font-size: 1.25rem;">🟢 ALL CHANNELS NOMINAL</h3>
                        <p style="color: #333333; margin: 4px 0 0 0; font-size: 0.95rem;">
                            Water stage {depth} cm. All monitored channels are within normal bands.
                        </p>
                    </div>
                    <span style="background: #5cb85c; color: white; padding: 6px 14px; border-radius: 20px; font-weight: bold; font-size: 0.85rem; letter-spacing: 1px;">STATUS NORMAL</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_hazard_channel_row(telemetry: dict) -> None:
    """One card per hazard channel present in the frame with royal blue light theme styling."""
    channels = classify_channels(telemetry)
    if not channels:
        return

    st.markdown("#### 🔬 Multi-Hazard Autonomous Sensor Channels (Understand Stage)")
    cols = st.columns(len(channels))
    icon = {HazardLevel.NORMAL: "🟢", HazardLevel.WATCH: "🟡", HazardLevel.CRITICAL: "🔴"}
    
    for col, (channel, level) in zip(cols, channels.items()):
        label = _CHANNEL_LABELS.get(channel, channel)
        color = "#5cb85c" if level == HazardLevel.NORMAL else ("#f0ad4e" if level == HazardLevel.WATCH else "#d9534f")
        with col:
            st.markdown(
                f"""
                <div style="background-color: #ffffff; border: 1px solid {color}; border-top: 4px solid {color};
                            border-radius: 10px; padding: 1rem; text-align: center; box-shadow: 0 4px 12px rgba(0,0,0,0.06);">
                    <div style="font-size: 0.85rem; color: #555; font-weight: 600; text-transform: uppercase;">{label}</div>
                    <div style="font-size: 1.35rem; font-weight: bold; color: {color}; margin-top: 0.5rem;">
                        {icon[level]} {level.value}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_kpi_row(telemetry: dict) -> None:
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(
            f"""
            <div style="background: #ffffff; border-radius: 10px; padding: 1.2rem; border: 1px solid #e1e4e8; border-top: 4px solid #1f6feb; box-shadow: 0 4px 12px rgba(0,0,0,0.05);">
                <div style="font-size: 0.8rem; color: #586069; text-transform: uppercase; font-weight: 600;">Water Depth</div>
                <div style="font-size: 1.8rem; font-weight: 800; color: #1f6feb; margin: 4px 0;">{telemetry.get('water_depth_cm', '—')} <span style="font-size: 1rem; font-weight: normal; color: #586069;">cm</span></div>
                <div style="font-size: 0.75rem; color: #28a745;">Flow Velocity: {telemetry.get('flow_rate_mps', 0)} m/s</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f"""
            <div style="background: #ffffff; border-radius: 10px; padding: 1.2rem; border: 1px solid #e1e4e8; border-top: 4px solid #0366d6; box-shadow: 0 4px 12px rgba(0,0,0,0.05);">
                <div style="font-size: 0.8rem; color: #586069; text-transform: uppercase; font-weight: 600;">Flow Velocity</div>
                <div style="font-size: 1.8rem; font-weight: 800; color: #0366d6; margin: 4px 0;">{telemetry.get('flow_rate_mps', '—')} <span style="font-size: 1rem; font-weight: normal; color: #586069;">m/s</span></div>
                <div style="font-size: 0.75rem; color: #0366d6;">Stream velocity</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f"""
            <div style="background: #ffffff; border-radius: 10px; padding: 1.2rem; border: 1px solid #e1e4e8; border-top: 4px solid #28a745; box-shadow: 0 4px 12px rgba(0,0,0,0.05);">
                <div style="font-size: 0.8rem; color: #586069; text-transform: uppercase; font-weight: 600;">Node Battery</div>
                <div style="font-size: 1.8rem; font-weight: 800; color: #28a745; margin: 4px 0;">{telemetry.get('battery_v', '—')} <span style="font-size: 1rem; font-weight: normal; color: #586069;">V</span></div>
                <div style="font-size: 0.75rem; color: #28a745;">Li-ion cell voltage</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col4:
        st.markdown(
            f"""
            <div style="background: #ffffff; border-radius: 10px; padding: 1.2rem; border: 1px solid #e1e4e8; border-top: 4px solid #6f42c1; box-shadow: 0 4px 12px rgba(0,0,0,0.05);">
                <div style="font-size: 0.8rem; color: #586069; text-transform: uppercase; font-weight: 600;">Mesh RSSI Signal</div>
                <div style="font-size: 1.8rem; font-weight: 800; color: #6f42c1; margin: 4px 0;">{telemetry.get('mesh_rssi_dbm', '—')} <span style="font-size: 1rem; font-weight: normal; color: #586069;">dBm</span></div>
                <div style="font-size: 0.75rem; color: #6f42c1;">Radio link strength</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_trend_chart(telemetry_log: list[dict]) -> None:
    st.markdown("#### 📈 Real-Time Water Stage Telemetry Stream")
    df = pd.DataFrame(telemetry_log)
    if not df.empty:
        st.line_chart(df.set_index("timestamp")["water_depth_cm"], use_container_width=True)
    else:
        st.info("Gathering telemetry stream frames...")

    st.markdown(
        """
        <div style="background: #ffffff; border-radius: 8px; padding: 0.9rem; border: 1px solid #e1e4e8; font-size: 0.85rem; margin-top: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.03);">
            <b>Autonomous Local SOP Architecture:</b><br>
            • <b>Radio mesh:</b> ESP-NOW / LoRa (planned; simulated here)<br>
            • <b>Cloud dependency:</b> <code>none — runs locally</code><br>
            • <b>Dispatch latency:</b> design target <code>&lt; 180 ms</code> (not measured in this prototype)
        </div>
        """,
        unsafe_allow_html=True,
    )


_VERIFY_LABELS = {
    VerifyState.AWAITING_ACK: ("⏳ Awaiting First Responder Radio Acknowledgement", "warning"),
    VerifyState.AWAITING_MOVEMENT: ("📡 Awaiting Field GPS Responder Movement Confirmation", "warning"),
    VerifyState.CONFIRMED: ("✅ Closed-Loop Verified — Response Confirmed & Secured", "success"),
    VerifyState.ESCALATED: ("🚨 ESCALATED — No Field Confirmation Received in Time", "error"),
}


def render_verify_panel(incident: Incident | None) -> None:
    """
    Render the closed-loop Verify stage with professional container styling.
    """
    st.markdown("#### 🛡️ Verify — Closed-Loop Response Tracking")

    if incident is None:
        st.markdown(
            """
            <div style="background: #ffffff; border-radius: 8px; padding: 1rem; border: 1px dashed #cbd5e1; color: #64748b; text-align: center; font-size: 0.9rem;">
                No active incident. The Verify closed-loop protocol opens automatically upon detecting a CRITICAL sensor breach.
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    label, kind = _VERIFY_LABELS[incident.state]
    if kind == "success":
        st.success(label)
    elif kind == "warning":
        st.warning(label)
    else:
        st.error(label)

    with st.expander("📋 Detailed Incident Timeline & Audit Trail", expanded=incident.state == VerifyState.ESCALATED):
        for line in incident.history:
            st.markdown(f"- `{line}`")


def render_rscore_panel(breakdown: RscoreBreakdown) -> None:
    """Render the Response Reliability Score with enhanced depth and metrics."""
    st.markdown("#### 🎯 Response Reliability Score (Rscore)")
    
    col_a, col_b = st.columns([1, 2])
    with col_a:
        st.markdown(
            f"""
            <div style="background: linear-gradient(135deg, #1f6feb 0%, #0366d6 100%); 
                        border: 2px solid #1f6feb; border-radius: 12px; padding: 1.2rem; text-align: center; color: white; box-shadow: 0 4px 16px rgba(31,111,235,0.2);">
                <div style="font-size: 0.8rem; font-weight: bold; text-transform: uppercase; letter-spacing: 0.5px;">Overall Rscore</div>
                <div style="font-size: 2.4rem; font-weight: 900; margin: 4px 0;">{breakdown.total}</div>
                <div style="font-size: 0.75rem; opacity: 0.85;">Out of 100 Maximum Index</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_b:
        cols = st.columns(5)
        cols[0].metric("D", f"{breakdown.detection}", "Detect")
        cols[1].metric("A", f"{breakdown.acknowledgement}", "Ack")
        cols[2].metric("C", f"{breakdown.communication}", "Comm")
        cols[3].metric("T", f"{breakdown.time_compliance}", "Time")
        cols[4].metric("G", f"{breakdown.coverage}", "Cover")
