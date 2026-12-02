"""Round 3: engine ideas specific to BTC and crude oil (Dukascopy M5 2021 - 11/2026, Exness hour-of-day spreads).
Choose on DEV (< 2024) only; VAL (2024 -) is read once for the shortlist. Results in R (stop distance), costs included.

  hours    hour-of-day drift: long or short for one hour at a fixed UTC hour (BTC) / NY hour (oil)
  shock    after an hour that moved > k x hourly ATR: follow or fade it for N hours
  cmegap   BTC: gap between the CME Friday close (17:00 NY) and the Sunday reopen (18:00 NY) -> fade toward the Friday close
  asia     BTC: 00-08 UTC range, first close outside it 08-16 UTC -> trade the break, flat 20:00 UTC
  eia      oil: Wednesday 10:30 NY inventory report; first close outside the 10:30-10:45 range -> follow (or fade), flat 14:30 NY
  settle   oil: direction 09:00 -> 14:00 NY predicts 14:00 -> 14:30 (into the settlement)
"""
import math, sys, time
from duka import load_duka
from engines2 import X, DEV_END


def utcmin(t): return (t % 86400) // 60


def sim(x, sig):
    """sig: (i, side, R, target_px or None, max_bars). Entry next bar open (+spread for longs); stop checked first."""
    b = x.b; out, free = [], 0
    for i, side, R, tgt, mb in sig:
        if i < free or i + 1 >= x.n or R <= 0: continue
        sp = b[i][5]
        if sp > 0.3 * R: continue
        j = i + 1; e = b[j][1] + (sp if side > 0 else 0.0); sl = e - side * R
        res = None; end = min(x.n - 1, j + mb)
        while j <= end:
            o, h, l, c = b[j][1], b[j][2], b[j][3], b[j][4]; ask = 0.0 if side > 0 else b[j][5]
            if j > i + 1 and b[j][0] - b[j - 1][0] > 4 * 3600:          # data gap (weekend / maintenance): exit at the open
                res = side * (o + ask - e); break
            if (side > 0 and l <= sl) or (side < 0 and h + ask >= sl):
                res = side * ((min(o, sl) if side > 0 else max(o + ask, sl)) - e); break
            if tgt is not None and ((side > 0 and h >= tgt) or (side < 0 and l + ask <= tgt)):
                res = side * (tgt - e); break
            j += 1
        if res is None: j = end; res = side * (b[end][4] + (0.0 if side > 0 else b[end][5]) - e)
        out.append((b[i][0], (res - 0.02 * x.A[i]) / R)); free = j + 1
    return out


def hourly_atr(x):
    """ATR of 12-bar (1h) ranges, as a running mean over the last 24 hours."""
    out, acc, n = [], 0.0, 0
    hr = []
    for i in range(x.n):
        lo = max(0, i - 11); r = max(x.b[k][2] for k in range(lo, i + 1)) - min(x.b[k][3] for k in range(lo, i + 1)) if i % 12 == 0 else None
        if r is not None:
            hr.append(r); hr = hr[-24:]
        out.append(sum(hr) / len(hr) if hr else x.A[i] * 3.5)
    return out


# ------------------------------------------------------------------ signals
def sig_hours(x, H, clock, hour, side, k=1.0):
    """at the bar closing at hour:00, go `side` for 12 bars, stop k x hourly ATR."""
    cl = (lambda i: utcmin(x.b[i][0])) if clock == "utc" else (lambda i: x.ny[i])
    return [(i, side, k * H[i], None, 12) for i in range(1, x.n) if cl(i) == hour * 60 - 5]


def sig_shock(x, H, k, follow, hold, stop=1.5):
    out = []
    for i in range(12, x.n):
        if utcmin(x.b[i][0]) % 60 != 55: continue
        mv = x.b[i][4] - x.b[i - 11][1]
        if abs(mv) > k * H[i - 12]:
            s = (1 if mv > 0 else -1) * (1 if follow else -1)
            out.append((i, s, stop * H[i], None, hold * 12))
    return out


def sig_cmegap(x, g, stop_mult=1.0):
    """Friday close = bar closing 17:00 NY on a Friday; reopen = bar closing 18:00 NY on Sunday."""
    out, fri = [], None
    for i in range(x.n):
        m = x.ny[i]
        ndw = time.gmtime(x.nyday[i] * 86400).tm_wday
        if ndw == 4 and m == 16 * 60 + 55: fri = (x.b[i][4], x.dayrange.get(x.nyday[i]))
        elif ndw == 6 and m == 17 * 60 + 55 and fri and fri[1]:
            gap = x.b[i][4] - fri[0]
            if abs(gap) > g * fri[1]:
                s = -1 if gap > 0 else 1
                out.append((i, s, stop_mult * abs(gap), fri[0], 48 * 12))
            fri = None
    return out


