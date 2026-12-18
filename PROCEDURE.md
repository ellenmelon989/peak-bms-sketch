# TP-BMS-001: BMS Protection Functional Verification

Rev B · Author: Ellen Yu · Status: draft, SIL only

## 1. Purpose
Verify the BMS detects cell OV, UV, OT and loss of comms and opens the main contactors within the required time, without nuisance trips during normal operation.

## 2. Requirements under test
All values are placeholders I picked. Real limits would come from the cell datasheet and the system FMEA.

| ID | Requirement |
|---|---|
| REQ-01 | Any cell > 3.95 V → contactors open ≤ 1000 ms after the limit is crossed |
| REQ-02 | Any cell < 2.0 V → contactors open ≤ 1000 ms |
| REQ-03 | Any cell temp > 60 °C → contactors open ≤ 1000 ms |
| REQ-04 | No valid measurement frame for 500 ms → contactors open ≤ 1000 ms after the last frame |
| REQ-05 | No trip during normal cycling or a single-sample sensor glitch |

## 3. Setup
**Current (SIL):** Python plant model (16s string, NFPP-like OCV curve, lumped passive thermal model) → noisy measurement → BMS logic → contactor model (50 ms actuation).

**On a real HIL rig this would become:**
- Cell emulator channels driving the BMS voltage-sense inputs, with thermistor emulation on the temp inputs
- Real BMS hardware + firmware under test
- Fault injection through emulator setpoints, CAN frame suppression (comms loss), and relay-switched opens/shorts
- Contactor state read from an aux contact or a pack current-sense drop, not the BMS command

## 4. Preconditions
- BMS powered, no active faults, contactors closed
- All cells within ±20 mV of each other unless the case says otherwise
- Logging at ≥ 100 Hz on cell V, cell T, pack I, contactor state, BMS fault code

## 5. Test cases

| Case | Req | Initial state | Stimulus | Pass criteria |
|---|---|---|---|---|
| TC-01 | 05 | SOC 50%, 25 °C | ±50 A square wave, 20 s period, 60 s | No fault, contactors closed throughout |
| TC-02 | 05 | Same as TC-01 | Cell 3 reads 4.2 V for one sample at t = 20 s | No fault |
| TC-03 | 01 | SOC 95%, cell 7 at 97.5% | +100 A charge until trip | Fault = OV, response ≤ 1000 ms |
| TC-04 | 02 | SOC 10%, cell 2 at 4% | −100 A discharge until trip | Fault = UV, response ≤ 1000 ms |
| TC-05 | 03 | SOC 50%, **45 °C ambient** | +50 A, 300 W hot spot on cell 11 from t = 5 s | Fault = OT, response ≤ 1000 ms |
| TC-06 | 04 | Same as TC-01 | Drop all measurement frames from t = 10 s | Fault = COMMS, open ≤ 1000 ms after the last frame |

pytest runs each case over 5 noise seeds and TC-01 over 20.

## 6. Steps (each case)
1. Set the initial state and confirm the preconditions
2. Start logging, then apply the stimulus
3. Record t_cross (first sample where the true value breaks the limit) and t_open (first sample with the contactor open)
4. Response = t_open − t_cross. Compare to the pass criteria
5. Reset the BMS and clear faults before the next case

## 7. Reporting
`python report.py` generates `report/report.md` with the results table, traces and findings.

## 8. Open questions (things I'd want to know on the real system)
- What are the real OV/UV/OT thresholds and debounce times, and are there separate warning/derate levels before the hard trip?
- How is "contactor open" timed on the bench: aux contact, current sense, or BMS command?
- Since the system is passively cooled, is OT verified across a site-ambient sweep, and how does module chamber data get extrapolated to container level?
- Does the BMS fail safe on a stuck or drifting sensor, not just a dropped frame?
