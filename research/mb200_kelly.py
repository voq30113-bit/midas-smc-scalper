"""Per-bot ("Kelly") risk on the shared $200 account, replayed from the MT5 mb200 trades (same engine as mb200_check.py).

Kelly shares were learned on 2022-2024 (research/kv_check.py, risk_tune.py). Variants:
  equal 4% / 3%      : every bot at that %, US30 at half
  kelly mean 4 / 3   : KELLY shares, mean 4% / 3% (XAU and ETH above 4% at mean 4)
  kelly cap 4        : KELLY shares scaled so the largest bot (ETH) is 4%: XAU ~3.9, BTC ~3.8, DE30 ~3.0, USTEC ~2.6, US30 ~1.6
v3.2 added at 0% or 2% absolute. Monte Carlo 300: R drawn per bot from the whole 2022-2026 stream ("all") and, for the
out-of-sample check of the shares, only from 2025-2026 trades ("oos").

  python research/mb200_kelly.py   -> research/mb200_kelly_out.txt
"""
import os, sys, random, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini200_v32 as V
import mb200_check as MB

KELLY = {"XAU": 5.01, "US30": 2.0, "DE30": 3.77, "USTEC": 3.28, "BTC": 4.83, "ETH": 5.1}
OUT = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s); OUT.append(s)

if __name__ == "__main__":
    streams = {b: (lambda ev: ev[max(ev)])(MB.mt5_passes(b)[1]) for b in MB.BOTS}
    base = sorted(sum(streams.values(), []))
    t0 = base[0][0]
    ev = sorted(base + [e for e in V.load() if e[2] == "V32" and e[0] >= t0])
    top = max(KELLY.values())
    cfg = {
        "equal 4% (US30 2)": {b: 2.0 if b == "US30" else 4.0 for b in KELLY},
        "equal 3% (US30 1.5)": {b: 1.5 if b == "US30" else 3.0 for b in KELLY},
        "kelly mean 4": dict(KELLY),
        "kelly cap 4": {b: v * 4 / top for b, v in KELLY.items()},
        "kelly mean 3": {b: v * 0.75 for b, v in KELLY.items()},
    }
    for k, v in cfg.items():
        say(f"{k:20s}: " + "  ".join(f"{b} {x:.2f}" for b, x in v.items()))
    cut = dt.datetime(2025, 1, 1)
    pools = {"all": {}, "oos": {}}
    for e in ev:
        pools["all"].setdefault(e[2], []).append(e[3])
        if e[0] >= cut: pools["oos"].setdefault(e[2], []).append(e[3])
    q = lambda xs, f: sorted(xs)[int(f * (len(xs) - 1))]
    say("\nconfig               v32 | history: final  DD% | MC all: bust  x10<=24m  bal24 p50  DD p50/p90 | MC oos(25-26 R): bust  x10<=24m  bal24 p50  DD p50")
    for name, risk in cfg.items():
        for v32 in (0.0, 2.0):
            h = V.sim(ev, risk, v32)
            line = f"{name:20s} {v32:3.0f}% | {h['final']:12,.0f} {h['mdd']:5.1f}"
            for pn, pool in pools.items():
                rnd = random.Random(hash((name, v32, pn)) & 0xffff)
                res = [V.sim([(o, c, b, rnd.choice(pool[b]), pl) for o, c, b, pr, pl in ev], risk, v32) for _ in range(300)]
                line += (f" | {sum(r['bust'] for r in res) / 300:5.1%} {sum(r['x10'] <= 24 for r in res) / 300:6.1%}"
                         f" {q([r['bal24'] for r in res], .5):10,.0f}  {q([r['mdd'] for r in res], .5):4.1f}/{q([r['mdd'] for r in res], .9):4.1f}")
            say(line)
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mb200_kelly_out.txt"), "w").write("\n".join(OUT) + "\n")
