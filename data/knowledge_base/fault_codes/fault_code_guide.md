# Turbofan Engine Diagnostics & Fault Code Reference Guide
**Document ID**: TS-FAULT-REF-2026  
**Revision**: 2.1  
**Author**: Engine Systems Engineering

---

## Fault Code Index

### FAULT-CODE: HPC-EGT-EXCEED-01
- **Title**: High Pressure Compressor Efficiency Loss / EGT Margin Exceedance
- **Primary Sensors**: `s4` (LPT outlet temp), `s3` (HPC outlet temp), `s11` (HPC static pressure)
- **Symptom**: Steady increase in sensor `s4` (>25°R above baseline) combined with static pressure drops on `s11`.
- **Root Cause**: Thermal barrier spallation, blade erosion, or tip clearance widening on compressor stages 6-8.
- **Recommended Maintenance Action**:
  - Perform water wash of the compressor spool.
  - If delta EGT persists >15°R after wash, perform borescope inspection of compressor rotor blades.
  - Check fuel nozzle spray patterns.

---

### FAULT-CODE: BRG-VIB-ANOMALY-02
- **Title**: High Spool Rotor Imbalance / Bearing Vibration
- **Primary Sensors**: `s8` (Fan physical speed), `s9` (Core physical speed), `s14` (Corrected core speed)
- **Symptom**: Isolation Forest anomaly score > 0.70 with simultaneous upward frequency shifts on sensor `s9`.
- **Root Cause**: Number 4 bearing ball wear or damper ring degradation.
- **Recommended Maintenance Action**:
  - Check magnetic chip detectors (MCD) for ferrous debris.
  - Drain scavenge oil filter and send oil sample for Spectrometric Oil Analysis (SOAP).
  - Verify bearing cavity pressure differential.

---

### FAULT-CODE: BLD-VALVE-LEAK-03
- **Title**: Transient Bleed Valve (TBV) / Coolant Bleed Seal Leak
- **Primary Sensors**: `s20` (HPT coolant bleed), `s21` (LPT coolant bleed), `s12` (fuel ratio)
- **Symptom**: Drops in coolant bleed flows (`s20`, `s21`) exceeding 5% below baseline during cruise or high power.
- **Root Cause**: Actuator piston seal degradation or sticky solenoid valve.
- **Recommended Maintenance Action**:
  - Inspect pneumatic actuator lines for leakage.
  - Cycle TBV manually with maintenance ground test box.
  - Replace valve assembly if stroke time exceeds 1.2 seconds.

