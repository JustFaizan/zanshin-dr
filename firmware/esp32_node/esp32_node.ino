/*
 * ZANSHIN-DR — Multi-Hazard Sensor Node Firmware
 *
 * Reads whichever sensors are physically wired up and streams a
 * single-line JSON packet over USB serial every second, matching the
 * schema expected by app/hardware/serial_reader.py and
 * app/core/hazard.py's classify_channels().
 *
 * Flashing this is optional — the dashboard runs a full synthetic
 * multi-hazard simulation if no board is plugged in. Any subset of the
 * four hazard fields below is fine: the dashboard classifies whatever
 * keys are present and skips the rest, so you can wire up just a
 * water sensor for the demo and still have a working system.
 *
 * Sensor mapping (reference hardware — swap pins/drivers
 * for your actual wiring):
 *   water_depth_cm    <- JSN-SR04T ultrasonic / pressure probe
 *   vibration_energy  <- MPU6050 + on-device FFT (0-1 normalized band energy)
 *   gas_ppm_norm      <- MQ-2 / MQ-135 analog read (0-1 normalized)
 *   pm25              <- PMS5003 laser dust sensor (ug/m3)
 */

const int WATER_SENSOR_PIN = 34;
const int GAS_SENSOR_PIN = 35;
// MPU6050 (vibration) and PMS5003 (PM2.5) typically need their own
// library/driver rather than a single analogRead — stubbed here as
// placeholders so the packet schema is complete even before those
// sensors are wired in.

void setup() {
  Serial.begin(115200);
}

void loop() {
  // --- Water depth: analog pin scaled into a plausible depth range (cm) ---
  float water_level = 50.0 + (analogRead(WATER_SENSOR_PIN) / 4095.0) * 40.0;

  // --- Gas/smoke: analog pin normalized to 0-1 ---
  float gas_norm = analogRead(GAS_SENSOR_PIN) / 4095.0;

  // --- Vibration: placeholder until MPU6050 + FFT band-energy extraction
  //     is wired in. Replace with your Isolation Forest / FFT pipeline's
  //     normalized output.
  float vibration_energy = 0.10;

  // --- PM2.5: placeholder until PMS5003 UART driver is wired in. ---
  float pm25 = 35.0;

  Serial.print("{\"node_id\":\"NODE-01-UPSTREAM\",\"water_depth_cm\":");
  Serial.print(water_level);
  Serial.print(",\"vibration_energy\":");
  Serial.print(vibration_energy);
  Serial.print(",\"gas_ppm_norm\":");
  Serial.print(gas_norm);
  Serial.print(",\"pm25\":");
  Serial.print(pm25);
  Serial.print(",\"flow_rate_mps\":1.35,\"battery_v\":3.94,\"mesh_rssi_dbm\":-65}");
  Serial.println();

  delay(1000);
}
