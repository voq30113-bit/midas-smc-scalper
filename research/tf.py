"""Round 7: M30 / H1 / H4 engines (holding hours to a few days). Dukascopy M5 2021 - 11/2026 resampled; Exness-like spreads;
swap charged per 22:00 UTC rollover held. Choose on DEV (< 2024), VAL read once. Results in R (initial stop distance).

  don     Donchian breakout: close beyond the N-bar high/low -> follow; stop k x ATR; exit on a close beyond the opposite
          N/2 channel or after `hold` bars
  pb      trend pullback: EMA20 > EMA50 (mirror for shorts), bar's low touches EMA20 and it closes above it -> follow;
          stop k x ATR; exit on a close below EMA50 or `hold` bars
  rsi     mean reversion with trend: close above EMA200 and RSI14 < 30 -> long (mirror); exit RSI back above 50; stop k x ATR
  big     big-bar follow: bar range body > 2 x ATR -> follow for `hold` bars (the SHOCK idea on this timeframe)
  sqz     squeeze: Bollinger(20,2) width at a 120-bar low, then the first close outside the bands -> follow, Donchian exit
"""
import calendar, math, sys, time
from duka import load_duka

DEV_END = calendar.timegm((2024, 1, 1, 0, 0, 0))
SWAP = {"USTEC": 0.015, "DE30": 0.015, "XAUUSD": 0.02, "XAGUSD": 0.02, "USOIL": 0.02, "BTCUSD": 0.06, "EURUSD": 0.005, "GBPUSD": 0.005}


def resample(bars, minutes):
    out, k0 = [], None
    for b in bars:
        k = b[0] // (minutes * 60)
        if k != k0:
            k0 = k; out.append([k * minutes * 60, b[1], b[2], b[3], b[4], b[5]])
        else:
            o = out[-1]; o[2] = max(o[2], b[2]); o[3] = min(o[3], b[3]); o[4] = b[4]
    return out


def ema(v, n):
    a, out = 2 / (n + 1), []
    for i, x in enumerate(v): out.append(x if i == 0 else out[-1] + a * (x - out[-1]))
    return out


def atr(B, n=14):
    out, a = [], None
    for i, b in enumerate(B):
        tr = b[2] - b[3] if i == 0 else max(b[2], B[i - 1][4]) - min(b[3], B[i - 1][4])
        a = tr if a is None else a + (tr - a) / n; out.append(a)
    return out


def rsi(c, n=14):
    out, up, dn = [50.0] * len(c), 0.0, 0.0
    for i in range(1, len(c)):
        ch = c[i] - c[i - 1]; up += (max(ch, 0) - up) / n; dn += (max(-ch, 0) - dn) / n
        out[i] = 100 if dn == 0 else 100 - 100 / (1 + up / dn)
    return out


class T:
    def __init__(s, bars, minutes):
        s.b = resample(bars, minutes); s.n = len(s.b); s.c = [x[4] for x in s.b]; s.A = atr(s.b)
        s.e20, s.e50, s.e200 = ema(s.c, 20), ema(s.c, 50), ema(s.c, 200); s.r = rsi(s.c)


def sim(t, sig, sym):
    """sig: (i, side, R, exit_fn(j, side) -> bool, max_bars). Entry next bar open; stop first; swap per rollover."""
    b, out, free = t.b, [], 0
    for i, s, R, ex, mb in sig:
        if i < free or i + 1 >= t.n or R <= 0: continue
        sp = b[i][5]
        if sp > 0.25 * R: continue
        j = i + 1; e = b[j][1] + (sp if s > 0 else 0); sl = e - s * R; res = None; end = min(t.n - 1, j + mb)
        while j <= end:
            o, h, l, c = b[j][1:5]; ask = 0 if s > 0 else b[j][5]
            if (s > 0 and l <= sl) or (s < 0 and h + ask >= sl):
                res = s * ((min(o, sl) if s > 0 else max(o + ask, sl)) - e); break
            if ex(j, s) or j == end: res = s * (c + ask - e); break
            j += 1
        nights = (b[j][0] - 22 * 3600) // 86400 - (b[i + 1][0] - 22 * 3600) // 86400     # 22:00 UTC rollovers held
        out.append((b[i][0], (res - SWAP[sym] / 100 * e * nights) / R)); free = j + 1
    return out


