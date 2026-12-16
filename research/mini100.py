"""MIDAS mini: all six live bots on ONE $100 account, replayed from their 5-year MT5 journals (one row per position).

Each position keeps its MT5 outcome in R (pnl_r) and is re-sized on the shared balance at its open time:
  risk money = balance x risk%  (risk% from a fixed level or the equity ladder below)
  lot = floor(risk money / money-per-lot-of-stop, 0.01); below the symbol's min lot: take the min lot only if it risks
        <= 1.5x the wanted money (same rule as the EA's InpMinLotRiskMult), else skip.
  account-wide open risk is capped (positions over the cap are skipped), balance moves at each close.
A balance <= $50 counts as busted; the account is then refilled to $100 and the bust is counted.

  python research/mini100.py            -> fixed risk levels + the ladder, on the x15_final journals (2022-01 .. 2026-12)
"""
import csv, os, sys, math, random, datetime as dt

BT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backtests")
BOTS = {"XAU": "x15_final_XAU", "US30": "x15_final_US30mom", "DE30": "x15_final_DE30",
        "USTEC": "x15_final_USTEC", "BTC": "x15_final_BTC", "ETH": "x15_final_ETH"}
START, BUST = 100.0, 50.0
MIN_LOT = {"XAU": 0.01, "US30": 0.05, "DE30": 0.07, "USTEC": 0.05, "BTC": 0.01, "ETH": 0.1}   # Exness volume_min (step 0.01)
SIZE_CAP = 10000.0   # above this balance the stake stops compounding (liquidity / realism); growth beyond is linear


def ladder(bal):
    # the $100-account tiers used for the Meme Coin paper books
    return 10.0 if bal < 200 else 7.0 if bal < 500 else 5.0 if bal < 1000 else 3.0 if bal < 2000 else 2.0


def load(prefix=None):
    ev = []
    for bot, f in BOTS.items():
        if prefix:
            f = f.replace("x15_final", prefix)
        p = os.path.join(BT, f + "_journal.csv")
        if not os.path.exists(p):
            continue
        for r in csv.DictReader(open(p, encoding="utf8", errors="replace")):
            pr, pm, lot = float(r["pnl_r"]), float(r["pnl_money"]), float(r["lot"])
            if abs(pr) < 0.05 or lot <= 0:
                continue  # breakeven rows carry no size information; they change nothing either
            per_lot = abs(pm / pr) / lot          # money lost at the stop per 1.0 lot
            o = dt.datetime.fromisoformat(r["open_utc"]); c = dt.datetime.fromisoformat(r["close_utc"])
            ev.append((o, c, bot, pr, per_lot))
    ev.sort()
    return ev


def sim(ev, risk=None, cap_pct=30.0, min_mult=1.5, bots=None):
    bal, peak, mdd, busts, open_pos, skipped, taken = START, START, 0.0, 0, [], 0, 0
    yearly, curve, hit = {}, [], {}
    mdd_1k = None
    t0 = ev[0][0]

    def close_until(t):
        nonlocal bal, peak, mdd, busts, mdd_1k
        open_pos.sort(key=lambda x: x[0])
        while open_pos and open_pos[0][0] <= t:
            c, pnl, rm = open_pos.pop(0)
            bal += pnl
            peak = max(peak, bal)
            mdd = max(mdd, 1 - bal / peak)
            for m in (1000, 10000, 100000):
                if bal >= m and m not in hit:
                    hit[m] = round((c - t0).days / 30.4, 1)
                    if m == 1000:
                        mdd_1k = round(100 * mdd, 1)
            yearly[c.year] = bal
            curve.append((c, bal))
            if bal <= BUST:
                busts += 1
                bal = peak = START
                for i in range(len(open_pos)):   # a bust closes the account: open positions are dropped
                    open_pos[i] = (open_pos[i][0], 0.0, 0.0)

    for o, c, bot, pr, per_lot in ev:
        if bots and bot not in bots:
            continue
        close_until(o)
        rp = ladder(bal) if risk is None else risk
        want = min(bal, SIZE_CAP) * rp / 100.0
        lot = math.floor(want / per_lot / 0.01 + 1e-9) * 0.01
        mn = MIN_LOT[bot]
        if lot < mn:
            if mn * per_lot > want * min_mult:
                skipped += 1
                continue
            lot = mn
        rm = lot * per_lot
        if sum(x[2] for x in open_pos) + rm > bal * cap_pct / 100.0:
            skipped += 1
            continue
        taken += 1
        open_pos.append((c, pr * rm, rm))
    close_until(dt.datetime.max)
    return {"final": round(bal, 2), "peak_dd%": round(100 * mdd, 1), "dd_before_1k%": mdd_1k, "busts": busts,
            "months_to": hit, "taken": taken, "skipped": skipped,
            "yearly": {y: round(v, 0) for y, v in sorted(yearly.items())}}, curve


def monte_carlo(ev, risk, n=1000, seed=11):
    """Keep every position's time and bot; draw its R outcome at random (with replacement) from that bot's own outcomes."""
    by = {}
    for e in ev:
        by.setdefault(e[2], []).append(e[3])
    rnd = random.Random(seed)
    res = []
    for _ in range(n):
        ev2 = [(o, c, b, rnd.choice(by[b]), pl) for o, c, b, pr, pl in ev]
        s, _ = sim(ev2, risk)
        res.append(s)
    q = lambda xs, f: sorted(xs)[int(f * (len(xs) - 1))]
    first_year = [s["yearly"].get(min(s["yearly"]), 0) for s in res]
    return {"P(bust>=1)": round(sum(s["busts"] > 0 for s in res) / n, 3),
            "P(1k within 12m)": round(sum(s["months_to"].get(1000, 99) <= 12 for s in res) / n, 3),
            "end-2022 bal p10/p50/p90": (q(first_year, .1), q(first_year, .5), q(first_year, .9)),
            "peak DD p50/p90": (q([s["peak_dd%"] for s in res], .5), q([s["peak_dd%"] for s in res], .9))}


if __name__ == "__main__":
    ev = load()
    print("positions", len(ev), ev[0][0].date(), "->", ev[-1][1].date())
    for risk in (1, 2, 3, 5, 7, 10, None):
        s, _ = sim(ev, risk)
        print(f"risk {'ladder' if risk is None else str(risk) + '%':>7}", s)
    if "--mc" in sys.argv:
        for risk in (2, 3, 5, None):
            print("MC", risk or "ladder", monte_carlo(ev, risk, n=300))
