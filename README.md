<div align="center">

# 🛡️ ZANSHIN-DR

**Zero-latency Autonomous Network for Situational Hydrological Inundation and Disaster Response**

A multi-hazard early-warning prototype that doesn't stop at the alert: it senses, decides, and then **verifies that the field response actually happened**, escalating automatically when it doesn't.

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-console-009688?logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B?logo=streamlit&logoColor=white)
![ESP32](https://img.shields.io/badge/ESP32-firmware-E7352C?logo=espressif&logoColor=white)
![Tests](https://img.shields.io/badge/tests-63%20passing-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-prototype-orange)

<img src="docs/images/console-flood.png" alt="ZANSHIN-DR tactical console during a flood incident" width="900">

</div>

> **⚠️ Safety notice.** ZANSHIN-DR is a research and demonstration prototype running on **simulated data**. It is not certified or calibrated for real-world use and must **never** be the basis for evacuation or other emergency decisions. See [DISCLAIMER.md](DISCLAIMER.md).

## Table of contents

1. [Why this project](#why-this-project)
2. [Features](#features)
3. [Screenshots](#screenshots)
4. [How it works](#how-it-works)
5. [Quick start](#quick-start)
6. [Demo scenarios](#demo-scenarios)
7. [Hazard channels and thresholds](#hazard-channels-and-thresholds)
8. [Verify loop](#verify-loop)
9. [Response Reliability Score](#response-reliability-score)
10. [API reference](#api-reference)
11. [Configuration](#configuration)
12. [Hardware (optional)](#hardware-optional)
13. [Testing](#testing)
14. [Project structure](#project-structure)
15. [Tech stack](#tech-stack)
16. [Known limitations](#known-limitations)
17. [Roadmap](#roadmap)
18. [License and disclaimer](#license-and-disclaimer)

## Why this project

Most disaster-tech systems are **sensor-centric**: they add another sensor and stop once an alert is sent. But an alert only matters if someone acts on it. ZANSHIN-DR is **orchestration-centric**: an incident is not "done" when it fires, only when a responder has acknowledged it and movement toward safety has been confirmed. If that doesn't happen in time, the incident escalates.

The name comes from the Japanese martial-arts term *zanshin* (残心), "remaining mind": staying alert after the action is complete.

## Features

| Area | What you get |
|---|---|
| **Closed-loop response** | Sense → Understand → Decide → Verify, with tracked incident states and automatic escalation |
| **Multi-hazard sensing** | Flood depth, landslide vibration, gas/smoke and PM2.5, each classified NORMAL / WATCH / CRITICAL |
| **Sensor fusion** | "Most severe channel wins", with per-channel detail kept visible |
| **Self-grading** | Response Reliability Score (0–100) built from five sub-scores |
| **Two front ends** | FastAPI + WebSocket tactical console, and a Streamlit dashboard, sharing one core |
| **Hardware optional** | Reads JSON packets from an ESP32 over serial; falls back to a built-in simulation |
| **Demo scenarios** | Live, Nominal, Flood and Fire, switchable from the UI |
| **Authentication** | bcrypt hashing, signed JWTs, one-time-code reset, protected API and WebSocket |
| **Tested** | 63 pytest tests covering hazard logic, scenarios, verification, auth and the HTTP API |
| **CI** | GitHub Actions runs the test suite on Python 3.10 and 3.12 |

## Screenshots

### FastAPI tactical console

| Sign in | Nominal |
|---|---|
| <img src="docs/images/console-login.png" alt="Login screen"> | <img src="docs/images/console-nominal.png" alt="Console in nominal state"> |
| Token-based login with password reset | All four channels NORMAL; no incident |

| Flood scenario | Fire scenario |
|---|---|
| <img src="docs/images/console-flood.png" alt="Flood incident with Verify panel and Rscore"> | <img src="docs/images/console-fire.png" alt="Fire scenario with gas channel critical"> |
| Flood channel CRITICAL, Verify panel awaiting acknowledgement, Rscore breakdown | Gas/smoke channel CRITICAL with the incident opened |

### Streamlit dashboard

<img src="docs/images/streamlit-dashboard.png" alt="Streamlit dashboard" width="900">

*Screenshots were captured with simulated data. The map background is blank in these images because map tiles load from the internet.*

## How it works

<div align="center">
<img src="docs/images/loop.png" alt="Sense, Understand, Decide, Verify loop" width="900">
</div>

| Stage | What happens | Module |
|---|---|---|
| **Sense** | Telemetry from an ESP32 node over serial, or the built-in simulation | `app/core/telemetry.py`, `app/hardware/serial_reader.py`, `app/core/simulation.py` |
| **Understand** | Each channel is classified, then fused into one overall level | `app/core/hazard.py` |
| **Decide** | A CRITICAL level opens a tracked incident | `app/web_server.py`, `app/main.py` |
| **Verify** | Acknowledgement and movement are tracked; timeouts escalate | `app/core/verify.py` |

The full data-flow diagram and design notes are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Quick start

Requires **Python 3.10+**.

```bash
git clone https://github.com/JustFaizan/zanshin-dr.git
cd zanshin-dr
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Option A: FastAPI tactical console

```bash
uvicorn app.web_server:app --reload
```

Open <http://127.0.0.1:8000>.

### Option B: Streamlit dashboard

```bash
streamlit run app/main.py
```

### Signing in

On first start the server creates an `admin` account. If you haven't set a password, a random one is **printed once in the terminal**. To choose your own:

```bash
export ZDR_ADMIN_PASSWORD="your-password-here"     # Windows PowerShell: $env:ZDR_ADMIN_PASSWORD="..."
export ZDR_JWT_SECRET="a-long-random-string"       # optional; random on every start if unset
```

"Reset Password" prints a one-time code to the server terminal. Nothing is sent by e-mail or SMS.

## Demo scenarios

| Scenario | What it forces | Expected result |
|---|---|---|
| **Live** | Nothing: hardware if connected, otherwise the cycling simulation | Varies over time |
| **Nominal** | Calm values on every channel | All NORMAL, no incident |
| **Flood** | Water depth 168 cm, flow 6.8 m/s | Flood channel CRITICAL, incident opens |
| **Fire** | Gas level 0.92 (normalised), smoke 420 ppm, 52 °C, water calmed | Gas channel CRITICAL, incident opens |

Switching scenario clears any active incident. In the Streamlit app you can also write `flood`, `fire` or `nominal` into a `trigger.txt` file in the project root to switch from a second terminal (`echo flood > trigger.txt`).

## Hazard channels and thresholds

| Channel | Reference sensor | Field | WATCH at | CRITICAL at |
|---|---|---|---|---|
| Flood | JSN-SR04T ultrasonic / pressure probe | `water_depth_cm` | 55 cm | 75 cm |
| Landslide / vibration | MPU6050 + FFT band energy | `vibration_energy` | 0.50 | 0.75 |
| Gas / smoke | MQ-2 / MQ-135 | `gas_ppm_norm` | 0.55 | 0.80 |
| Air quality | PMS5003 | `pm25` (µg/m³) | 120 | 250 |

Every field is optional: a node that reports only water depth works, and absent channels are skipped. The overall level is the most severe channel. These values are **illustrative defaults** in [`app/config.py`](app/config.py), not site-calibrated.

## Verify loop

<div align="center">
<img src="docs/images/incident-states.png" alt="Incident state machine" width="620">
</div>

| Setting | Default | Meaning |
|---|---|---|
| `acknowledgement_window_s` | 45 s | Time allowed for a responder acknowledgement |
| `gps_movement_window_s` | 90 s | Time allowed for movement confirmation |
| `escalation_after_s` | 90 s | Overall deadline before escalation |

In this prototype the field response is **simulated** deterministically (`simulate_field_response()`). Replacing that one function with a real responder acknowledgement or GPS check leaves the rest of the loop unchanged. A resolved incident stays on screen for 20 seconds before clearing.

## Response Reliability Score

```
Rscore = 0.25·D + 0.20·A + 0.20·C + 0.20·T + 0.15·G
```

| Sub-score | Weight | Measures | Prototype proxy |
|---|---|---|---|
| **D** Detection | 0.25 | Signal quality | Mesh RSSI |
| **A** Acknowledgement | 0.20 | Alerts confirmed by a responder | Verify outcomes |
| **C** Communication | 0.20 | Node and link health | Battery voltage |
| **T** Time compliance | 0.20 | Response vs target window | Verify timing |
| **G** Geographic coverage | 0.15 | Last-mile reach | Fixed at 100 (single node) |

Weights sum to 1.0, so the score always lands between 0 and 100.

## API reference

All `/api` routes except login and password reset need an `Authorization: Bearer <token>` header.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/` | none | Console page |
| POST | `/api/auth/login` | none | Returns a bearer token |
| POST | `/api/auth/reset-request` | none | Issues a one-time code (printed to the server terminal) |
| POST | `/api/auth/reset-password` | none | Sets a new password using the code |
| GET | `/api/state` | Bearer | Telemetry, channels, incident, Rscore, thresholds, map config |
| POST | `/api/scenario` | Bearer | Set `live`, `nominal`, `flood` or `fire` |
| WS | `/ws/telemetry?token=…` | Token | Streams the same state |

Example:

```bash
TOKEN=$(curl -s -X POST localhost:8000/api/auth/login \
  -H 'content-type: application/json' \
  -d '{"username":"admin","password":"your-password-here"}' | python -c 'import sys,json;print(json.load(sys.stdin)["token"])')

curl -s -X POST localhost:8000/api/scenario \
  -H "Authorization: Bearer $TOKEN" -H 'content-type: application/json' \
  -d '{"scenario":"flood"}'

curl -s localhost:8000/api/state -H "Authorization: Bearer $TOKEN"
```

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `ZDR_ADMIN_USER` | `admin` | Admin username created at startup |
| `ZDR_ADMIN_PASSWORD` | random, printed once | Admin password (minimum 8 characters) |
| `ZDR_JWT_SECRET` | random per start | Key used to sign login tokens |

Everything else (thresholds, Verify windows, Rscore weights, map centre, serial baud rate) lives in [`app/config.py`](app/config.py). A template is in [`.env.example`](.env.example).

## Hardware (optional)

Flash [`firmware/esp32_node/esp32_node.ino`](firmware/esp32_node/esp32_node.ino) to an ESP32 and plug it in before starting the app. The serial reader auto-detects the board and switches from simulation to live data. Each reading is one line of JSON at 115200 baud:

```json
{"node_id":"NODE-01-UPSTREAM","water_depth_cm":52.31,"vibration_energy":0.12,"gas_ppm_norm":0.08,"pm25":35.0,"flow_rate_mps":1.35,"battery_v":3.94,"mesh_rssi_dbm":-65}
```

Only `node_id` is required. Wiring notes and the full field table are in [firmware/README.md](firmware/README.md).

## Testing

```bash
pip install -r requirements-dev.txt
pytest
```

| Test file | Covers |
|---|---|
| `test_hazard.py`, `test_hazard_multi.py` | Threshold classification, multi-channel fusion |
| `test_scenarios.py` | Each scenario lands in the band it claims, including the Fire regression |
| `test_verify.py` | Incident lifecycle, escalation, resolution hold |
| `test_rscore.py` | Score bounds and weights |
| `test_simulation.py` | Synthetic waveform ranges |
| `test_auth.py` | Hashing, tokens, expiry, forged tokens, one-time codes, lockout |
| `test_web_api.py` | 401 without token, login, scenarios, state shape, WebSocket auth |

## Project structure

```text
zanshin-dr/
├── app/
│   ├── core/            auth, hazard, rscore, scenarios, simulation, telemetry, verify
│   ├── hardware/        ESP32 serial reader
│   ├── ui/              Streamlit views (dashboard, login, tactical map)
│   ├── static/          FastAPI console (index.html)
│   ├── config.py        thresholds, windows, weights, map settings
│   ├── web_server.py    FastAPI app (REST + WebSocket)
│   └── main.py          Streamlit entry point
├── docs/                architecture notes and images
├── firmware/            ESP32 sketch and packet format
├── tests/               pytest suite
├── DISCLAIMER.md
├── LICENSE
└── requirements.txt
```

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Dashboard | Streamlit, Folium |
| Web console | HTML, Tailwind CSS, Leaflet, Chart.js |
| Auth | bcrypt, PyJWT |
| Hardware link | pyserial, ESP32 (Arduino) |
| Tests / CI | pytest, httpx, GitHub Actions |

## Known limitations

| Limitation | Detail |
|---|---|
| Simulated data | Everything is simulated unless you flash and connect a node |
| Internet for the UI | The web console loads Tailwind, Leaflet, Chart.js and map tiles from CDNs |
| In-memory accounts | Users reset on restart; there is no database |
| Simulated field response | The Verify loop's responder is a scripted rule, not a real device |
| Single node | Coverage score is fixed; no multi-node fusion yet |
| Latency | The "< 180 ms" figure is a design target, not a measurement |
| Thresholds | Illustrative, not site-calibrated |

## Roadmap

- [ ] Probabilistic sensor fusion (e.g. Isolation Forest) in place of "most severe wins"
- [ ] Real responder hardware (LoRa handheld) with GPS-based movement check
- [ ] Satellite and weather feed ingestion
- [ ] Multi-node fleet over LoRaWAN
- [ ] CAP-based alert dispatch (SMS / IVR)
- [ ] Offline routing over a pre-downloaded road graph
- [ ] Vendor the front-end libraries so the console works offline
- [ ] Persistent storage and a user database

## License and disclaimer

Released under the [MIT License](LICENSE). Provided "as is", without warranty or liability; see [DISCLAIMER.md](DISCLAIMER.md).

Copyright © 2026 Faizan Ahmed Khan, Aditya Vashistha, Hanisha Agrawal, Ankita Saniyal, Avni Makode, Bhawya Jain
