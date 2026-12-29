# ZANSHIN-DR Firmware

Optional. The dashboards (`app/web_server.py`, `app/main.py`) run on a built-in
synthetic multi-hazard simulation — you do **not** need any hardware to
run or demo the project.

If you want to show live sensor input:

1. Open `esp32_node/esp32_node.ino` in the Arduino IDE (or PlatformIO).
2. Select your ESP32 board and COM port.
3. Flash it.
4. Plug the board in before launching the app — `app/hardware/serial_reader.py`
   auto-detects the first available serial port and switches over
   automatically. No config change needed.

Packet schema (one line of JSON per reading, 115200 baud). Every field
below is optional except `node_id` — the dashboard classifies whatever
hazard channels are present and skips the rest, so a water-only node
still works fine:

```json
{"node_id":"NODE-01-UPSTREAM","water_depth_cm":52.31,"vibration_energy":0.12,"gas_ppm_norm":0.08,"pm25":35.0,"flow_rate_mps":1.35,"battery_v":3.94,"mesh_rssi_dbm":-65}
```

| Field | Sensor | Range |
|---|---|---|
| `water_depth_cm` | JSN-SR04T ultrasonic / pressure probe | cm |
| `vibration_energy` | MPU6050 + on-device FFT band energy | 0.0–1.0 |
| `gas_ppm_norm` | MQ-2 / MQ-135 | 0.0–1.0 |
| `pm25` | PMS5003 laser dust sensor | µg/m³ |
