"""Monte Carlo risk sizing from a bot's backtest trades.
Resamples the R results (with replacement, in blocks of `block` consecutive trades to keep streaks) to simulate one year
of trading at the bot's trade rate, compounding at a fixed % risk per trade, and reports drawdown and return percentiles.

    python risk_mc.py final_xau_duka_full 1 1.5 2           # journals in backtests/, risk levels in %
"""
import csv, os, random, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backtests")


def trades(name):
    rows = list(csv.DictReader(open(os.path.join(ROOT, name + "_journal.csv"), encoding="utf-8")))
    r = [float(x["pnl_r"]) for x in rows]
    y0, y1 = rows[0]["open_utc"], rows[-1]["close_utc"]
    months = (int(y1[:4]) - int(y0[:4])) * 12 + int(y1[5:7]) - int(y0[5:7]) + 1
    return r, len(r) / months


def simulate(r, per_year, risk_pct, sims=20000, block=5, seed=1):
    rnd = random.Random(seed); n = len(r); dds, rets = [], []
    for _ in range(sims):
        eq = pk = 1.0; dd = 0.0; k = 0
        while k < per_year:
            s = rnd.randrange(n)
            for j in range(block):
                if k >= per_year: break
                eq *= 1 + risk_pct / 100 * r[(s + j) % n]; k += 1
                pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
        dds.append(dd); rets.append(eq - 1)
    dds.sort(); rets.sort()
    q = lambda a, p: a[min(len(a) - 1, int(p * len(a)))]
    return {"dd50": q(dds, .5), "dd95": q(dds, .95), "p_dd20": sum(d > .2 for d in dds) / sims, "p_dd30": sum(d > .3 for d in dds) / sims,
            "ret5": q(rets, .05), "ret50": q(rets, .5), "p_loss": sum(x < 0 for x in rets) / sims}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cut = next((float(a.split("=")[1]) for a in sys.argv if a.startswith("--haircut=")), 0.0)   # R taken off every trade
    name = args[0]; levels = [float(a) for a in args[1:]] or [0.5, 1, 1.5, 2]
    r, per_month = trades(name)
    r = [v - cut for v in r]
    print(f"{name}: {len(r)} trades, {per_month:.1f}/month, {sum(r) / len(r):+.2f}R/trade" + (f" (after a {cut}R haircut)" if cut else ""))
    for lv in levels:
        s = simulate(r, round(per_month * 12), lv)
        print(f"  risk {lv:4.2f}%  1-year DD median {s['dd50']:5.1%}  95th {s['dd95']:5.1%}  P(DD>20%) {s['p_dd20']:5.1%}  "
              f"P(DD>30%) {s['p_dd30']:5.1%} | return median {s['ret50']:+6.1%}  5th {s['ret5']:+6.1%}  P(year < 0) {s['p_loss']:5.1%}")
