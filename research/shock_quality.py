"""SHOCK engine (BTC, Dukascopy 2021-26, 12h hold): ways to cut the share of stop-outs."""
import math, time
from duka import load_duka
from engines2 import X, DEV_END
from engines3 import hourly_atr

x = X(load_duka("BTCUSD")); H = hourly_atr(x); b = x.b


def shocks(k=2.0):
    """(i, side, hour_hi, hour_lo, hour_open) at the last M5 bar of a shock hour."""
    out = []
    for i in range(12, x.n):
        if (b[i][0] % 3600) // 60 != 55: continue
        mv = b[i][4] - b[i - 11][1]
        if abs(mv) > k * H[i - 12]:
            hi = max(q[2] for q in b[i - 11:i + 1]); lo = min(q[3] for q in b[i - 11:i + 1])
            out.append((i, 1 if mv > 0 else -1, hi, lo, b[i - 11][1]))
    return out


def run(entries, stop_mult=1.5, hold=12):
    """entries: (i_signal, side, entry_index, entry_price or None for market at open of entry_index)."""
    out, free = [], 0
    for i, s, j0, px in entries:
        if j0 < free or j0 >= x.n: continue
        R = stop_mult * H[i]; sp = b[j0][5]
        if sp > 0.3 * R: continue
        e = (b[j0][1] if px is None else px) + (sp if s > 0 else 0)
        sl = e - s * R; end = min(x.n - 1, j0 + hold * 12); j = j0; res = None; mfe = 0
        while j <= end:
            o, h, l, c = b[j][1:5]; ask = 0 if s > 0 else b[j][5]
            if j > j0 and b[j][0] - b[j - 1][0] > 4 * 3600: res = s * (o + ask - e); break
            if (s > 0 and l <= sl) or (s < 0 and h + ask >= sl): res = -R if (s > 0 and o > sl) or (s < 0 and o + ask < sl) else s * (o + ask - e); break
            j += 1
        if res is None: j = end; res = s * (b[end][4] + (0 if s > 0 else b[end][5]) - e)
        out.append((b[i][0], (res - 0.02 * x.A[i]) / R)); free = j + 1
    return out


def line(tr, label):
    r = [v for _, v in tr]; n = len(r); m = sum(r) / n; sd = math.sqrt(sum((v - m) ** 2 for v in r) / (n - 1))
    sl = sum(v <= -0.95 for v in r) / n; w = sum(v > 0 for v in r) / n
    cum = pk = dd = 0
    for v in r: cum += v; pk = max(pk, cum); dd = max(dd, pk - cum)
    y = {}
    for t, v in tr: y.setdefault(time.gmtime(t).tm_year, []).append(v)
    dev = [v for t, v in tr if t < DEV_END]; val = [v for t, v in tr if t >= DEV_END]
    print(f"{label:44} n={n:4d} win={w:4.0%} stopped={sl:4.0%} exp={m:+.3f} t={m / sd * math.sqrt(n):+.1f} dev {sum(dev)/len(dev):+.2f} val {sum(val)/len(val):+.2f} DD={dd:3.0f}R | "
          + " ".join(f"{k % 100}:{sum(a) / len(a):+.2f}" for k, a in sorted(y.items())))


S = shocks()
mk = [(i, s, i + 1, None) for i, s, hi, lo, op in S]
line(run(mk), "baseline: market entry, stop 1.5 hourly range")
for sm in (2.0, 3.0): line(run(mk, sm), f"wider stop {sm} hourly range")
# strong close: shock hour closes in the outer third of its own range
strong = [(i, s, i + 1, None) for i, s, hi, lo, op in S if (b[i][4] - lo) / max(1e-9, hi - lo) >= (2 / 3 if s > 0 else 0) and (hi - b[i][4]) / max(1e-9, hi - lo) >= (0 if s > 0 else 2 / 3)]
line(run(strong), "only shocks closing in the outer third")
weak = [(i, s, i + 1, None) for i, s, hi, lo, op in S if not ((b[i][4] - lo) / max(1e-9, hi - lo) >= (2 / 3 if s > 0 else 0) and (hi - b[i][4]) / max(1e-9, hi - lo) >= (0 if s > 0 else 2 / 3))]
line(run(weak), "  (the others)")
# confirmation: next hour closes beyond the shock close in the same direction
conf = []
for i, s, hi, lo, op in S:
    j = i + 12
    if j < x.n and s * (b[j][4] - b[i][4]) > 0: conf.append((i, s, j + 1, None))
line(run(conf), "wait 1h, enter only if it kept going")
# pullback limit: buy a retrace of f x the shock move within 3 hours
for f in (0.25, 0.5):
    pb = []
    for i, s, hi, lo, op in S:
        lim = b[i][4] - s * f * abs(b[i][4] - op)
        for j in range(i + 1, min(x.n, i + 37)):
            if (s > 0 and b[j][3] <= lim) or (s < 0 and b[j][2] + b[j][5] >= lim): pb.append((i, s, j, lim)); break
    line(run(pb), f"limit at a {int(f * 100)}% retrace of the shock (3h)")
