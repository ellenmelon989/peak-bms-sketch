import numpy as np
from harness import Scenario

REQ_S = 1.0  # max time from limit crossing to contactor open


def soc_with(base, cell, val, n=16):
    s = np.full(n, base)
    s[cell] = val
    return s


def square(amp, period):
    return lambda t: amp if (t // (period / 2)) % 2 == 0 else -amp


SCENARIOS = [
    Scenario("TC-01 nominal cycling", "REQ-05", square(50, 20), 60,
             {"soc": .5}),
    Scenario("TC-02 single-sample glitch", "REQ-05", square(50, 20), 40,
             {"soc": .5}, faults=[(20, "glitch", 3, 4.2)]),
    Scenario("TC-03 cell over-voltage", "REQ-01", lambda t: 100, 120,
             {"soc": soc_with(.95, 7, .975)}, expect="OV"),
    Scenario("TC-04 cell under-voltage", "REQ-02", lambda t: -100, 150,
             {"soc": soc_with(.1, 2, .04)}, expect="UV"),
    Scenario("TC-05 over-temp, 45C ambient", "REQ-03", lambda t: 50, 150,
             {"soc": .5, "t_amb": 45}, faults=[(5, "heat", 11, 300)], expect="OT"),
    Scenario("TC-06 comms loss", "REQ-04", square(50, 20), 20,
             {"soc": .5}, faults=[(10, "drop")], expect="COMMS"),
]
