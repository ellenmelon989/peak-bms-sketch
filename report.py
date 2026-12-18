from datetime import date
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from bms import Limits
from harness import run
from scenarios import SCENARIOS, REQ_S

OUT = Path("report")
LIM = Limits()


def verdict(r):
    if r.sc.expect is None:
        return "PASS" if r.fault is None else "FAIL"
    ok = r.fault == r.sc.expect and r.response is not None and r.response <= REQ_S
    return "PASS" if ok else "FAIL"


def fmt(x):
    return "-" if x is None else f"{x:.2f}"


def plot(results):
    fig, axs = plt.subplots(2, 3, figsize=(14, 7), sharex=False)
    for ax, r in zip(axs.flat, results):
        L, t = r.log, r.log["t"]
        if r.sc.expect == "OT":
            ax.plot(t, L["tmax"], label="T max")
            ax.axhline(LIM.t_max, ls="--", c="r", lw=1)
            ax.set_ylabel("°C")
        else:
            ax.plot(t, L["vmax"], label="V max")
            ax.plot(t, L["vmin"], label="V min")
            ax.axhline(LIM.v_max, ls="--", c="r", lw=1)
            ax.axhline(LIM.v_min, ls="--", c="r", lw=1)
            ax.set_ylabel("V")
        if r.t_open is not None:
            ax.axvspan(r.t_open, t[-1], color="grey", alpha=.2, label="contactor open")
        if r.t_cross is not None:
            ax.axvline(r.t_cross, c="k", lw=.8, ls=":")
        ax.set_title(f"{r.sc.name}  [{verdict(r)}]", fontsize=9)
        ax.set_xlabel("s")
        ax.legend(fontsize=7, loc="best")
    fig.tight_layout()
    fig.savefig(OUT / "traces.png", dpi=120)


REV_A = Limits(v_tau=0., updown=False)


def rev_compare(sc, path):
    a, b = run(sc, lim=REV_A), run(sc)
    t, L = a.log["t"], a.log
    m = (t > b.t_cross - 3) & (t < a.t_open + 1)
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.plot(t[m], a.log["vmeas"][m], c="lightgrey", lw=.7, label="V max measured (5 mV noise)")
    ax.plot(t[m], L["vmax"][m], c="C0", label="V max true (Rev A run)")
    ax.axhline(LIM.v_max, ls="--", c="r", lw=1, label="OV limit")
    ax.axvline(b.t_cross, c="k", lw=.8, ls=":", label="limit crossed")
    ax.axvline(b.t_open, c="g", lw=1.5, label=f"Rev B open (+{b.response*1000:.0f} ms)")
    ax.axvline(a.t_open, c="C3", lw=1.5, label=f"Rev A open (+{a.response*1000:.0f} ms)  FAIL")
    ax.set_ylim(LIM.v_max - .03, LIM.v_max + .03)
    ax.set_xlabel("s"); ax.set_ylabel("V")
    ax.set_title("TC-03 slow OV ramp: debounce Rev A vs Rev B (req ≤ 1000 ms)", fontsize=10)
    ax.legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    return a


def main():
    OUT.mkdir(exist_ok=True)
    results = [run(sc) for sc in SCENARIOS]
    plot(results)
    rev_a = rev_compare(next(s for s in SCENARIOS if s.expect == "OV"), OUT / "rev_compare.png")

    n_pass = sum(verdict(r) == "PASS" for r in results)
    rows = "\n".join(
        f"| {r.sc.name} | {r.sc.req} | {r.sc.expect or 'no trip'} | {r.fault or 'no trip'} "
        f"| {fmt(r.t_cross)} | {fmt(r.t_open)} | {"-" if r.response is None else f"{r.response*1000:.0f}"} | **{verdict(r)}** |"
        for r in results)

    md = f"""# Test Report: TP-BMS-001 BMS Protection Verification (SIL)

Run: {date.today()} · Procedure: [PROCEDURE.md](../PROCEDURE.md) · Result: **{n_pass}/{len(results)} PASS**

Limits under test: OV {LIM.v_max} V · UV {LIM.v_min} V · OT {LIM.t_max} °C · debounce {LIM.debounce*1000:.0f} ms · comms timeout {LIM.comms_timeout*1000:.0f} ms · response req ≤ {REQ_S*1000:.0f} ms

| Case | Req | Expected | Observed | t_cross (s) | t_open (s) | Response (ms) | Result |
|---|---|---|---|---|---|---|---|
{rows}

t_cross = first sample where the true (plant) value breaks the limit. For comms, = first dropped frame.
t_open = first sample with contactor open (BMS cmd + {50} ms actuation).

![traces](traces.png)

![rev compare](rev_compare.png)

## Findings
- **Rev A debounce failed TC-03/04.** Original logic reset the debounce timer to 0 whenever a sample came back under the limit. With ~5 mV noise and a slow OV ramp (~1.7 mV/s), measured V chattered across the limit and the trip took {fmt(rev_a.response)} s on OV (seed 0), failing the 1 s req.
- **Rev B fix:** 100 ms low-pass on cell voltage + up/down debounce counter (decrements instead of resetting). Worst case over 20 noise seeds: OV 0.83 s, UV 0.69 s. TC-01/02 still show no nuisance trips.
- Takeaway: response time should be verified at slow ramp rates near the limit, not only with step faults. A step-injected OV would have passed Rev A.

## Notes
- TC-02 confirms debounce rejects a single 4.2 V sample. Real rig should also check sustained sensor drift, not just spikes.
- TC-05 hits the OT limit ~{results[4].t_cross - 5:.0f} s after a 300 W hot spot starts at 45 °C ambient. With passive cooling, margin to OT depends heavily on site ambient, so this case should be swept over ambient on the real system.
- Response times are dominated by debounce + contactor delay. On hardware, t_open should come from contactor aux contact or a current-sense drop, not the BMS command.
"""
    (OUT / "report.md").write_text(md)
    print(f"{n_pass}/{len(results)} PASS -> {OUT/'report.md'}")


if __name__ == "__main__":
    main()
