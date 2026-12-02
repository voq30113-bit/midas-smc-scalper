"""Open-range breakout, round 2: refinements of the v4.7 OPEN engine and the same idea on other markets.
Rule base: range = first N minutes after a session start; first M5 close outside it within `last` minutes -> market entry
that way, stop at the other side of the range (measured from the signal close), flat at a fixed New York minute.
Choose on DEV (< 2024) only, then read VAL (2024 -) once. Results in R, costs as engines2.sim (+ 0.02 ATR slippage)."""
import math, sys, time
from data import load
from duka import load_duka
from engines2 import X, DEV_END


def sim(x, sig, exit_ny=955, be=0.0, trail=0.0, tgt=0.0):
    """sig: (i, side, R, tag). be: move stop to entry after +be R. trail: trail stop trail*R behind the best close."""
    b, A = x.b, x.A
    out, free = [], 0
    for s in sig:
        i, side, R = s[0], s[1], s[2]
        if i < free or i + 1 >= x.n: continue
        sp = b[i][5]
        if R <= 0 or sp > 0.3 * R: continue
        j = i + 1
        e = b[j][1] + (sp if side > 0 else 0.0)
        sl = e - side * R; best = e
        res = None
        while j < x.n:
            o, h, l, c = b[j][1], b[j][2], b[j][3], b[j][4]
            ask = 0.0 if side > 0 else b[j][5]
            if x.ny[j] >= exit_ny or x.nyday[j] != x.nyday[i] or j - i > 400:
                res = side * (o + ask - e); break
            if (side > 0 and l <= sl) or (side < 0 and h + ask >= sl):
                px = min(o, sl) if side > 0 else max(o + ask, sl)
                res = side * (px - e); break
            if tgt and ((side > 0 and h >= e + tgt * R) or (side < 0 and l + ask <= e - tgt * R)):
                res = tgt * R; break
            cc = c + ask
            if side * (cc - best) > 0: best = cc
            if be and side * (cc - e) >= be * R:
                sl = max(sl, e) if side > 0 else min(sl, e)
            if trail:
                ts = best - side * trail * R
                sl = max(sl, ts) if side > 0 else min(sl, ts)
            j += 1
        if res is None: j = x.n - 1; res = side * (b[j][4] - e)
        out.append((b[i][0], (res - 0.02 * x.A[i]) / R, s[3] if len(s) > 3 else None))
        free = j + 1
    return out


def daily(x):
    """per NY day: open, close, and the 20-day mean daily range up to (not including) the day."""
    o, c, hi, lo, days = {}, {}, {}, {}, []
    for i, bb in enumerate(x.b):
        d = x.nyday[i]
        if d not in o: o[d] = bb[1]; days.append(d); hi[d] = bb[2]; lo[d] = bb[3]
        c[d] = bb[4]; hi[d] = max(hi[d], bb[2]); lo[d] = min(lo[d], bb[3])
    prev = {days[k]: days[k - 1] for k in range(1, len(days))}
    sma = {}
    for k in range(20, len(days)): sma[days[k]] = sum(c[days[j]] for j in range(k - 20, k)) / 20
    return o, c, prev, sma


def signals(x, start, mins, last, clock="eu", stop="range", D=None):
    """tag = dict of features for filtering: range/dayrange, prior-day direction, side vs 20d SMA, weekday."""
    cl = x.eu if clock == "eu" else (x.ny if clock == "ny" else [((bb[0] % 86400) // 60) for bb in x.b])
    o, c, prev, sma = D
    out, rng, done = [], {}, set()
    for i in range(x.n):
        d = x.nyday[i]; m = cl[i]
        if start <= m < start + mins:
            r = rng.setdefault(d, [x.b[i][2], x.b[i][3]]); r[0] = max(r[0], x.b[i][2]); r[1] = min(r[1], x.b[i][3])
        elif start + mins <= m < start + mins + last and d in rng and d not in done:
            hi, lo = rng[d]; cc = x.b[i][4]
            if cc > hi or cc < lo:
                side = 1 if cc > hi else -1; done.add(d)
                R = (cc - lo) if side > 0 else (hi - cc)
                if stop == "mid": R = abs(cc - (hi + lo) / 2)
                dr = x.dayrange.get(d)
                p = prev.get(d)
                f = {"rr": (hi - lo) / dr if dr else None,
                     "pd": (1 if c[p] > o[p] else -1) * side if p else 0,
                     "tr": (1 if cc > sma[d] else -1) * side if d in sma else 0,
                     "wd": time.gmtime(x.b[i][0]).tm_wday}
                out.append((i, side, R, f))
    return out


def stat(tr, label=""):
    r = [v for _, v, _ in tr]; n = len(r)
    if n < 20: return f"{label:28} n={n}"
    m = sum(r) / n; sd = math.sqrt(sum((v - m) ** 2 for v in r) / (n - 1)) or 1
    dev = [v for t, v, _ in tr if t < DEV_END]; val = [v for t, v, _ in tr if t >= DEV_END]
    cum = pk = dd = 0
    for v in r: cum += v; pk = max(pk, cum); dd = max(dd, pk - cum)
    yrs = {}
    for t, v, _ in tr: yrs.setdefault(time.gmtime(t).tm_year, []).append(v)
    return (f"{label:28} n={n:4d} exp={m:+.3f} t={m / sd * math.sqrt(n):+.1f} dev {sum(dev) / max(1, len(dev)):+.2f}({len(dev)}) "
            f"val {sum(val) / max(1, len(val)):+.2f}({len(val)}) DD={dd:3.0f}R | "
            + " ".join(f"{y % 100}:{sum(v) / len(v):+.2f}" for y, v in sorted(yrs.items())))


def filt(sig, key, fn):
    return [s for s in sig if s[3][key] is not None and fn(s[3][key])]
