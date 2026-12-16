"""MT5 confirmation of the $100 risk policy "Kelly 4% + reset x3" (research/risk_tune.py).

MT5 runs (tools/opt_queue.py, jobs kv25_* = 2025-01..2026-12, kv22_* = 2022-01..2026-12), one bot per $100 account,
4 passes each: base risk {Kelly share x 4%, 4%} x ladder {off, on}. The EA's own ladder is used:
  InpUseRatchet=true, InpRatchetPct=200 (re-anchor at 3x), InpScaleStepPct=40, InpScaleAddPct=0.15 x Kelly base.
Checks:
  1. MT5 per bot: final balance, max DD, trades for each pass.
  2. Simulator vs MT5: the replay engine (same ladder logic) run on each MT5 pass's own trades must land near MT5.
  3. Shared $100 account (all six bots) replayed from the MT5 $100 journals, Kelly+ladder vs equal 4%, + Monte Carlo.

  python research/kv_check.py   -> research/kv_check_out.txt
"""
import os, sys, csv, glob, json, math, random, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini100 as M
import risk_tune as R

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
KELLY = {"XAU": 5.01, "US30": 2.0, "DE30": 3.77, "USTEC": 3.28, "BTC": 4.83, "ETH": 5.1}
OUT = []


def say(*a):
    s = " ".join(str(x) for x in a); print(s); OUT.append(s)


class EALadder:
    """The EA's HyperGrowth ladder + ratchet: risk = base + floor((bal-S)/(S*0.4)) * add, S re-anchored at bal >= 3S."""
    def __init__(self, base, add, name):
        self.base, self.add, self.name, self.S = base, add, name, M.START

    def restart(self):
        self.S = M.START

    def risk(self, bal, peak, bot):
        if bal >= self.S * 3.0:
            self.S = bal
        g = bal - self.S
        return self.base[bot] + (math.floor(g / (self.S * 0.4)) * self.add[bot] if g > 0 else 0.0)


def passes(tag, bot):
    out = {}
    for f in glob.glob(os.path.join(ROOT, "backtests", f"{tag}_{bot}", "pass_*.csv")):
        prm = dict(l.strip().split("=", 1) for l in open(f[:-4] + ".params") if "=" in l)
        key = (round(float(prm["InpBaseRiskPct"]), 2), round(float(prm["InpScaleAddPct"]), 2))
        rows = list(csv.DictReader(open(f, encoding="utf8", errors="replace")))
        ev = []
        for r in rows:
            pr, pm, lot = float(r["pnl_r"]), float(r["pnl_money"]), float(r["lot"])
            if abs(pr) < 0.05 or lot <= 0:
                continue
            ev.append((dt.datetime.fromisoformat(r["open_utc"]), dt.datetime.fromisoformat(r["close_utc"]), bot, pr,
                       abs(pm / pr) / lot))
        bal = [float(r["balance_after"]) for r in rows]
        peak, mdd = 100.0, 0.0
        for b in bal:
            peak = max(peak, b); mdd = max(mdd, 1 - b / peak)
        out[key] = dict(final=bal[-1] if bal else 100.0, mdd=100 * mdd, n=len(rows), ev=sorted(ev))
    return out


def label(bot, key):
    base, add = key
    return f"{'kelly' if abs(base - KELLY[bot]) < 0.02 and abs(base - 4.0) > 0.02 else '4%':<5}{' +ladder' if add > 0 else ''}"


if __name__ == "__main__":
    for tag in ("kv25", "kv22"):
        say(f"\n==== {tag}: {'2025-01 -> 2026-12' if tag == 'kv25' else '2022-01 -> 2026-12'} ====")
        say("1+2. per bot on its own $100: MT5 final / DD / trades   vs  simulator on the same trades")
        allp = {}
        M.SIZE_CAP = 1e12                      # MT5 compounds without a cap: compare like with like
        for bot in KELLY:
            P = passes(tag, bot)
            allp[bot] = P
            for key, p in sorted(P.items()):
                pol = EALadder({bot: key[0]}, {bot: key[1]}, "")
                s = R.sim(p["ev"], pol, cap_pct=1000.0) if p["ev"] else {"final": 100.0, "mdd": 0.0}
                say(f"  {bot:<6} base {key[0]:>4} add {key[1]:>4}  MT5 ${p['final']:>10.0f} DD {p['mdd']:>4.0f}% n {p['n']:>4}"
                    f"   | sim ${s['final']:>10.0f} DD {s['mdd']:>4.0f}%")
        # shared account from the MT5 $100 trades: R and money-per-lot of each trade from the flat-risk Kelly pass
        say("3. shared $100 account (six bots), replayed from the MT5 trades")
        ev = []
        for bot, P in allp.items():
            k = [key for key in P if abs(key[0] - KELLY[bot]) < 0.02 and key[1] == 0.0] or list(P)
            ev += P[k[0]]["ev"] if P else []
        M.SIZE_CAP = 10000.0
        ev.sort()
        if not ev:
            continue
        pols = [EALadder(KELLY, {b: round(0.15 * v, 2) for b, v in KELLY.items()}, "kelly 4% + reset x3 (EA ladder)"),
                EALadder(KELLY, {b: 0.0 for b in KELLY}, "kelly 4% flat"),
                EALadder({b: 4.0 for b in KELLY}, {b: 0.0 for b in KELLY}, "equal 4% flat"),
                EALadder({b: 5.0 for b in KELLY}, {b: 0.0 for b in KELLY}, "equal 5% flat")]
        for pol in pols:
            h = R.sim(ev, pol)
            m = R.mc((ev, pol, 300, 31))
            say(f"  {pol.name:<34} real path ${h['final']:>9.0f} DD {h['mdd']:>3.0f}% busts {h['busts']} 1k@{h['t1k']:.1f}m"
                f" | MC bust {m['bust']:.2f}  $1k<=12m {m['k1_12']:.2f}  $10k<=24m {m['k10_24']:.2f}  DD {m['dd50']:.0f}/{m['dd90']:.0f}")
    open(os.path.join(ROOT, "research", "kv_check_out.txt"), "w", encoding="utf8").write("\n".join(OUT) + "\n")
