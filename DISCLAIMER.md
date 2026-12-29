# Disclaimer

ZANSHIN-DR is a **research and demonstration prototype**. It is published
for learning, experimentation and portfolio purposes.

## Not for life-safety use

- The software has **not** been tested, validated, calibrated or certified
  for any real-world flood, landslide, gas, fire or air-quality monitoring
  deployment.
- It **must not** be used as the sole or primary basis for evacuation,
  rescue, emergency-response or any other safety-critical decision.
- All data shown by default is **simulated**. Overrides such as the
  "Flood" and "Fire" scenarios are demonstration inputs, not measurements.
- Hazard thresholds, Rscore weights and verification timing windows in
  `app/config.py` are **illustrative defaults**. They are not derived from
  any specific site, standard or regulator guidance.
- Latency figures mentioned in the documentation are design targets, not
  measured results.
- The reference firmware is example code. Sensors, wiring and enclosures
  must be independently engineered, calibrated and tested.

## No warranty, no liability

The software is provided "AS IS", without warranty of any kind, express or
implied, as set out in the [MIT License](LICENSE). To the maximum extent
permitted by applicable law, the author(s) and contributors accept no
responsibility or liability for any loss, damage, injury or other
consequence arising from the use, misuse, modification or deployment of
this software or any derivative of it, including decisions made or not
made on the basis of its output.

Anyone who deploys or adapts this project does so entirely at their own
risk and is responsible for compliance with all applicable laws, standards
and official warning procedures. Always follow instructions from the
relevant public authorities.

## Security

The bundled authentication is a demonstration of the pattern (hashed
passwords, signed tokens, one-time codes printed to the terminal). Accounts
are held in memory, and the password-reset code is not delivered by SMS or
e-mail. Do not expose the demo server to the public internet as is.
