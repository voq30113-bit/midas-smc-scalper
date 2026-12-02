"""Round 6: swing engines on daily bars (built from Dukascopy M5, UTC days, weekends dropped), 2021 - 11/2026.
Costs: spread at entry and exit (median of the day's M5 spread) + swap per night held, % of price. Results in R (stop distance).

  dip      Connors-style: RSI(2) < lo while close > 200-day mean -> buy next open; exit on a close above the 5-day mean or after
           `hold` days; protective stop k x ATR(20). Mirror for shorts below the mean (optional).
  tom      turn of the month: long from the close 2 trading days before month end to the close of the 3rd trading day.
  regime   long while close > N-day mean (checked daily), flat otherwise; reported per holding period, versus buy-and-hold.
  pb       trend pullback: close > 50d mean > 200d mean and the close is the lowest of the last 3 days -> buy, exit on a 3-day
           high close or `hold` days, stop k x ATR.
"""
import calendar, math, sys, time
from duka import load_duka

DEV_END = calendar.timegm((2024, 1, 1, 0, 0, 0))
SWAP = {"USTEC": 0.015, "DE30": 0.015, "XAUUSD": 0.02, "XAGUSD": 0.02, "USOIL": 0.02, "BTCUSD": 0.06, "EURUSD": 0.005, "GBPUSD": 0.005}


