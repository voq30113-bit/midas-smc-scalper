"""MT5 confirmation of the $200 high-risk account, with and without the old gold bot v3.2.

MT5 runs (tools/opt_queue.py, jobs mb200_*): each bot alone on a $200 account, 2022-01..2026-12-13, M1 OHLC, fixed risk
(ladder/ratchet/capital floor off): six live bots at 3% and 4% (US30 1.5% / 2%), v3.2 at 2% and 4%.
  1. MT5 per bot: final, max DD, trades.
  2. Shared $200 account replayed from the MT5 trades (research/mini200_v32.py engine: min lots, 1.5x rule, 30% open-risk cap)
     + Monte Carlo 300 runs. v3.2 R comes from backtests/old_v32_full/v32_r.csv (the EA writes no journal; same rules).

  python research/mb200_check.py   -> research/mb200_check_out.txt
"""
import os, sys, csv, glob, json, random, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini200_v32 as V

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BOTS = ["XAU", "US30", "DE30", "USTEC", "BTC", "ETH"]
OUT = []


def say(*a):
    s = " ".join(str(x) for x in a); print(s); OUT.append(s)


def mt5_passes(bot):
    d = os.path.join(ROOT, "backtests", f"mb200_{bot}")
    summ = json.load(open(os.path.join(d, "summary.json")))["passes"]
    ev = {}
    for f in glob.glob(os.path.join(d, "pass_*.csv")):
        prm = dict(l.strip().split("=", 1) for l in open(f[:-4] + ".params") if "=" in l)
        e = []
        for r in csv.DictReader(open(f, encoding="utf8", errors="replace")):
            pr, pm, lot = float(r["pnl_r"]), float(r["pnl_money"]), float(r["lot"])
            if abs(pr) < 0.05 or lot <= 0:
                continue
            e.append((dt.datetime.fromisoformat(r["open_utc"]), dt.datetime.fromisoformat(r["close_utc"]), bot, pr, abs(pm / pr) / lot))
        ev[round(float(prm["InpBaseRiskPct"]), 2)] = sorted(e)
    return summ, ev


if __name__ == "__main__":
    say("1. MT5, each bot alone on $200, 2022-01..2026-12 (risk: final $ / max equity DD % / trades)")
    streams = {}
    for b in BOTS + ["V32"]:
        summ, ev = mt5_passes(b) if b != "V32" else (json.load(open(os.path.join(ROOT, "backtests", "mb200_V32", "summary.json")))["passes"], {})
        say(f"  {b:6s} " + "   ".join(f"{p['InpBaseRiskPct']}%: ${200 + p['profit']:,.0f} / {p['dd_pct']:.1f}% / {p['trades']}" for p in summ))
        if ev:
            streams[b] = ev[max(ev)]          # R and stop money do not depend on the risk level
    v32 = [e for e in V.load() if e[2] == "V32"]
    base = sorted(sum(streams.values(), []))
    t0 = base[0][0]
    ev = sorted(base + [e for e in v32 if e[0] >= t0])
    say(f"\n2. Shared $200 account from MT5 trades: {len(base)} bot trades + {len(ev) - len(base)} v3.2 trades, {t0.date()} ..")
    say("risk  v3.2x | history: final  DD%  v32 taken/skip | MC 300: bust  x10<=24m  bal@24m p50  DD p50/p90")
    by = {}
    for e in ev: by.setdefault(e[2], []).append(e[3])
    q = lambda xs, f: sorted(xs)[int(f * (len(xs) - 1))]
    for risk in (4.0, 3.0):
        for mult in (0, 0.5, 1.0):
            h = V.sim(ev, risk, mult)
            rnd = random.Random(int(risk * 100 + mult * 10))
            res = [V.sim([(o, c, b, rnd.choice(by[b]), pl) for o, c, b, pr, pl in ev], risk, mult) for _ in range(300)]
            say(f"{risk:3.0f}%  {mult:4.2f} | {h['final']:12,.0f} {h['mdd']:5.1f}  {h['v32_taken']:3d}/{h['v32_skip']:3d}"
                f" | {sum(r['bust'] for r in res) / 300:5.1%} {sum(r['x10'] <= 24 for r in res) / 300:6.1%}"
                f" {q([r['bal24'] for r in res], .5):10,.0f}  {q([r['mdd'] for r in res], .5):5.1f}/{q([r['mdd'] for r in res], .9):5.1f}")
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mb200_check_out.txt"), "w").write("\n".join(OUT) + "\n")
