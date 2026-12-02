"""Second engine screen on Dukascopy 2021 - 11/2026 with Exness hour-of-day spreads.
Configs are chosen on DEV (2021-2023) only; VAL (2024 - 11/2026) is looked at once for the shortlist (see validate2.py).
Fills: entry at next bar open (+spread for longs), stop checked first, 0.02 ATR slippage per round trip. Results in R."""
import calendar, json, math, os, sys, time
from data import atr
from duka import load_duka

HERE = os.path.dirname(os.path.abspath(__file__))
DEV_END = calendar.timegm((2024, 1, 1, 0, 0, 0))


def _dst_us(y):
    m = calendar.timegm((y, 3, 1, 7, 0, 0)); d = (6 - time.gmtime(m).tm_wday) % 7 + 7   # 2nd Sunday of March, 2:00 NY = 7:00 UTC
    s = m + d * 86400
    n = calendar.timegm((y, 11, 1, 6, 0, 0)); d2 = (6 - time.gmtime(n).tm_wday) % 7       # 1st Sunday of November
    return s, n + d2 * 86400


def _dst_eu(y):
    def last_sun(mo):
        t = calendar.timegm((y, mo, 31, 1, 0, 0)); return t - ((time.gmtime(t).tm_wday + 1) % 7) * 86400
    return last_sun(3), last_sun(10)


