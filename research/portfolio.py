"""Portfolio view of the live bots: daily R per bot from their backtest journals (common window), correlations, and a
risk-per-bot search that maximises the median 1-year return subject to a drawdown limit (day-block bootstrap keeps the
cross-bot correlation and streaks). R of each trade = its risk %, so a day's account return = sum(risk_b * R_b) / 100."""
import csv, datetime as dt, itertools, os, random, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backtests")
BOTS = {"XAUUSD": "x6_lowvol_duka_XAU", "US30mom": "x9_mom_ex_US30", "DE30": "x12_add_ex_DE30", "USTEC": "x10_op_t20_ex_USTEC",
        "BTC": "x11_shk_f12_ex_BTC", "ETH": "x11_shk_f12_ex_ETH"}
LIVE = {"XAUUSD": 1.5, "US30mom": 0.25, "DE30": 0.5, "USTEC": 0.5, "BTC": 0.5, "ETH": 0.5}
START, END = dt.date(2023, 1, 1), dt.date(2026, 11, 20)


def series():
    days = [START + dt.timedelta(d) for d in range((END - START).days + 1)]
    S = {}
    for b, n in BOTS.items():
        s = dict.fromkeys(days, 0.0)
        for x in csv.DictReader(open(os.path.join(ROOT, n + "_journal.csv"), encoding="utf-8")):
            d = dt.date.fromisoformat(x["close_utc"][:10])
            if START <= d <= END: s[d] += float(x["pnl_r"])
        S[b] = [s[d] for d in days]
    return days, S


def corr(a, b):
    n = len(a); ma, mb = sum(a) / n, sum(b) / n
    cv = sum((x - ma) * (y - mb) for x, y in zip(a, b)); va = sum((x - ma) ** 2 for x in a); vb = sum((y - mb) ** 2 for y in b)
    return cv / (va * vb) ** 0.5 if va and vb else 0


def mc(S, w, haircut=0.05, sims=3000, block=20, seed=7):
    """1-year paths of daily account returns; haircut R per trade-day approximated per day with trades."""
    names = list(S); n = len(S[names[0]]); rnd = random.Random(seed)
    day_ret = []
    for i in range(n):
        r = 0.0
        for b in names:
            v = S[b][i]
            if v: v -= haircut * (1 if v != 0 else 0)
            r += w[b] / 100 * v
        day_ret.append(r)
    dds, rets = [], []
    for _ in range(sims):
        eq = pk = 1.0; dd = 0.0; k = 0
        while k < 365:
            s0 = rnd.randrange(n)
            for j in range(block):
                if k >= 365: break
                eq *= 1 + day_ret[(s0 + j) % n]; k += 1; pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
        dds.append(dd); rets.append(eq - 1)
    dds.sort(); rets.sort()
    return rets[len(rets) // 2], dds[int(.95 * len(dds))], rets[int(.05 * len(rets))], sum(r < 0 for r in rets) / len(rets)


if __name__ == "__main__":
    days, S = series(); names = list(S)
    print("daily-R correlation (days with any trade on either side included):")
    print("        " + " ".join(f"{b:>8}" for b in names))
    for a in names: print(f"{a:8}" + " ".join(f"{corr(S[a], S[b]):8.2f}" for b in names))
    for b in names:
        tot = sum(S[b]); yrs = (END - START).days / 365
        print(f"{b:8} R/yr {tot / yrs:+6.1f}  at live risk {LIVE[b]}% -> {tot / yrs * LIVE[b]:+.1f}%/yr (simple, before compounding)")
    m, d95, r5, pl = mc(S, LIVE)
    print(f"\nLIVE {LIVE}\n   median 1y {m:+.1%}  DD95 {d95:.1%}  5th pct {r5:+.1%}  P(loss) {pl:.1%}")
    target = float(sys.argv[1]) if len(sys.argv) > 1 else 0.20
    grid = {"XAUUSD": (1.0, 1.5, 2.0), "US30mom": (0.0, 0.25), "DE30": (0.5, 0.75, 1.0), "USTEC": (0.25, 0.5, 0.75),
            "BTC": (0.25, 0.5, 0.75), "ETH": (0.5, 0.75, 1.0)}
    best = []
    for combo in itertools.product(*grid.values()):
        w = dict(zip(grid, combo)); m, d95, r5, pl = mc(S, w, sims=600)
        if d95 <= target: best.append((m, d95, r5, pl, w))
    best.sort(key=lambda t: -t[0])
    print(f"\nbest allocations with DD95 <= {target:.0%}:")
    for m, d95, r5, pl, w in best[:6]:
        m, d95, r5, pl = mc(S, w)
        print(f"   {w}\n      median 1y {m:+.1%}  DD95 {d95:.1%}  5th pct {r5:+.1%}  P(loss) {pl:.1%}")