def daily(bars):
    out, d = [], None
    for b in bars:
        k = b[0] // 86400
        if time.gmtime(b[0]).tm_wday >= 5 and not SYM.startswith("BTC"): continue
        if k != d:
            d = k; out.append([k * 86400, b[1], b[2], b[3], b[4], [b[5]]])
        else:
            o = out[-1]; o[2] = max(o[2], b[2]); o[3] = min(o[3], b[3]); o[4] = b[4]; o[5].append(b[5])
    for o in out: s = sorted(o[5]); o[5] = s[len(s) // 2]
    return out


def sma(c, n, i): return sum(c[i - n + 1:i + 1]) / n


def atr(D, n=20):
    out, a = [], None
    for i, b in enumerate(D):
        tr = b[2] - b[3] if i == 0 else max(b[2], D[i - 1][4]) - min(b[3], D[i - 1][4])
        a = tr if a is None else a + (tr - a) / n; out.append(a)
    return out


def rsi2(c):
    out, up, dn = [50.0] * len(c), 0.0, 0.0
    for i in range(1, len(c)):
        ch = c[i] - c[i - 1]; u, d = max(ch, 0), max(-ch, 0)
        up = u if i == 1 else up + (u - up) / 2; dn = d if i == 1 else dn + (d - dn) / 2
        out[i] = 100 if dn == 0 else 100 - 100 / (1 + up / dn)
    return out


def trade(D, A, i, side, k, exit_fn, hold):
    """enter at the open of day i+1; stop k x ATR; exit_fn(j) -> True at day j close; returns (t, R) or None."""
    if i + 1 >= len(D): return None
    e = D[i + 1][1] + side * D[i + 1][5] / 2; R = k * A[i]; sl = e - side * R
    for j in range(i + 1, min(len(D), i + 1 + hold)):
        o, h, l, c = D[j][1:5]
        if (side > 0 and l <= sl) or (side < 0 and h >= sl):
            px = min(o, sl) if side > 0 else max(o, sl); n = j - i - 1
            return D[i][0], (side * (px - e) - D[j][5] / 2 - SWAP[SYM] / 100 * e * n) / R, j
        if exit_fn(j) or j == min(len(D), i + 1 + hold) - 1:
            n = j - i
            return D[i][0], (side * (c - e) - D[j][5] / 2 - SWAP[SYM] / 100 * e * n) / R, j
    return None


def run_dip(D, lo=10, hold=7, k=3.0, shorts=False):
    c = [b[4] for b in D]; A = atr(D); r = rsi2(c); out, free = [], 0
    for i in range(200, len(D) - 1):
        if i < free: continue
        trend = c[i] - sma(c, 200, i)
        side = 1 if (trend > 0 and r[i] < lo) else (-1 if shorts and trend < 0 and r[i] > 100 - lo else 0)
        if not side: continue
        res = trade(D, A, i, side, k, lambda j, s=side: s * (c[j] - sma(c, 5, j)) > 0, hold)
        if res: out.append(res[:2]); free = res[2] + 1
    return out


def run_pb(D, hold=10, k=3.0):
    c = [b[4] for b in D]; A = atr(D); out, free = [], 0
    for i in range(200, len(D) - 1):
        if i < free: continue
        if not (c[i] > sma(c, 50, i) > sma(c, 200, i) and c[i] < min(c[i - 3:i])): continue
        res = trade(D, A, i, 1, k, lambda j: c[j] > max(c[j - 3:j]), hold)
        if res: out.append(res[:2]); free = res[2] + 1
    return out


def run_tom(D, k=3.0):
    c = [b[4] for b in D]; A = atr(D); out = []
    months = {}
    for i, b in enumerate(D): months.setdefault(time.strftime("%Y-%m", time.gmtime(b[0])), []).append(i)
    keys = sorted(months)
    for a, b in zip(keys, keys[1:]):
        ia, ib = months[a], months[b]
        if len(ia) < 5 or len(ib) < 4: continue
        i = ia[-3]; end = ib[2]
        res = trade(D, A, i, 1, k, lambda j, end=end: j >= end, end - i + 1)
        if res: out.append(res[:2])
    return out


def run_regime(D, n=200):
    """daily returns while long above the n-day mean vs always long; returns (cagr_regime, dd_regime, cagr_bh, dd_bh, time_in)."""
    c = [b[4] for b in D]; eq = bh = 1.0; pk = pkb = 1.0; dd = ddb = 0.0; inn = 0; days = 0
    for i in range(n, len(D) - 1):
        r = c[i + 1] / c[i] - 1; days += 1
        bh *= 1 + r - SWAP[SYM] / 100; pkb = max(pkb, bh); ddb = max(ddb, 1 - bh / pkb)
        if c[i] > sma(c, n, i):
            eq *= 1 + r - SWAP[SYM] / 100; inn += 1
        pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
    yrs = days / (365 if SYM.startswith("BTC") else 252)
    return eq ** (1 / yrs) - 1, dd, bh ** (1 / yrs) - 1, ddb, inn / days


def line(tr, label):
    r = [v for _, v in tr]; n = len(r)
    if n < 15: return f"{label:40} n={n}"
    m = sum(r) / n; sd = math.sqrt(sum((v - m) ** 2 for v in r) / (n - 1)) or 1
    dev = [v for t, v in tr if t < DEV_END]; val = [v for t, v in tr if t >= DEV_END]
    w = sum(v > 0 for v in r) / n; cum = pk = dd = 0
    for v in r: cum += v; pk = max(pk, cum); dd = max(dd, pk - cum)
    y = {}
    for t, v in tr: y.setdefault(time.gmtime(t).tm_year, []).append(v)
    return (f"{label:40} n={n:3d} win={w:4.0%} exp={m:+.3f} t={m / sd * math.sqrt(n):+.1f} dev {sum(dev) / max(1, len(dev)):+.2f} "
            f"val {sum(val) / max(1, len(val)):+.2f} DD={dd:4.1f}R | " + " ".join(f"{k % 100}:{sum(a):+.1f}" for k, a in sorted(y.items())))


if __name__ == "__main__":
    for SYM in sys.argv[1:] or list(SWAP):
        D = daily(load_duka(SYM))
        print("=====", SYM, len(D), "days")
        for lo in (5, 10):
            print(line(run_dip(D, lo), f"dip RSI2<{lo} above 200d, long only"))
            print(line(run_dip(D, lo, shorts=True), f"dip RSI2<{lo}, long+short"))
        print(line(run_pb(D), "trend pullback (3-day low)"))
        print(line(run_tom(D), "turn of the month long"))
        for n in (50, 200):
            cg, dd, cb, db, ti = run_regime(D, n)
            print(f"{'regime long above ' + str(n) + 'd mean':40} CAGR {cg:+.1%} maxDD {dd:.1%} in market {ti:.0%} | buy&hold CAGR {cb:+.1%} maxDD {db:.1%}")
        sys.stdout.flush()
