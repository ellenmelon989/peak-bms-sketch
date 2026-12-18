from dataclasses import dataclass


@dataclass
class Limits:
    v_max: float = 3.95
    v_min: float = 2.0
    t_max: float = 60.
    debounce: float = .2
    comms_timeout: float = .5
    v_tau: float = .1
    updown: bool = True


class BMS:
    def __init__(self, lim=None):
        self.lim = lim or Limits()
        self.timers = {"OV": 0., "UV": 0., "OT": 0.}
        self.last_rx = 0.
        self.fault = None
        self.v_filt = None

    @property
    def open_cmd(self):
        return self.fault is not None

    def update(self, t, dt, frame):
        if self.fault:
            return
        if frame is None:
            if t - self.last_rx >= self.lim.comms_timeout:
                self.fault = "COMMS"
            return
        self.last_rx = t
        v, temp = frame
        a = dt / (self.lim.v_tau + dt)
        self.v_filt = v.copy() if self.v_filt is None else self.v_filt + a * (v - self.v_filt)
        v = self.v_filt
        conds = {
            "OV": v.max() > self.lim.v_max,
            "UV": v.min() < self.lim.v_min,
            "OT": temp.max() > self.lim.t_max,
        }
        for k, c in conds.items():
            if c:
                self.timers[k] += dt
            else:
                self.timers[k] = max(0., self.timers[k] - dt) if self.lim.updown else 0.
            if self.timers[k] >= self.lim.debounce - 1e-9:
                self.fault = k
                return
