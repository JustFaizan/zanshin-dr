"""
app/web_server.py

FastAPI web console for ZANSHIN-DR: a JSON API plus a static HTML/JS
dashboard that polls it.

Run with:
    uvicorn app.web_server:app --reload

Endpoints:
    GET  /                       dashboard (static HTML)
    POST /api/auth/login         exchange credentials for a bearer token
    POST /api/auth/reset-request print a one-time reset code to the terminal
    POST /api/auth/reset-password
    GET  /api/state              current telemetry, hazard levels, incident, Rscore   [auth]
    POST /api/scenario           select a scenario override                           [auth]
    WS   /ws/telemetry?token=... push the same state every two seconds                [auth]

State is held in process memory and shared by all clients; it resets
when the server restarts.
"""

from __future__ import annotations

import asyncio
import time
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect, status
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config import APP, MAP, THRESHOLDS
from app.core.auth import (
    authenticate_user,
    create_access_token,
    generate_otp,
    reset_password_with_otp,
    user_exists,
    verify_token,
)
from app.core.hazard import classify_channels, is_critical, overall_hazard_level
from app.core.rscore import compute_rscore
from app.core.scenarios import Scenario, apply_scenario, parse_scenario
from app.core.telemetry import get_telemetry
from app.core.verify import is_expired, open_incident, verify_incident

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = PROJECT_ROOT / "app" / "static"

app = FastAPI(title=f"{APP.project_name} API", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

_bearer = HTTPBearer(auto_error=False)


class StateStore:
    """In-memory state shared by every client of this server process."""

    def __init__(self) -> None:
        self.scenario: Scenario = Scenario.LIVE
        self.telemetry_log: list[dict] = []
        self.incident = None


state_store = StateStore()


class LoginBody(BaseModel):
    username: str
    password: str


class ScenarioBody(BaseModel):
    scenario: str


class ResetRequestBody(BaseModel):
    username: str


class ResetPasswordBody(BaseModel):
    username: str
    otp: str
    new_password: str


def require_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> str:
    """Dependency: resolve the bearer token to a username or reject with 401."""
    username = verify_token(credentials.credentials) if credentials else None
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return username


@app.get("/")
def read_index():
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/auth/login")
def api_login(body: LoginBody):
    if not authenticate_user(body.username, body.password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return {
        "success": True,
        "token": create_access_token(body.username),
        "username": body.username,
    }


@app.post("/api/auth/reset-request")
def api_reset_request(body: ResetRequestBody):
    # Same response whether or not the user exists, so the endpoint
    # can't be used to discover valid usernames.
    if user_exists(body.username):
        generate_otp(body.username)
    return {"success": True, "message": "If the user exists, a reset code was printed to the server terminal."}


@app.post("/api/auth/reset-password")
def api_reset_password(body: ResetPasswordBody):
    ok, message = reset_password_with_otp(body.username, body.otp, body.new_password)
    if not ok:
        raise HTTPException(status_code=400, detail=message)
    return {"success": True, "message": message}


@app.post("/api/scenario")
def set_scenario(body: ScenarioBody, _user: str = Depends(require_user)):
    scenario = parse_scenario(body.scenario)
    if scenario is None:
        valid = ", ".join(s.value for s in Scenario)
        raise HTTPException(status_code=400, detail=f"Unknown scenario. Use one of: {valid}")

    state_store.scenario = scenario
    state_store.incident = None
    return {"success": True, "scenario": scenario.value}


def build_state() -> dict:
    """Advance the pipeline by one tick and return the full console state."""
    telemetry = apply_scenario(get_telemetry(), state_store.scenario)

    level = overall_hazard_level(telemetry)
    channels = classify_channels(telemetry)
    critical = is_critical(telemetry)

    incident = state_store.incident
    if critical and incident is None:
        incident = open_incident(telemetry.get("node_id", APP.node_id))
        state_store.incident = incident

    if incident is not None:
        verify_incident(incident)
        if is_expired(incident):
            state_store.incident = None

    rscore = compute_rscore(telemetry, incident)

    state_store.telemetry_log.append(
        {
            "timestamp": time.strftime("%H:%M:%S"),
            "water_depth_cm": telemetry.get("water_depth_cm", 0.0),
            "flow_rate_mps": telemetry.get("flow_rate_mps", 0.0),
        }
    )
    state_store.telemetry_log = state_store.telemetry_log[-APP.telemetry_log_max_frames :]

    incident_data = None
    if incident is not None:
        incident_data = {
            "state": incident.state.value,
            "elapsed_s": int(incident.elapsed_s()),
            "history": incident.history,
        }

    return {
        "scenario": state_store.scenario.value,
        "telemetry": telemetry,
        "hazard_level": level.value,
        "channels": {name: lvl.value for name, lvl in channels.items()},
        "critical": critical,
        "rscore": {
            "total": rscore.total,
            "detection": rscore.detection,
            "acknowledgement": rscore.acknowledgement,
            "communication": rscore.communication,
            "time_compliance": rscore.time_compliance,
            "coverage": rscore.coverage,
        },
        "incident": incident_data,
        "telemetry_log": state_store.telemetry_log,
        "thresholds": {
            "water_depth_critical_cm": THRESHOLDS.water_depth_critical_cm,
            "water_depth_watch_cm": THRESHOLDS.water_depth_watch_cm,
        },
        "map_config": {
            "center_lat": MAP.center_lat,
            "center_lon": MAP.center_lon,
            "zoom_start": MAP.zoom_start,
            "inundation_radius_m": MAP.inundation_radius_m,
        },
    }


@app.get("/api/state")
def get_state(_user: str = Depends(require_user)):
    return build_state()


@app.websocket("/ws/telemetry")
async def websocket_telemetry(websocket: WebSocket, token: str = ""):
    if not verify_token(token):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()
    try:
        while True:
            await websocket.send_json(build_state())
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        pass