def sig_don(t, N=20, k=2.0, hold=60):
    out = []; M = max(2, N // 2)
    for i in range(N + 1, t.n):
        hi = max(t.c[i - N:i]); lo = min(t.c[i - N:i])
        s = 1 if t.c[i] > hi else (-1 if t.c[i] < lo else 0)
        if s: out.append((i, s, k * t.A[i], lambda j, s: (t.c[j] < min(t.c[j - M:j])) if s > 0 else (t.c[j] > max(t.c[j - M:j])), hold))
    return out


def sig_pb(t, k=1.5, hold=40):
    out = []
    for i in range(200, t.n):
        if t.e20[i] > t.e50[i] and t.b[i][3] <= t.e20[i] < t.c[i]: s = 1
        elif t.e20[i] < t.e50[i] and t.b[i][2] >= t.e20[i] > t.c[i]: s = -1
        else: continue
        out.append((i, s, k * t.A[i], lambda j, s: s * (t.c[j] - t.e50[j]) < 0, hold))
    return out


def sig_rsi(t, k=2.0, hold=30, lo=30):
    out = []
    for i in range(200, t.n):
        if t.c[i] > t.e200[i] and t.r[i] < lo: s = 1
        elif t.c[i] < t.e200[i] and t.r[i] > 100 - lo: s = -1
        else: continue
        out.append((i, s, k * t.A[i], lambda j, s: s * (t.r[j] - 50) > 0, hold))
    return out


def sig_big(t, m=2.0, k=1.5, hold=6):
    out = []
    for i in range(20, t.n):
        body = t.c[i] - t.b[i][1]
        if abs(body) > m * t.A[i - 1]:
            out.append((i, 1 if body > 0 else -1, k * t.A[i], lambda j, s: False, hold))
    return out


def sig_sqz(t, k=2.0, hold=60):
    out, wid = [], []
    for i in range(t.n):
        w = t.c[max(0, i - 19):i + 1]; mu = sum(w) / len(w); sd = math.sqrt(sum((x - mu) ** 2 for x in w) / len(w)); wid.append((mu, sd))
    for i in range(140, t.n):
        mu, sd = wid[i - 1]
        if sd <= 0 or sd > min(x[1] for x in wid[i - 120:i]) * 1.1: continue
        s = 1 if t.c[i] > mu + 2 * sd else (-1 if t.c[i] < mu - 2 * sd else 0)
        if s: out.append((i, s, k * t.A[i], lambda j, s: (t.c[j] < min(t.c[j - 10:j])) if s > 0 else (t.c[j] > max(t.c[j - 10:j])), hold))
    return out


def stat(tr):
    r = [v for _, v in tr]; n = len(r)
    if n < 30: return None
    m = sum(r) / n; sd = math.sqrt(sum((v - m) ** 2 for v in r) / (n - 1)) or 1
    dev = [v for t, v in tr if t < DEV_END]; val = [v for t, v in tr if t >= DEV_END]
    if len(dev) < 15 or len(val) < 15: return None
    md, mv = sum(dev) / len(dev), sum(val) / len(val)
    sdd = math.sqrt(sum((v - md) ** 2 for v in dev) / (len(dev) - 1)) or 1
    y = {}
    for t, v in tr: y.setdefault(time.gmtime(t).tm_year, []).append(v)
    cum = pk = dd = 0
    for v in r: cum += v; pk = max(pk, cum); dd = max(dd, pk - cum)
    return dict(n=n, exp=m, t=m / sd * math.sqrt(n), dev=md, tdev=md / sdd * math.sqrt(len(dev)), val=mv, dd=dd,
                years={k: sum(a) / len(a) for k, a in sorted(y.items())}, win=sum(v > 0 for v in r) / n)


CONFIGS = [("don N20", lambda t: sig_don(t, 20)), ("don N55", lambda t: sig_don(t, 55)),
           ("pullback EMA20/50", lambda t: sig_pb(t)), ("rsi14<30 with EMA200", lambda t: sig_rsi(t)),
           ("rsi14<20 with EMA200", lambda t: sig_rsi(t, lo=20)), ("big bar follow 6", lambda t: sig_big(t)),
           ("big bar follow 12", lambda t: sig_big(t, hold=12)), ("squeeze breakout", lambda t: sig_sqz(t))]

if __name__ == "__main__":
    for sym in sys.argv[1:]:
        bars = load_duka(sym)
        for tf in (30, 60, 240):
            t = T(bars, tf)
            for name, f in CONFIGS:
                s = stat(sim(t, f(t), sym))
                if not s: continue
                flag = "  <==" if s["tdev"] > 1.5 and s["val"] > 0.05 else ""
                print(f"{sym:7} {('M30' if tf == 30 else 'H1' if tf == 60 else 'H4'):3} {name:22} n={s['n']:5d} win={s['win']:4.0%} exp={s['exp']:+.3f} "
                      f"t={s['t']:+.1f} dev {s['dev']:+.3f} (t {s['tdev']:+.1f}) val {s['val']:+.3f} DD={s['dd']:4.0f}R | "
                      + " ".join(f"{k % 100}:{v:+.2f}" for k, v in s["years"].items()) + flag, flush=True)
