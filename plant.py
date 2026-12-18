import numpy as np

# placeholder 
SOC_PTS = np.array([0, .05, .1, .5, .9, .95, 1.])
OCV_PTS = np.array([2.0, 2.6, 2.9, 3.1, 3.35, 3.6, 3.9])


class Pack:
    def __init__(self, n=16, cap_ah=100., r_ohm=1e-3, soc=.5, t_amb=25., c_th=1500., h=2.):
        self.n = n
        self.cap = cap_ah * 3600
        self.r = r_ohm
        self.soc = np.broadcast_to(np.asarray(soc, float), (n,)).copy()
        self.t_amb = t_amb
        self.temp = np.full(n, float(t_amb))
        self.c_th = c_th
        self.h = h  # passive: W/K to ambient, no fans
        self.q_fault = np.zeros(n)
        self.closed = True

    def ocv(self):
        return np.interp(self.soc, SOC_PTS, OCV_PTS)

    def step(self, dt, i):
        i = i if self.closed else 0.
        self.soc = np.clip(self.soc + i * dt / self.cap, 0, 1)
        q = i**2 * self.r + self.q_fault
        self.temp += dt * (q - self.h * (self.temp - self.t_amb)) / self.c_th
        return self.ocv() + i * self.r, self.temp.copy(), i
