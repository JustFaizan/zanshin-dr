"""
tests/test_web_api.py

End-to-end checks of the FastAPI console: auth is enforced, scenarios
change the reported state, and bad input is rejected.
"""

import pytest
from fastapi.testclient import TestClient

from app.web_server import app, state_store

client = TestClient(app)
PASSWORD = "test-password-123"


@pytest.fixture(autouse=True)
def _reset_state():
    from app.core.scenarios import Scenario

    state_store.scenario = Scenario.LIVE
    state_store.incident = None
    state_store.telemetry_log = []
    yield


@pytest.fixture()
def auth_headers():
    res = client.post("/api/auth/login", json={"username": "admin", "password": PASSWORD})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['token']}"}


def test_index_is_served():
    assert client.get("/").status_code == 200


def test_login_rejects_bad_password():
    res = client.post("/api/auth/login", json={"username": "admin", "password": "nope"})
    assert res.status_code == 401


def test_state_requires_authentication():
    assert client.get("/api/state").status_code == 401
    assert client.get("/api/state", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_scenario_requires_authentication():
    assert client.post("/api/scenario", json={"scenario": "flood"}).status_code == 401


def test_state_shape(auth_headers):
    body = client.get("/api/state", headers=auth_headers).json()
    for key in ("telemetry", "hazard_level", "channels", "critical", "rscore", "incident", "thresholds", "map_config"):
        assert key in body


def test_flood_scenario_goes_critical_and_opens_incident(auth_headers):
    assert client.post("/api/scenario", json={"scenario": "flood"}, headers=auth_headers).status_code == 200
    body = client.get("/api/state", headers=auth_headers).json()
    assert body["scenario"] == "flood"
    assert body["hazard_level"] == "CRITICAL"
    assert body["channels"]["flood"] == "CRITICAL"
    assert body["incident"]["state"] == "AWAITING_ACK"


def test_fire_scenario_goes_critical(auth_headers):
    client.post("/api/scenario", json={"scenario": "fire"}, headers=auth_headers)
    body = client.get("/api/state", headers=auth_headers).json()
    assert body["channels"]["gas"] == "CRITICAL"
    assert body["critical"] is True


def test_nominal_scenario_is_normal_and_closes_incident(auth_headers):
    client.post("/api/scenario", json={"scenario": "flood"}, headers=auth_headers)
    client.get("/api/state", headers=auth_headers)
    client.post("/api/scenario", json={"scenario": "nominal"}, headers=auth_headers)
    body = client.get("/api/state", headers=auth_headers).json()
    assert body["hazard_level"] == "NORMAL"
    assert body["incident"] is None


def test_unknown_scenario_is_rejected(auth_headers):
    res = client.post("/api/scenario", json={"scenario": "meteor"}, headers=auth_headers)
    assert res.status_code == 400


def test_reset_request_does_not_reveal_whether_user_exists():
    real = client.post("/api/auth/reset-request", json={"username": "admin"})
    fake = client.post("/api/auth/reset-request", json={"username": "ghost"})
    assert real.status_code == fake.status_code == 200
    assert real.json() == fake.json()


def test_websocket_rejects_missing_token():
    with pytest.raises(Exception):
        with client.websocket_connect("/ws/telemetry"):
            pass


def test_websocket_streams_state_with_valid_token(auth_headers):
    token = auth_headers["Authorization"].split()[1]
    with client.websocket_connect(f"/ws/telemetry?token={token}") as ws:
        body = ws.receive_json()
    assert "hazard_level" in body
