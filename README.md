# bms-hil

Small software-in-the-loop harness for BMS protection testing: fault injection → pass/fail → auto report. It sketches how I'd structure HIL verification for a grid ESS, from procedure to report.

- `PROCEDURE.md`: test procedure TP-BMS-001
- `plant.py`: 16s cell string, NFPP-like OCV curve, passive lumped thermal model
- `bms.py`: protection logic stub (OV/UV/OT/comms, filter + debounce)
- `harness.py`: runs scenarios, injects faults, measures response time
- `scenarios.py`: TC-01 to TC-06
- `test_protection.py`: pytest, swept over noise seeds
- `report.py`: generates `report/report.md` + plots

```
pip install numpy matplotlib pytest
pytest -q
python report.py
```

**Main finding:** the first debounce implementation passed step faults but took 3 s to trip on a slow, noisy OV ramp (req ≤ 1 s). Fixed with a low-pass filter + up/down counter. See [report/report.md](report/report.md).

All limits, cell params and the OCV curve are placeholders, not real datasheet values.
