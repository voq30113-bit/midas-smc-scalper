"""MIDAS mini $200: does adding the old gold bot v3.2 help the high-risk small account?

Base = research/mini100.py replay (x15 journals of the six live bots, 2022-01 .. 2026-12, Exness min lots,
min-lot rule 1.5x, 30% open-risk cap). Added: v3.2 trades from its single MT5 backtest
(backtests/old_v32_full/v32_r.csv, R per trade, money at the stop per 1.0 lot), same period.
v3.2 risk = main risk x mult. Main risk 4% (US30 2%) or 3% (US30 1.5%).
History replay + Monte Carlo (300 runs, R drawn from each bot's own outcomes, times kept).
  bust   = balance falls to half of the start
  x10    = reaches 10x start within 24 months

  python research/mini200_v32.py   -> research/mini200_v32_out.txt
"""
import os, sys, csv, math, random, datetime as dt
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini100 as M

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
C = 200.0
MIN_LOT = dict(M.MIN_LOT, V32=0.01)


def load():
    ev = M.load()
    t0 = ev[0][0]
    for r in csv.DictReader(open(os.path.join(ROOT, "backtests", "old_v32_full", "v32_r.csv"))):
        o = dt.datetime.fromisoformat(r["open_utc"]); c = dt.datetime.fromisoformat(r["close_utc"])
        if o >= t0 and abs(float(r["pnl_r"])) >= 0.05:
            ev.append((o, c, "V32", float(r["pnl_r"]), float(r["per_lot"])))
    ev.sort()
    return ev


TIERS = [(10000, 1.0), (20000, 0.85), (35000, 0.70), (60000, 0.55), (100000, 0.45), (float("inf"), 0.375)]


def tier_scale(bal):
    """Risk multiplier by balance: full risk up to $10k, steps down to 37.5% from $100k (top bot 4% -> 1.5%)."""
    return next(f for lim, f in TIERS if bal < lim or lim == float("inf"))


def stake(bal, r, floor=0.0, tiers=False):
    if tiers:
        return bal * r * tier_scale(bal) / 100.0
    return max(min(bal, M.SIZE_CAP) * r, bal * min(r, floor)) / 100.0


def sim(ev, risk, mult, cap_pct=30.0, floor=0.0, tiers=False):
    """floor: above SIZE_CAP the stake never falls below min(r, floor)% of the balance."""
    bal, peak, mdd, bust, open_pos, t0 = C, C, 0.0, False, [], ev[0][0]
    x10 = None; n = {"V32": [0, 0], "other": [0, 0]}; bal24 = None
    for o, c, bot, pr, per_lot in ev:
        if bot == "V32" and mult == 0:
            continue
        open_pos.sort(key=lambda x: x[0])
        while open_pos and open_pos[0][0] <= o:
            cc, pnl, _ = open_pos.pop(0)
            bal += pnl; peak = max(peak, bal); mdd = max(mdd, 1 - bal / peak)
            if x10 is None and bal >= 10 * C: x10 = (cc - t0).days / 30.4
            if bal <= C / 2: bust = True
        if bal24 is None and (o - t0).days >= 730: bal24 = bal
        if bust: break
        if isinstance(risk, dict):  # per-bot risk %; v3.2 gets mult as an absolute %
            r = mult if bot == "V32" else risk[bot]
        else:
            r = risk * (0.5 if bot == "US30" else mult if bot == "V32" else 1.0)
        want = stake(bal, r, floor, tiers)
        lot = math.floor(want / per_lot / 0.01 + 1e-9) * 0.01
        k = "V32" if bot == "V32" else "other"
        if lot < MIN_LOT[bot]:
            if MIN_LOT[bot] * per_lot > want * 1.5:
                n[k][1] += 1; continue
            lot = MIN_LOT[bot]
        rm = lot * per_lot
        if sum(x[2] for x in open_pos) + rm > bal * cap_pct / 100.0:
            n[k][1] += 1; continue
        n[k][0] += 1
        open_pos.append((c, pr * rm, rm))
    for cc, pnl, _ in sorted(open_pos):
        if not bust: bal += pnl
    return dict(final=0 if bust else bal, bust=bust, x10=x10 if x10 is not None else 99, mdd=100 * mdd,
                bal24=0 if bust else (bal24 or bal), v32_taken=n["V32"][0], v32_skip=n["V32"][1])


EV = None
def _init():
    global EV
    EV = load()


def run(args):
    risk, mult, nmc = args
    by = {}
    for e in EV: by.setdefault(e[2], []).append(e[3])
    rnd = random.Random(int(risk * 100 + mult * 1000))
    res = [sim([(o, c, b, rnd.choice(by[b]), pl) for o, c, b, pr, pl in EV], risk, mult) for _ in range(nmc)]
    q = lambda xs, f: sorted(xs)[int(f * (len(xs) - 1))]
    return (risk, mult, sim(EV, risk, mult), sum(r["bust"] for r in res) / nmc, sum(r["x10"] <= 24 for r in res) / nmc,
            q([r["bal24"] for r in res], .5), q([r["mdd"] for r in res], .5), q([r["mdd"] for r in res], .9))


if __name__ == "__main__":
    grid = [(r, m, 300) for r in (4.0, 3.0) for m in (0, 0.25, 0.5, 1.0)]
    with ProcessPoolExecutor(max_workers=max(2, os.cpu_count() - 4), initializer=_init) as ex:
        rows = list(ex.map(run, grid))
    L = [f"start ${C:.0f}, 2022-01 .. 2026-12; v3.2 risk = main risk x mult",
         "risk mult | history: final  DD%  v32 taken/skipped | MC: bust  x10<=24m  bal@24m p50  DD p50/p90"]
    for r, m, h, b, x, b24, d50, d90 in rows:
        L.append(f"{r:3.0f}% {m:4.2f} | {h['final']:12,.0f} {h['mdd']:5.1f}  {h['v32_taken']:3d}/{h['v32_skip']:3d}"
                 f" | {b:5.1%} {x:6.1%} {b24:10,.0f}  {d50:5.1f}/{d90:5.1f}")
    out = "\n".join(L)
    print(out)
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mini200_v32_out.txt"), "w").write(out + "\n")
