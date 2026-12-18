from dataclasses import dataclass, field
from typing import Callable
import numpy as np

from plant import Pack
from bms import BMS, Limits

CONTACTOR_DELAY = .05


@dataclass
class Scenario:
    name: str
    req: str
    current: Callable[[float], float]
    duration: float
    pack_kw: dict = field(default_factory=dict)
    faults: list = field(default_factory=list)  # (t, kind, *args)
    noise_v: float = .005
    expect: str | None = None


@dataclass
class Result:
    sc: Scenario
    fault: str | None
    t_cross: float | None
    t_open: float | None
    log: dict

    @property
    def response(self):
        if self.t_cross is None or self.t_open is None:
            return None
        return self.t_open - self.t_cross


def run(sc, dt=.01, lim=None, seed=0):
    lim = lim or Limits()
    p = Pack(**sc.pack_kw)
    b = BMS(lim)
    rng = np.random.default_rng(seed)
    t_cmd = None
    log = {k: [] for k in ("t", "vmax", "vmin", "tmax", "i", "closed", "vmeas")}

    for k in range(int(round(sc.duration / dt))):
        t = k * dt
        drop, glitch = False, None
        for ft, kind, *a in sc.faults:
            if kind == "heat" and t >= ft:
                p.q_fault[a[0]] = a[1]
            elif kind == "drop" and t >= ft:
                drop = True
            elif kind == "glitch" and abs(t - ft) < dt / 2:
                glitch = a

        v, temp, i = p.step(dt, sc.current(t))
        meas = v + rng.normal(0, sc.noise_v, p.n)
        if glitch:
            meas[glitch[0]] = glitch[1]
        b.update(t, dt, None if drop else (meas, temp))

        if b.open_cmd and t_cmd is None:
            t_cmd = t
        if t_cmd is not None and t - t_cmd >= CONTACTOR_DELAY - 1e-9:
            p.closed = False

        for key, val in zip(log, (t, v.max(), v.min(), temp.max(), i, p.closed, meas.max())):
            log[key].append(val)

    log = {k: np.array(v) for k, v in log.items()}
    opened = ~log["closed"]
    t_open = log["t"][opened.argmax()] if opened.any() else None
    return Result(sc, b.fault, _t_cross(sc, log, lim), t_open, log)


def _t_cross(sc, log, lim):
    if sc.expect == "COMMS":
        return next(ft for ft, kind, *_ in sc.faults if kind == "drop")
    m = {"OV": log["vmax"] > lim.v_max, "UV": log["vmin"] < lim.v_min, "OT": log["tmax"] > lim.t_max}
    if sc.expect in m and m[sc.expect].any():
        return log["t"][m[sc.expect].argmax()]
    return None
