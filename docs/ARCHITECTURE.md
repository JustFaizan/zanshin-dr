# ZANSHIN-DR — Architecture

## 1. Core idea

Most disaster-tech projects are **sensor-centric**: they add another
sensor and stop at the alert. ZANSHIN-DR is **orchestration-centric**: an
alert is not "done" when it fires, only when a field response has been
verified. The system is built around a four-stage loop:

```mermaid
flowchart LR
    S[Sense] --> U[Understand] --> D[Decide] --> V[Verify]
    V -. feedback .-> S
```

| Stage | What it does | Module |
|---|---|---|
| **Sense** | Intake from a sensor node, or a simulation fallback | `app/core/telemetry.py`, `app/hardware/serial_reader.py`, `app/core/simulation.py` |
| **Understand** | Per-channel classification and fusion into one overall level | `app/core/hazard.py` |
| **Decide** | Open a tracked incident when the level is CRITICAL | `app/web_server.py`, `app/main.py` |
| **Verify** | Closed-loop confirmation (acknowledgement, movement); escalate on timeout | `app/core/verify.py` |

Overlaid on all four stages is the **Response Reliability Score (Rscore)**:
the system grading its own response, not only the hazard
(`app/core/rscore.py`).

## 2. Why the Verify stage matters

Many alerting systems stop at "alert broadcast". Here, an incident moves
through `AWAITING_ACK → AWAITING_MOVEMENT → CONFIRMED`, or ends in
`ESCALATED` if the field response does not arrive in time. In this
prototype the field response is **simulated** deterministically
(`simulate_field_response()`); replacing that single function with a real
responder acknowledgement or GPS check leaves the rest of the loop intact.

## 3. Hazard channels

Each channel is classified NORMAL / WATCH / CRITICAL independently, then
fused with a "most severe channel wins" rule.

| Channel | Reference sensor | Field |
|---|---|---|
| Flood | JSN-SR04T ultrasonic / pressure probe | `water_depth_cm` |
| Landslide / vibration | MPU6050 + FFT band energy | `vibration_energy` |
| Gas / smoke | MQ-2 / MQ-135 | `gas_ppm_norm` |
| Air quality | PMS5003 (PM2.5) | `pm25` |

Every field is optional. A node that reports only `water_depth_cm` works;
`classify_channels()` skips absent keys. Threshold values live in
`app/config.py` and are illustrative (see [DISCLAIMER.md](../DISCLAIMER.md)).

## 4. Response Reliability Score

```
Rscore = w1·D + w2·A + w3·C + w4·T + w5·G      (weights 0.25 / 0.20 / 0.20 / 0.20 / 0.15)
```

- **D**etection: signal-quality proxy (mesh RSSI)
- **A**cknowledgement: share of alerts confirmed by a responder
- **C**ommunication: node health proxy (battery voltage)
- **T**ime compliance: how close the response came to the target window
- **G**eographic coverage: fixed at 100 for a single node

Weights live in `app/config.py` (`RSCORE_WEIGHTS`) and sum to 1.0, so the
score stays within 0–100. Each sub-score is a proxy with a documented
replacement once real multi-node data exists (see `app/core/rscore.py`).

## 5. Data flow

```mermaid
flowchart TD
    ESP[ESP32 node<br/>optional] --> SR[serial_reader.py<br/>fails soft to None]
    SR --> TEL[telemetry.py<br/>get_telemetry]
    SIM[simulation.py<br/>synthetic waveforms] --> TEL
    TEL --> SCN[scenarios.py<br/>demo overrides]
    SCN --> HAZ[hazard.py<br/>classify + fuse]
    HAZ -->|CRITICAL| VER[verify.py<br/>open incident, track response]
    HAZ --> RS[rscore.py]
    VER --> RS
    HAZ --> UI
    VER --> UI
    RS --> UI
    UI[FastAPI console + Streamlit dashboard]
```

## 6. Two front ends, one core

| Entry point | Stack | Notes |
|---|---|---|
| `uvicorn app.web_server:app` | FastAPI, REST + WebSocket, static HTML (Tailwind, Leaflet, Chart.js) | Token-protected API |
| `streamlit run app/main.py` | Streamlit + Folium | Same core modules, same login |

Both use `app/core/auth.py` for authentication and `app/core/scenarios.py`
for demo scenarios, so behaviour is consistent between them.

### API

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/` | – | Console page |
| POST | `/api/auth/login` | – | Returns a bearer token |
| POST | `/api/auth/reset-request` | – | Issues a one-time code (printed to the server terminal) |
| POST | `/api/auth/reset-password` | – | Sets a new password with the code |
| GET | `/api/state` | Bearer | Telemetry, channels, incident, Rscore, thresholds |
| POST | `/api/scenario` | Bearer | Set `live`, `nominal`, `flood` or `fire` |
| WS | `/ws/telemetry?token=…` | Token | Streams the same state |

## 7. Design choices

- **`core/` has no UI imports.** Classification, simulation, verification
  and scoring are plain Python and unit-tested independently.
- **`hardware/` never raises.** Every failure (no port, busy board, bad
  packet, missing `pyserial`) resolves to `None`, so telemetry falls back
  to the simulation safely.
- **One place for magic numbers.** Thresholds, verification windows, Rscore
  weights and map centre are in `app/config.py`.
- **Scenarios are overrides, not special cases.** `apply_scenario()` returns
  a modified copy of a telemetry frame, so every scenario passes through
  the same hazard engine as real data.
- **No credentials in source.** Admin password and signing key come from
  environment variables or are generated at startup.

## 8. Roadmap

1. Probabilistic sensor fusion (e.g. Isolation Forest) in place of "most severe wins".
2. Real responder hardware (LoRa handheld) with a GPS-based movement check.
3. Satellite and weather feed ingestion for wide-area corroboration.
4. Multi-node fleet over LoRaWAN; real coverage and detection-latency scores.
5. CAP-based alert dispatch (SMS / IVR).
6. Offline routing over a pre-downloaded road graph.
7. Vendor the front-end libraries so the console works without internet.
8. Persistent storage (SQLite / PostGIS) and a user database.
