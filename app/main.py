"""
app/main.py

ZANSHIN-DR — Streamlit command dashboard.

Run with:  streamlit run app/main.py

A FastAPI + static-HTML front end with the same pipeline lives in
app/web_server.py.
"""

import sys
from pathlib import Path

# Ensure project root is always in Python's import search path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import time
import streamlit as st
from streamlit_folium import st_folium

from app.config import APP, THRESHOLDS
from app.core.auth import verify_token
from app.core.hazard import HazardLevel, is_critical
from app.core.rscore import compute_rscore
from app.core.scenarios import Scenario, apply_scenario
from app.core.telemetry import get_telemetry
from app.core.verify import is_expired, open_incident, verify_incident
from app.ui.login import render_login_page
from app.ui.dashboard import (
    hazard_level_for,
    render_alert_banner,
    render_hazard_channel_row,
    render_kpi_row,
    render_rscore_panel,
    render_trend_chart,
    render_verify_panel,
)
from app.ui.tactical_map import build_tactical_map

st.set_page_config(
    page_title=f"{APP.project_name} | Tactical Command Hub",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Professional CSS injection for Light Theme Royal Blue & White UI depth, sidebars, headers, and footers
st.markdown(
    """
    <style>
    /* Global Styling & Light Theme Royal Blue Enhancements */
    .stApp {
        background-color: #ffffff;
        color: #24292e;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    /* Persistent Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #f4f6f9;
        border-right: 1px solid #e1e4e8;
    }
    
    /* Header Branding */
    .tactical-header {
        background: linear-gradient(90deg, #f8f9fa 0%, rgba(31,111,235,0.08) 100%);
        border: 1px solid #e1e4e8;
        border-left: 5px solid #1f6feb;
        padding: 1.2rem 1.8rem;
        border-radius: 8px;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    
    /* Footer Styling */
    .tactical-footer {
        margin-top: 3rem;
        padding: 1.5rem 0;
        border-top: 1px solid #e1e4e8;
        text-align: center;
        color: #586069;
        font-size: 0.85rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _update_telemetry_log(telemetry: dict) -> None:
    if "telemetry_log" not in st.session_state:
        st.session_state.telemetry_log = []

    st.session_state.telemetry_log.append(
        {
            "timestamp": time.strftime("%H:%M:%S"),
            "water_depth_cm": telemetry.get("water_depth_cm", 0.0),
            "flow_rate_mps": telemetry.get("flow_rate_mps", 0.0),
        }
    )

    max_frames = APP.telemetry_log_max_frames
    if len(st.session_state.telemetry_log) > max_frames:
        st.session_state.telemetry_log = st.session_state.telemetry_log[-max_frames:]


def _update_incident(telemetry: dict, critical: bool):
    incident = st.session_state.get("incident")

    if critical and incident is None:
        incident = open_incident(telemetry.get("node_id", APP.node_id))
        st.session_state.incident = incident

    if incident is not None:
        verify_incident(incident)
        if is_expired(incident):
            st.session_state.incident = None

    return st.session_state.get("incident")


def check_terminal_trigger() -> str:
    """
    Optional scenario override from a `trigger.txt` file in the project
    root containing FLOOD, FIRE or NOMINAL — handy for driving the demo
    from a second terminal (`echo FLOOD > trigger.txt`).
    """
    trigger_file = PROJECT_ROOT / "trigger.txt"
    try:
        value = trigger_file.read_text().strip().upper()
    except OSError:
        return ""
    return value if value in {"FLOOD", "FIRE", "NOMINAL"} else ""


def render_header(username: str) -> None:
    st.markdown(
        f"""
        <div class="tactical-header">
            <div>
                <h1 style="color: #1f6feb; margin: 0; font-size: 1.6rem; font-weight: 800; letter-spacing: 0.5px;">
                    🛡️ {APP.project_name} — Tactical Command Dashboard
                </h1>
                <p style="color: #586069; margin: 4px 0 0 0; font-size: 0.9rem;">
                    {APP.project_full_name}
                </p>
            </div>
            <div style="text-align: right;">
                <span style="background: rgba(31,111,235,0.1); color: #1f6feb; border: 1px solid #1f6feb; padding: 6px 12px; border-radius: 6px; font-size: 0.85rem; font-weight: 600;">
                    👤 Commander: {username}
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    st.markdown(
        f"""
        <div class="tactical-footer">
            <p style="margin: 0;">
                <b>{APP.project_name}</b> &nbsp;|&nbsp; 
                Prototype: simulated data, not for operational or life-safety use
            </p>
            <p style="margin: 4px 0 0 0; font-size: 0.75rem; color: #6a737d;">
                MIT licensed · See DISCLAIMER.md
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    # Check JWT Authentication
    token = st.session_state.get("jwt_token")
    username = verify_token(token) if token else None

    if not username:
        render_login_page()
        return

    # -------------------------------------------------------------
    # PERSISTENT SIDEBAR NAVIGATION & SCENARIO CONTROLS
    # -------------------------------------------------------------
    st.sidebar.markdown(
        f"""
        <div style="text-align: center; padding: 10px 0 20px 0; border-bottom: 1px solid #e1e4e8;">
            <h2 style="color: #1f6feb; margin: 0; font-size: 1.25rem;">🛡️ {APP.project_name}</h2>
            <p style="color: #586069; font-size: 0.8rem; margin: 4px 0 0 0;">Tactical Command Sidebar</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.sidebar.markdown("### 🧭 Navigation")
    nav_page = st.sidebar.radio(
        "Select Tactical View:",
        [
            "📊 Command Dashboard & Map",
            "🔬 Advanced Telemetry & Logs",
            "📋 SOP & System Architecture",
        ],
        label_visibility="collapsed"
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🎮 Disaster Scenario Controls")
    st.sidebar.markdown(f"**Active Commander:** `{username}`")
    
    # Check if a terminal trigger exists
    terminal_mode = check_terminal_trigger()
    if terminal_mode:
        st.sidebar.warning(f"Terminal Trigger Active: `{terminal_mode}`")

    scenario_options = {
        "🔁 Live feed (hardware or auto-cycling simulation)": Scenario.LIVE,
        "🟢 Nominal state (baseline)": Scenario.NOMINAL,
        "🚨 Severe flash flood (inundation)": Scenario.FLOOD,
        "🔥 Wildfire surge (thermal anomaly)": Scenario.FIRE,
    }
    scenario_label = st.sidebar.selectbox("Inject disaster scenario:", list(scenario_options))
    scenario = scenario_options[scenario_label]

    # A trigger.txt file, if present, takes precedence over the dropdown.
    trigger_map = {"FLOOD": Scenario.FLOOD, "FIRE": Scenario.FIRE, "NOMINAL": Scenario.NOMINAL}
    scenario = trigger_map.get(terminal_mode, scenario)

    st.sidebar.markdown("---")
    st.sidebar.markdown("### ⚙️ Node Configuration")
    st.sidebar.text(f"Node ID: {APP.node_id}")
    st.sidebar.text("Mesh protocol: ESP-NOW / LoRa (planned)")
    st.sidebar.text("Auth session: active (JWT)")

    if st.sidebar.button("🔒 Logout Commander", use_container_width=True):
        st.session_state.jwt_token = None
        st.session_state.username = None
        st.rerun()

    # Sense, then apply the selected scenario override
    telemetry = apply_scenario(get_telemetry(), scenario)

    # -------------------------------------------------------------
    # DECIDE & VERIFY PIPELINE
    # -------------------------------------------------------------
    _update_telemetry_log(telemetry)
    level: HazardLevel = hazard_level_for(telemetry)
    critical = is_critical(telemetry)
    incident = _update_incident(telemetry, critical)
    rscore = compute_rscore(telemetry, incident)

    # -------------------------------------------------------------
    # RENDER SELECTED PAGE VIEW
    # -------------------------------------------------------------
    render_header(username)

    if nav_page == "📊 Command Dashboard & Map":
        render_alert_banner(telemetry, level)
        render_hazard_channel_row(telemetry)
        render_kpi_row(telemetry)

        st.markdown("<div style='height: 15px;'></div>", unsafe_allow_html=True)

        left_col, right_col = st.columns([3, 2])

        with left_col:
            st.markdown("#### 🗺️ Tactical Evacuation & Threat Map")
            tactical_map = build_tactical_map(telemetry, critical)
            st_folium(
                tactical_map,
                key="tactical_map_canvas",
                width=720,
                height=450,
                returned_objects=[]
            )
            st.markdown("<div style='height: 15px;'></div>", unsafe_allow_html=True)
            render_verify_panel(incident)

        with right_col:
            render_trend_chart(st.session_state.telemetry_log)
            st.markdown("<div style='height: 15px;'></div>", unsafe_allow_html=True)
            render_rscore_panel(rscore)

    elif nav_page == "🔬 Advanced Telemetry & Logs":
        st.markdown("### 🔬 Advanced Multi-Channel Sensor Analytics")
        st.markdown("Detailed diagnostic logs from deployed field nodes and environmental sensors.")
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Water Depth Stage", f"{telemetry.get('water_depth_cm')} cm", f"Critical threshold: > {THRESHOLDS.water_depth_critical_cm} cm")
            st.metric("Stream Flow Velocity", f"{telemetry.get('flow_rate_mps')} m/s", "Torrential Monitor")
            st.metric("Gas / Smoke PPM", f"{telemetry.get('gas_smoke_ppm', 15.0)} ppm", "Nominal Air")
        with col2:
            st.metric("Node Battery Voltage", f"{telemetry.get('battery_v')} V", "Solar Recharging")
            st.metric("Mesh Signal RSSI", f"{telemetry.get('mesh_rssi_dbm')} dBm", "Direct Peer Link")
            st.metric("Sensor Temperature", f"{telemetry.get('temp_c', 28.5)} °C", "Ambient Thermal")

        st.markdown("#### 📋 Complete Telemetry History Buffer")
        import pandas as pd
        if "telemetry_log" in st.session_state and st.session_state.telemetry_log:
            df_log = pd.DataFrame(st.session_state.telemetry_log)
            st.dataframe(df_log, use_container_width=True)
        else:
            st.info("No logs recorded yet.")

    elif nav_page == "📋 SOP & System Architecture":
        st.markdown("### 📋 Standard Operating Procedures & System Architecture")
        st.markdown(
            """
            <div style="background: #ffffff; padding: 1.5rem; border-radius: 10px; border: 1px solid #e1e4e8; box-shadow: 0 2px 8px rgba(0,0,0,0.03);">
                <h4>ZANSHIN-DR: multi-hazard disaster response and early-warning architecture</h4>
                <hr style="border-color: #e1e4e8;">
                <p><b>Core Pillars of ZANSHIN-DR:</b></p>
                <ul>
                    <li><b>Understand Stage:</b> Multi-sensor data fusion (Ultrasonic water depth, vibration/seismic landslide sensors, MQ-2 gas/smoke monitors, and DHT22 thermal sensors) communicating over localized ESP-NOW / LoRa peer-to-peer RF mesh.</li>
                    <li><b>Decide Stage:</b> Edge intelligence running locally on field nodes without relying on cloud availability, ensuring zero latency during network blackouts.</li>
                    <li><b>Verify Stage:</b> Automated closed-loop responder tracking that demands first responder radio acknowledgement and GPS movement confirmation within a configured window, escalating automatically if unacknowledged.</li>
                    <li><b>Rscore Index:</b> Weighted reliability scoring algorithm evaluating Detection (D), Acknowledgement (A), Communication (C), Time Compliance (T), and Coverage (G).</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    render_footer()

    # Auto refresh loop (2 seconds ensures iframe finishes rendering)
    time.sleep(2)
    st.rerun()


if __name__ == "__main__":
    main()