class X:
    def __init__(self, bars):
        self.b = bars; self.n = len(bars); self.A = atr(bars)
        us, eu = {}, {}
        self.ny, self.nyday, self.eu = [], [], []
        for x in bars:
            t = x[0]; y = time.gmtime(t).tm_year
            if y not in us: us[y] = _dst_us(y); eu[y] = _dst_eu(y)
            o = -4 if us[y][0] <= t < us[y][1] else -5
            e = 2 if eu[y][0] <= t < eu[y][1] else 1
            ln = t + o * 3600; le = t + e * 3600
            self.ny.append((ln % 86400) // 60); self.nyday.append(ln // 86400); self.eu.append((le % 86400) // 60)
        # daily ATR proxy: mean true range of the previous 20 NY days
        self.dayrange = {}
        rng, days = {}, []
        for i, x in enumerate(bars):
            d = self.nyday[i]
            if d not in rng: rng[d] = [x[2], x[3]]; days.append(d)
            else: rng[d][0] = max(rng[d][0], x[2]); rng[d][1] = min(rng[d][1], x[3])
        for k in range(20, len(days)):
            self.dayrange[days[k]] = sum(rng[days[j]][0] - rng[days[j]][1] for j in range(k - 20, k)) / 20


def sim(x, sig, stop_atr=None, tgt_r=0.0, exit_ny=None, max_bars=288, mean_exit=None, stop_px=None):
    """sig: list of (i, side[, stop_distance]). exit_ny: NY minute of day to be flat by. mean_exit(j, side)->bool at bar close."""
    b, A = x.b, x.A
    out, free = [], 0
    for s in sig:
        i, side = s[0], s[1]
        if i < free or i + 1 >= x.n:
            continue
        a = A[i]; sp = b[i][5]
        R = s[2] if len(s) > 2 else stop_atr * a
        if R <= 0 or sp > 0.3 * R:
            continue
        j = i + 1
        e = b[j][1] + (sp if side > 0 else 0.0)
        sl = e - side * R
        res = None; end = min(x.n - 1, j + max_bars)
        while j <= end:
            o, h, l, c = b[j][1], b[j][2], b[j][3], b[j][4]
            ask = 0.0 if side > 0 else b[j][5]
            if exit_ny is not None and (x.ny[j] >= exit_ny or x.nyday[j] != x.nyday[i]):
                res = side * (o + ask - e); break
            if (side > 0 and l <= sl) or (side < 0 and h + ask >= sl):
                px = min(o, sl) if side > 0 else max(o + ask, sl)
                res = side * (px - e); break
            if tgt_r and ((side > 0 and h >= e + tgt_r * R) or (side < 0 and l + ask <= e - tgt_r * R)):
                res = tgt_r * R; break
            if mean_exit and mean_exit(j, side):
                res = side * (c + ask - e); break
            j += 1
        if res is None:
            j = end; res = side * (b[end][4] + (0.0 if side > 0 else b[end][5]) - e)
        out.append((b[i][0], (res - 0.02 * a) / R))
        free = j + 1
    return out


# ---------------------------------------------------------------- signals
def at_ny(x, minute):
    """index of the bar that CLOSES at NY minute (i.e. starts at minute-5), one per NY day."""
    out = {}
    for i in range(1, x.n):
        if x.ny[i] == minute - 5: out[x.nyday[i]] = i
    return out


def sig_imom(x, entry_min, ref):
    """Intraday momentum: sign of the move from ref (prev close 16:00 / open 9:30 / 10:00) to entry time -> trade into the close."""
    ent = at_ny(x, entry_min); o930 = at_ny(x, 9 * 60 + 35); c1600 = at_ny(x, 16 * 60); c1000 = at_ny(x, 10 * 60)
    days = sorted(ent); out = []
    for k, d in enumerate(days):
        i = ent[d]
        if ref == "prev":
            p = c1600.get(days[k - 1]) if k else None; base = x.b[p][4] if p else None
        elif ref == "open":
            p = o930.get(d); base = x.b[p][1] if p else None
        else:      # first half hour: prev close -> 10:00, the classic predictor
            p = c1600.get(days[k - 1]) if k else None; q = c1000.get(d)
            if p is None or q is None: continue
            mv = x.b[q][4] - x.b[p][4]
            if abs(mv) > 0: out.append((i, 1 if mv > 0 else -1))
            continue
        if base is None: continue
        mv = x.b[i][4] - base
        if abs(mv) > 0: out.append((i, 1 if mv > 0 else -1))
    return out


def sig_orb(x, start_min, minutes, last_min, clock="ny"):
    """Opening range [start, start+minutes) on the given clock; first close outside -> trade that way; stop = other side of range."""
    cl = x.ny if clock == "ny" else x.eu
    out, rng, done = [], {}, set()
    for i in range(x.n):
        d = x.nyday[i]; m = cl[i]
        if start_min <= m < start_min + minutes:
            r = rng.setdefault(d, [x.b[i][2], x.b[i][3]]); r[0] = max(r[0], x.b[i][2]); r[1] = min(r[1], x.b[i][3])
        elif start_min + minutes <= m < last_min and d in rng and d not in done:
            hi, lo = rng[d]; c = x.b[i][4]
            if c > hi or c < lo:
                side = 1 if c > hi else -1; done.add(d)
                out.append((i, side, (c - lo) if side > 0 else (hi - c)))
    return out


def sig_gapfade(x, k):
    """At the NY cash open, fade a gap from yesterday's 16:00 close larger than k x average daily range; stop 1 gap."""
    c1600 = at_ny(x, 16 * 60); o = at_ny(x, 9 * 60 + 35)
    days = sorted(o); out = []
    for idx, d in enumerate(days):
        if not idx or days[idx - 1] not in c1600 or d not in x.dayrange: continue
        i = o[d]; g = x.b[i][4] - x.b[c1600[days[idx - 1]]][4]
        if abs(g) > k * x.dayrange[d]:
            out.append((i, -1 if g > 0 else 1, abs(g)))
    return out


def bands(x, n=20):
    c = [b[4] for b in x.b]; m, s = [0.0] * x.n, [0.0] * x.n
    sm = sq = 0.0
    for i in range(x.n):
        sm += c[i]; sq += c[i] * c[i]
        if i >= n: sm -= c[i - n]; sq -= c[i - n] ** 2
        if i >= n - 1:
            mu = sm / n; m[i] = mu; s[i] = math.sqrt(max(0.0, sq / n - mu * mu))
    return m, s


def sig_bbfade(x, k, lo_min, hi_min, mid):
    out, last = [], -10
    for i in range(30, x.n - 1):
        if not lo_min <= x.ny[i] < hi_min or i - last < 6: continue
        c = x.b[i][4]
        if c > mid[0][i] + k * mid[1][i]: out.append((i, -1)); last = i
        elif c < mid[0][i] - k * mid[1][i]: out.append((i, 1)); last = i
    return out


def ema(v, n):
    out, e = [], v[0]
    for a in v: e += (a - e) * 2 / (n + 1); out.append(e)
    return out


def rsi2(x):
    c = [b[4] for b in x.b]; out = [50.0]; up = dn = 0.0
    for i in range(1, x.n):
        d = c[i] - c[i - 1]; up += (max(d, 0) - up) / 2; dn += (max(-d, 0) - dn) / 2
        out.append(100 if dn == 0 else 100 - 100 / (1 + up / dn))
    return out


def sig_rsi2(x, r, lvl, trend, lo_min, hi_min):
    out, last = [], -10
    for i in range(300, x.n - 1):
        if not lo_min <= x.ny[i] < hi_min or i - last < 6: continue
        c = x.b[i][4]
        if r[i] < lvl and c > trend[i]: out.append((i, 1)); last = i
        elif r[i] > 100 - lvl and c < trend[i]: out.append((i, -1)); last = i
    return out


def sig_vbo(x, k, lo_min, hi_min):
    """Williams volatility breakout: price crosses NY-day open +/- k x average daily range."""
    out, op, done = [], {}, set()
    for i in range(x.n):
        d = x.nyday[i]
        if d not in op and x.ny[i] >= lo_min: op[d] = x.b[i][1]
        if d not in op or d in done or d not in x.dayrange or not lo_min <= x.ny[i] < hi_min: continue
        c = x.b[i][4]; R = k * x.dayrange[d]
        if c > op[d] + R: out.append((i, 1)); done.add(d)
        elif c < op[d] - R: out.append((i, -1)); done.add(d)
    return out


# ---------------------------------------------------------------- screen
def stats(tr):
    def one(r):
        n = len(r)
        if n < 2: return {"n": n, "exp": 0, "t": 0}
        m = sum(r) / n; sd = math.sqrt(sum((v - m) ** 2 for v in r) / (n - 1)) or 1
        return {"n": n, "exp": round(m, 4), "t": round(m / sd * math.sqrt(n), 2)}
    dev = [v for t, v in tr if t < DEV_END]; val = [v for t, v in tr if t >= DEV_END]
    yrs = {}
    for t, v in tr: yrs.setdefault(time.gmtime(t).tm_year, []).append(v)
    return {"dev": one(dev), "val": one(val), "years": {y: round(sum(v) / len(v), 3) for y, v in sorted(yrs.items())}}


def configs(x, sym):
    idx = sym in ("USTEC", "DE30")
    for em in (15 * 60, 15 * 60 + 30):
        for ref in ("prev", "open", "first30"):
            for st in (1.5, 3.0):
                yield f"imom|{em}|{ref}|{st}", lambda em=em, ref=ref, st=st: sim(x, sig_imom(x, em, ref), st, exit_ny=16 * 60)
    for start, clock in ((9 * 60 + 30, "ny"), (9 * 60, "eu"), (8 * 60 + 20, "ny")):
        for mins in (15, 30, 60):
            for tg in (0.0, 1.0, 2.0):
                yield (f"orb|{clock}{start}|{mins}|{tg}",
                       lambda start=start, mins=mins, tg=tg, clock=clock: sim(x, sig_orb(x, start, mins, start + 180, clock), tgt_r=tg, exit_ny=15 * 60 + 55))
    for k in (0.15, 0.3, 0.5):
        yield f"gapfade|{k}", lambda k=k: sim(x, sig_gapfade(x, k), tgt_r=1.0, exit_ny=12 * 60)
    for k in (2.0, 2.5, 3.0):
        for st in (1.5, 3.0):
            yield (f"bbfade|{k}|{st}",
                   lambda k=k, st=st: sim(x, sig_bbfade(x, k, 9 * 60 + 45, 15 * 60 + 30, x.bb), st, exit_ny=15 * 60 + 55, max_bars=24,
                                          mean_exit=lambda j, s: (x.b[j][4] - x.bb[0][j]) * s >= 0))
    for lvl in (5, 10):
        for tn in (200, 1000):
            for st in (2.0, 4.0):
                yield (f"rsi2|{lvl}|{tn}|{st}",
                       lambda lvl=lvl, tn=tn, st=st: sim(x, sig_rsi2(x, x.r2, lvl, x.ema[tn], 9 * 60 + 45, 15 * 60 + 30), st, exit_ny=15 * 60 + 55,
                                                         max_bars=36, mean_exit=lambda j, s: (x.r2[j] - 50) * s > 0))
    for k in (0.3, 0.5, 0.7):
        for st in (1.0, 2.0):
            yield (f"vbo|{k}|{st}",
                   lambda k=k, st=st: sim(x, [(i, s, st * x.A[i] * 6) for i, s in sig_vbo(x, k, 9 * 60 + 30, 15 * 60)], exit_ny=15 * 60 + 55))


def main(syms):
    path = os.path.join(HERE, "engines2_results.json")
    res = json.load(open(path)) if os.path.exists(path) else {}
    for s in syms:
        t0 = time.time(); x = X(load_duka(s))
        x.bb = bands(x); x.r2 = rsi2(x); c = [b[4] for b in x.b]; x.ema = {200: ema(c, 200), 1000: ema(c, 1000)}
        res[s] = {name: stats(f()) for name, f in configs(x, s)}
        json.dump(res, open(path, "w"), indent=0)
        print(s, "done", round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or ["USTEC", "DE30", "XAUUSD", "XAGUSD", "USOIL", "BTCUSD"])
