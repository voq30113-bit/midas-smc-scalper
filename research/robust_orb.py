"""Neighbourhood / stress test of the index opening-range breakout (first close outside the first N minutes of the session,
stop = other side of the range, flat at the NY close) on Dukascopy 2021 - 11/2026 and on Exness 07/2025 - 11/2026."""
import math, time
from data import load
from duka import load_duka
from engines2 import X, sim, sig_orb, DEV_END


def line(tr):
    r = [v for _, v in tr]; n = len(r)
    if n < 10: return f"n={n}"
    m = sum(r) / n; sd = math.sqrt(sum((v - m) ** 2 for v in r) / (n - 1))
    yrs = {}
    for t, v in tr: yrs.setdefault(time.gmtime(t).tm_year, []).append(v)
    cum = pk = dd = 0
    for v in r: cum += v; pk = max(pk, cum); dd = max(dd, pk - cum)
    dev = [v for t, v in tr if t < DEV_END]; val = [v for t, v in tr if t >= DEV_END]
    return (f"n={n:4d} exp={m:+.3f} t={m / sd * math.sqrt(n):+.1f} dev {sum(dev) / max(1, len(dev)):+.2f} val {sum(val) / max(1, len(val)):+.2f} "
            f"DD={dd:4.0f}R | " + " ".join(f"{y % 100}:{sum(v) / len(v):+.2f}" for y, v in sorted(yrs.items())))


def run(x, start, mins, clock, exit_ny=15 * 60 + 55, last=180, tgt=0.0, slip=1.0):
    if slip != 1.0:
        for b in x.b: b[5] *= slip
    tr = sim(x, sig_orb(x, start, mins, start + mins + last, clock), tgt_r=tgt, exit_ny=exit_ny)
    if slip != 1.0:
        for b in x.b: b[5] /= slip
    return tr


if __name__ == "__main__":
    D = {s: X(load_duka(s)) for s in ("DE30", "USTEC")}
    print("== DE30, Xetra open 9:00 CET")
    for mins in (30, 45, 60, 90, 120): print(f"  range {mins:3d}m       ", line(run(D["DE30"], 540, mins, "eu")))
    for st in (480, 555, 570): print(f"  start {st // 60}:{st % 60:02d} 60m   ", line(run(D["DE30"], st, 60, "eu")))
    for ex in (11 * 60 + 30, 13 * 60, 14 * 60 + 30): print(f"  exit NY {ex // 60}:{ex % 60:02d}    ", line(run(D["DE30"], 540, 60, "eu", exit_ny=ex)))
    for tg in (1.0, 3.0): print(f"  target {tg}R      ", line(run(D["DE30"], 540, 60, "eu", tgt=tg)))
    for lst in (60, 360): print(f"  last entry +{lst}m ", line(run(D["DE30"], 540, 60, "eu", last=lst)))
    print("  spread x2       ", line(run(D["DE30"], 540, 60, "eu", slip=2.0)))
    print("== USTEC")
    for st, mins, cl in ((540, 60, "eu"), (500, 60, "ny"), (480, 60, "ny"), (510, 60, "ny"), (570, 60, "ny"), (570, 30, "ny"), (500, 90, "ny"), (500, 45, "ny")):
        print(f"  {cl} {st // 60}:{st % 60:02d} {mins}m      ", line(run(D["USTEC"], st, mins, cl)))
    print("  ny 8:20 60m x2sp ", line(run(D["USTEC"], 500, 60, "ny", slip=2.0)))
    print("== Exness 07/2025 - 11/2026 (same rule)")
    for s in ("DE30", "USTEC", "US30", "US500", "UK100", "JP225"):
        x = X(load(s))
        print(f"  {s:6} eu 9:00 60m ", line(run(x, 540, 60, "eu")))
        print(f"  {s:6} ny 8:20 60m ", line(run(x, 500, 60, "ny")))
