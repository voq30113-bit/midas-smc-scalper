"""Multi-day trend following on daily bars built from M5 (UTC days): close beyond the N-day channel -> enter next day's open
that way; initial stop k x daily ATR(20); exit on a close beyond the opposite M-day channel or a trailing stop of k ATR from
the best close. Holding cost per night in % of price (swap). Results in R of the initial stop."""
import calendar, math, sys, time
from data import load
from duka import load_duka

DEV_END = calendar.timegm((2024, 1, 1, 0, 0, 0))


def to_daily(bars):
    d, out = None, []
    for b in bars:
        k = b[0] // 86400
        if k != d:
            d = k; out.append([k * 86400, b[1], b[2], b[3], b[4], b[5]])
        else:
            o = out[-1]; o[2] = max(o[2], b[2]); o[3] = min(o[3], b[3]); o[4] = b[4]
    return [o for o in out if time.gmtime(o[0]).tm_wday < 5 or True]


def datr(D, n=20):
    out, a = [], None
    for i, b in enumerate(D):
        tr = b[2] - b[3] if i == 0 else max(b[2], D[i - 1][4]) - min(b[3], D[i - 1][4])
        a = tr if a is None else a + (tr - a) / n
        out.append(a)
    return out


def run(D, N=20, M=10, k=3.0, swap=0.0, longonly=False):
    A = datr(D); out = []; pos = None
    for i in range(max(N, 25), len(D) - 1):
        c = D[i][4]
        if pos:
            side, e, R, best, t0, nights = pos
            nights += 1
            best = max(best, c) if side > 0 else min(best, c)
            lo = min(x[4] for x in D[i - M:i]); hi = max(x[4] for x in D[i - M:i])
            trail = best - side * k * A[i]
            exitp = None
            # intraday stop check on this bar
            if (side > 0 and D[i][3] <= trail_prev) or (side < 0 and D[i][2] >= trail_prev):
                exitp = trail_prev if (side > 0 and D[i][1] > trail_prev) or (side < 0 and D[i][1] < trail_prev) else D[i][1]
            elif (side > 0 and c < lo) or (side < 0 and c > hi):
                exitp = D[i + 1][1]
            if exitp is not None:
                pnl = side * (exitp - e) - D[i][5] - swap / 100 * e * nights
                out.append((t0, pnl / R)); pos = None
            else:
                pos = [side, e, R, best, t0, nights]
                trail_prev = max(trail_prev, trail) if side > 0 else min(trail_prev, trail)
                continue
        hiN = max(x[4] for x in D[i - N:i]); loN = min(x[4] for x in D[i - N:i])
        side = 1 if c > hiN else (-1 if c < loN and not longonly else 0)
        if side:
            e = D[i + 1][1]; R = k * A[i]
            pos = [side, e, R, e, D[i + 1][0], 0]; trail_prev = e - side * R
    return out


def stat(tr, label):
    r = [v for _, v in tr]; n = len(r)
    if n < 10: return f"{label:34} n={n}"
    m = sum(r) / n; sd = math.sqrt(sum((v - m) ** 2 for v in r) / (n - 1)) or 1
    dev = [v for t, v in tr if t < DEV_END]; val = [v for t, v in tr if t >= DEV_END]
    cum = pk = dd = 0
    for v in r: cum += v; pk = max(pk, cum); dd = max(dd, pk - cum)
    yrs = {}
    for t, v in tr: yrs.setdefault(time.gmtime(t).tm_year, []).append(v)
    return (f"{label:34} n={n:3d} exp={m:+.2f} t={m / sd * math.sqrt(n):+.1f} dev {sum(dev) / max(1, len(dev)):+.2f}({len(dev)}) "
            f"val {sum(val) / max(1, len(val)):+.2f}({len(val)}) DD={dd:3.0f}R | " + " ".join(f"{y % 100}:{sum(v):+.1f}" for y, v in sorted(yrs.items())))


if __name__ == "__main__":
    SW = {"BTCUSD": 0.06, "XAUUSD": 0.02, "XAGUSD": 0.02, "USOIL": 0.02, "USTEC": 0.02, "DE30": 0.02}
    for s in sys.argv[1:] or SW:
        D = to_daily(load_duka(s))
        for N, M in ((20, 10), (55, 20), (10, 5)):
            for k in (2.0, 3.0):
                print(stat(run(D, N, M, k, SW[s]), f"{s} N{N} M{M} k{k}"))
                print(stat(run(D, N, M, k, SW[s], True), f"{s} N{N} M{M} k{k} long only"))
        sys.stdout.flush()
