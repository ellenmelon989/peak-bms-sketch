# Test Report: TP-BMS-001 BMS Protection Verification (SIL)

Run: 2026-12-18 · Procedure: [PROCEDURE.md](../PROCEDURE.md) · Result: **6/6 PASS**

Limits under test: OV 3.95 V · UV 2.0 V · OT 60.0 °C · debounce 200 ms · comms timeout 500 ms · response req ≤ 1000 ms

| Case | Req | Expected | Observed | t_cross (s) | t_open (s) | Response (ms) | Result |
|---|---|---|---|---|---|---|---|
| TC-01 nominal cycling | REQ-05 | no trip | no trip | - | - | - | **PASS** |
| TC-02 single-sample glitch | REQ-05 | no trip | no trip | - | - | - | **PASS** |
| TC-03 cell over-voltage | REQ-01 | OV | OV | 59.99 | 60.11 | 120 | **PASS** |
| TC-04 cell under-voltage | REQ-02 | UV | UV | 114.00 | 114.27 | 270 | **PASS** |
| TC-05 over-temp, 45C ambient | REQ-03 | OT | OT | 83.29 | 83.53 | 240 | **PASS** |
| TC-06 comms loss | REQ-04 | COMMS | COMMS | 10.00 | 10.54 | 540 | **PASS** |

t_cross = first sample where the true (plant) value breaks the limit. For comms, = first dropped frame.
t_open = first sample with contactor open (BMS cmd + 50 ms actuation).

![traces](traces.png)

![rev compare](rev_compare.png)

## Findings
- **Rev A debounce failed TC-03/04.** Original logic reset the debounce timer to 0 whenever a sample came back under the limit. With ~5 mV noise and a slow OV ramp (~1.7 mV/s), measured V chattered across the limit and the trip took 3.01 s on OV (seed 0), failing the 1 s req.
- **Rev B fix:** 100 ms low-pass on cell voltage + up/down debounce counter (decrements instead of resetting). Worst case over 20 noise seeds: OV 0.83 s, UV 0.69 s. TC-01/02 still show no nuisance trips.
- Takeaway: response time should be verified at slow ramp rates near the limit, not only with step faults. A step-injected OV would have passed Rev A.

## Notes
- TC-02 confirms debounce rejects a single 4.2 V sample. Real rig should also check sustained sensor drift, not just spikes.
- TC-05 hits the OT limit ~78 s after a 300 W hot spot starts at 45 °C ambient. With passive cooling, margin to OT depends heavily on site ambient, so this case should be swept over ambient on the real system.
- Response times are dominated by debounce + contactor delay. On hardware, t_open should come from contactor aux contact or a current-sense drop, not the BMS command.
