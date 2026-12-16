"""Per-phase parameter tuning on real MT5 sweeps (backtests/ph_<bot>/pass_N.csv from tools/opt_queue.py).

Each bot was swept on a 3x3 grid of its two main engine inputs over 2022-2026 (M1 OHLC, live config otherwise).
Walk-forward by year: for test year Y the agent only sees trades closed before Y.
  live       : the live parameter set, unchanged
  global     : the single set with the best training sum-R (classic re-optimisation, no phases)
  per-phase  : for each phase, the set with the best training sum-R inside that phase (n>=10, else the global pick);
               in year Y every day uses the set chosen for that day's phase (phase known before the day opens)
Switching sets per day ignores overlap between sets' positions (each engine holds one position at a time).

  python research/phase_tune_mt5.py
"""
import csv, os, glob, datetime as dt, collections, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phases as P

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SWEPT = {"US30": ("InpMomK", "InpMomSL_ATR"), "DE30": ("InpOpMinutes", "InpOpLastMin"), "USTEC": ("InpOpMinutes", "InpOpLastMin"),
         "BTC": ("InpShkK", "InpShkHoldH"), "ETH": ("InpShkK", "InpShkHoldH")}
LIVE = {"US30": (2.0, 3.0), "DE30": (60, 180), "USTEC": (60, 180), "BTC": (2.0, 12), "ETH": (2.0, 12)}
SYM = {"US30": "US30", "DE30": "DE30", "USTEC": "USTEC", "BTC": "BTCUSD", "ETH": "ETHUSD"}
OUT = []


def say(*a):
    s = " ".join(str(x) for x in a); print(s); OUT.append(s)


def load(bot):
    ph = P.phases(SYM[bot])
    passes = {}
    for f in glob.glob(os.path.join(ROOT, "backtests", "ph_" + bot, "pass_*.csv")):
        prm = dict(l.strip().split("=", 1) for l in open(f[:-4] + ".params") if "=" in l)
        key = tuple(float(prm[k]) for k in SWEPT[bot])
        tr = []
        for r in csv.DictReader(open(f, encoding="utf8", errors="replace")):
            o = dt.datetime.fromisoformat(r["open_utc"]); c = dt.datetime.fromisoformat(r["close_utc"])
            p = P.phase_on(ph, o.date())
            if p:
                tr.append(dict(o=o, c=c, r=float(r["pnl_r"]), trend=p[0], vol=p[1]))
        passes[key] = tr
    return passes


def pick(passes, train_filter):
    best, bk = None, None
    for k, tr in passes.items():
        rs = [t["r"] for t in tr if train_filter(t)]
        if len(rs) >= 10 and (best is None or sum(rs) > best):
            best, bk = sum(rs), k
    return bk


if __name__ == "__main__":
    tot = collections.defaultdict(list)
    for bot in SWEPT:
        passes = load(bot)
        if len(passes) < 9:
            say(bot, "missing passes", len(passes)); continue
        say(f"\n{bot}: grid {SWEPT[bot]}  full-period sumR per set:",
            {k: round(sum(t['r'] for t in v), 1) for k, v in sorted(passes.items())})
        res = collections.defaultdict(list)
        for Y in (2023, 2024, 2025, 2026):
            tr_ok = lambda t: t["c"].date() < dt.date(Y, 1, 1)
            test = lambda t: t["o"].year == Y
            res["live"] += [t for t in passes[LIVE[bot]] if test(t)]
            g = pick(passes, tr_ok)
            res["global re-opt"] += [t for t in passes[g] if test(t)]
            for kn, kf, names in (("per-phase trend", lambda t: t["trend"], P.TRENDS),
                                  ("per-phase trend+vol", lambda t: t["trend"] + t["vol"],
                                   [a + b for a in P.TRENDS for b in ("LOW", "HIGH")])):
                chosen = {}
                for ph in names:
                    chosen[ph] = pick(passes, lambda t, ph=ph: tr_ok(t) and kf(t) == ph) or g
                    res[kn] += [t for t in passes[chosen[ph]] if test(t) and kf(t) == ph]
                if kn == "per-phase trend":
                    say(f"  {Y}: global {g}  per-phase {chosen}")
        for k, ts in res.items():
            ts.sort(key=lambda t: t["o"]); rs = [t["r"] for t in ts]; s = P.stats(rs)
            say(f"  {k:<22} n {s['n']:>4}  sumR {s['sum']:>6}  PF {s['pf']:>5}  DD(R) {P.maxdd_r(rs):>5}")
            tot[k] += ts
    say("\nALL 5 bots, out of sample 2023-2026:")
    for k, ts in tot.items():
        ts.sort(key=lambda t: t["o"]); rs = [t["r"] for t in ts]; s = P.stats(rs)
        say(f"  {k:<22} n {s['n']:>4}  sumR {s['sum']:>6}  avgR {s['avg']:>6}  PF {s['pf']:>5}  DD(R) {P.maxdd_r(rs):>5}")
    open(os.path.join(ROOT, "research", "phase_tune_mt5_out.txt"), "w", encoding="utf8").write("\n".join(OUT) + "\n")