def sig_asia(x, last_utc=16 * 60, flat_utc=20 * 60):
    out, rng = [], {}
    for i in range(x.n):
        t = x.b[i][0]; d = t // 86400; m = utcmin(t)
        if m < 8 * 60:
            r = rng.setdefault(d, [x.b[i][2], x.b[i][3], False]); r[0] = max(r[0], x.b[i][2]); r[1] = min(r[1], x.b[i][3])
        elif m < last_utc and d in rng and not rng[d][2]:
            hi, lo, _ = rng[d]; c = x.b[i][4]
            if c > hi or c < lo:
                s = 1 if c > hi else -1; rng[d][2] = True
                out.append((i, s, (c - lo) if s > 0 else (hi - c), None, (flat_utc - m) // 5))
    return out


def sig_eia(x, follow=True, mins=15, flat_ny=14 * 60 + 30):
    out, rng, done = [], {}, set()
    for i in range(x.n):
        d = x.nyday[i]; m = x.ny[i]
        if time.gmtime(d * 86400).tm_wday != 2: continue
        if 630 <= m < 630 + mins:
            r = rng.setdefault(d, [x.b[i][2], x.b[i][3]]); r[0] = max(r[0], x.b[i][2]); r[1] = min(r[1], x.b[i][3])
        elif 630 + mins <= m < 12 * 60 and d in rng and d not in done:
            hi, lo = rng[d]; c = x.b[i][4]
            if c > hi or c < lo:
                s = 1 if c > hi else -1; done.add(d); R = (c - lo) if s > 0 else (hi - c)
                if not follow: s = -s; R = (hi - lo)          # fade: stop one range beyond the signal close
                out.append((i, s, R, None, (flat_ny - m) // 5))
    return out


def sig_settle(x, H, start=9 * 60, at=14 * 60, stop=1.0):
    out, base = [], {}
    for i in range(x.n):
        d, m = x.nyday[i], x.ny[i]
        if m == start - 5: base[d] = x.b[i][4]
        elif m == at - 5 and d in base:
            mv = x.b[i][4] - base[d]
            if mv: out.append((i, 1 if mv > 0 else -1, stop * H[i], None, 6))
    return out


# ------------------------------------------------------------------ report
def line(tr, label):
    r = [v for _, v in tr]; n = len(r)
    if n < 20: return f"{label:34} n={n}"
    m = sum(r) / n; sd = math.sqrt(sum((v - m) ** 2 for v in r) / (n - 1)) or 1
    dev = [v for t, v in tr if t < DEV_END]; val = [v for t, v in tr if t >= DEV_END]
    md = sum(dev) / max(1, len(dev)); mv = sum(val) / max(1, len(val))
    sdd = math.sqrt(sum((v - md) ** 2 for v in dev) / max(1, len(dev) - 1)) or 1
    cum = pk = dd = 0
    for v in r: cum += v; pk = max(pk, cum); dd = max(dd, pk - cum)
    yrs = {}
    for t, v in tr: yrs.setdefault(time.gmtime(t).tm_year, []).append(v)
    return (f"{label:34} n={n:5d} exp={m:+.3f} t={m / sd * math.sqrt(n):+.1f} dev {md:+.3f} (t {md / sdd * math.sqrt(max(1, len(dev))):+.1f}) "
            f"val {mv:+.3f} DD={dd:4.0f}R | " + " ".join(f"{y % 100}:{sum(v) / len(v):+.2f}" for y, v in sorted(yrs.items())))


if __name__ == "__main__":
    which = sys.argv[1:] or ["BTCUSD", "USOIL"]
    for sym in which:
        x = X(load_duka(sym)); H = hourly_atr(x)
        clock = "utc" if sym == "BTCUSD" else "ny"
        print("=====", sym, "hour-of-day drift (dev t-stat, long 1h; |t| >= 2 shown with val)")
        for hr in range(24):
            tr = sim(x, sig_hours(x, H, clock, hr, +1, 3.0))
            dev = [v for t, v in tr if t < DEV_END]
            if len(dev) < 50: continue
            m = sum(dev) / len(dev); sd = math.sqrt(sum((v - m) ** 2 for v in dev) / (len(dev) - 1)) or 1; tt = m / sd * math.sqrt(len(dev))
            if abs(tt) >= 2: print(" ", line(tr if tt > 0 else sim(x, sig_hours(x, H, clock, hr, -1, 3.0)), f"{clock} {hr:02d}h {'long' if tt > 0 else 'short'}"))
        print("=====", sym, "hourly shock")
        for k in (2.0, 3.0):
            for fol in (True, False):
                for hold in (2, 6):
                    print(" ", line(sim(x, sig_shock(x, H, k, fol, hold)), f"shock k{k} {'follow' if fol else 'fade'} {hold}h"))
        if sym == "BTCUSD":
            print("===== BTC CME weekend gap fade")
            for g in (0.1, 0.25, 0.5):
                for sm in (1.0, 2.0):
                    print(" ", line(sim(x, sig_cmegap(x, g, sm)), f"cmegap g{g} stop{sm}x"))
            print("===== BTC Asian range breakout")
            print(" ", line(sim(x, sig_asia(x)), "asia 00-08 break 08-16 flat 20"))
            print(" ", line(sim(x, sig_asia(x, 12 * 60, 16 * 60)), "asia 00-08 break 08-12 flat 16"))
        else:
            print("===== oil EIA Wednesday")
            for mins in (5, 15, 30):
                print(" ", line(sim(x, sig_eia(x, True, mins)), f"eia follow {mins}m range"))
                print(" ", line(sim(x, sig_eia(x, False, mins)), f"eia fade {mins}m range"))
            print("===== oil into settlement")
            for st in (9 * 60, 9 * 60 + 30):
                for stop in (1.0, 2.0):
                    print(" ", line(sim(x, sig_settle(x, H, st, 14 * 60, stop)), f"settle from {st // 60}:{st % 60:02d} stop{stop}"))
        sys.stdout.flush()
