# Standard Operating Procedure (SOP): Unscheduled Engine Grounding and Hot Section Borescope
**Document ID**: SOP-ENG-OPS-109  
**Revision**: 3.0  
**Department**: Powerplant Maintenance Operations

---

## 1. Trigger Conditions
This SOP is triggered automatically when any monitored asset meets any of the following criteria:
1. Model-predicted Remaining Useful Life (RUL) falls below 25 flight cycles.
2. Fleet Risk Classification evaluates to `CRITICAL` or `HIGH` with Isolation Forest anomaly score exceeding 0.75.
3. Unscheduled EGT/LPC/HPC thermal margin exceedance on Sensors `s2`, `s3`, or `s4`.

---

## 2. Immediate Safety & Grounding Protocol
1. **Dispatcher Notification**: Notify maintenance control center (MCC) to remove the aircraft from scheduled revenue service before departure.
2. **Cool-down Sequence**: Maintain engine in idle or motoring mode for a minimum of 5 minutes prior to fuel cut-off to prevent thermal rotor bow.
3. **Lockout / Tagout (LOTO)**: Secure cockpit engine start levers with red maintenance tags and trip circuit breakers CB-701 (Starter Ignition) and CB-704 (FADEC Primary Channel).

---

## 3. High Pressure Section Borescope Protocol
1. Remove igniter plug A and borescope access port plugs at 3, 6, and 9 o'clock positions on compressor casing.
2. Insert flexible video borescope (4.0mm OD, dual view) into HPC Stage 6-9 rotor blades.
3. Inspect for:
   - Thermal distress / oxidation burn marks on blade tips.
   - Micro-cracks on blade root fillets.
   - Delamination of abradable seal material.
4. Record high-definition video and tag footage with Engine Serial Number (ESN) and current operational flight cycle.

