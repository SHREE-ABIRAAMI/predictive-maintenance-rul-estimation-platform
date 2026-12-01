# CFM56 / Commercial Turbofan High Pressure Compressor (HPC) Overhaul Manual
**Document ID**: TS-ENG-HPC-402  
**Revision**: 4.2  
**Effective Date**: 2026-01-15  
**Applicability**: Turbofan Engines, HPC Stage 1-9 Assemblies

---

## 1. Overview and Thermal/Pneumatic Symptoms
The High Pressure Compressor (HPC) operates at extreme rotational velocity and compression ratios. Degradation primarily manifests as:
1. **FOD (Foreign Object Damage)** or blade tip erosion leading to increased blade tip clearance.
2. **Elevated Exhaust Gas Temperature (EGT) / LPT Outlet Temperature (Sensor s4)**: As HPC efficiency degrades, additional fuel flow is required to sustain demanded core speed (`s9`/`s14`), causing EGT to rise by 15°R to 45°R above nominal baseline.
3. **High Pressure Compressor Static Pressure Drop (Sensor s11)**: Static pressure at the HPC outlet drops as leakage across seal rings increases.
4. **HPC Outlet Total Pressure Variations (Sensor s7)**: Characteristic drop in compression ratio accompanied by increased fuel-to-air ratio.

---

## 2. Threshold Limits and Inspection Criteria
- **Mild Degradation**: Sensor `s4` (LPT outlet temp) drift between +5°R and +15°R above baseline; Sensor `s11` within ±0.5 psia.
  - *Action*: Schedule borescope inspection within 50 flight cycles.
- **Moderate Degradation**: Sensor `s4` drift > +20°R; Sensor `s11` drop > 0.8 psia; Anomaly severity score between 50% and 75%.
  - *Action*: Inspect HPC Stage 5-8 stator vanes and rotor blade leading edges within 20 flight cycles.
- **Critical Degradation**: Sensor `s4` drift > +30°R; static pressure `s11` drop > 1.5 psia; core speed vibration / anomaly score > 80%; RUL estimate $\le 25$ cycles.
  - *Action*: **IMMEDIATE ENGINE GROUNDING**. Perform emergency borescope inspection for stator vane cracking or compressor stall precursors. Do not dispatch aircraft.

---

## 3. Disassembly and Repair Procedure
1. Disconnect high-pressure fuel supply manifold and pneumatic bleed lines (Sensor `s20`/`s21`).
2. Extract high-pressure spool assembly using Tooling J-44280.
3. Measure blade tip clearances across stages 3, 5, and 8 using feeler gauges. Max allowable clearance: 0.045 inches.
4. Replace worn labyrinth seals and stage 7 thermal barrier coatings.

