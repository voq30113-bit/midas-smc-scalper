"""MIDAS mini $100: search for a risk policy that grows fast but busts less, with an out-of-sample check.

Building blocks (combined in a grid):
  weights  equal | kelly (per-bot risk share ~ each bot's single-bot Kelly fraction, shrunk 50% toward the mean)
           | sqrt (share ~ sqrt of Kelly: milder). Shares are normalised to mean 1, clipped to [0.3, 2.5].
  level    mean risk % per trade (3..7)
  dd       none | throttle: risk x max(0.35, 1 - DD/40%) where DD = drop from the account's peak
           | mild: untouched to DD 25%, then down to x0.5 at DD 50%
  ladder   none | reset x3: risk climbs x1.6 from cycle start S to S x 3, then the cycle resets (research/reset_ladder.py)

Protocol (no peeking):
  TRAIN  Kelly shares and the ranking use only 2022-2024 trades; Monte Carlo on the 2022-2024 timeline (36 months)
  TEST   the same policies, Monte Carlo drawing R only from each bot's 2025-2026 trades, on the 2025-2026 timeline,
         plus the one real 2025-2026 path. A $100 account is started at the beginning of each window.

  python research/risk_tune.py   -> research/risk_tune_out.txt
"""
import os, sys, math, random, datetime as dt
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini100 as M

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BOTS = list(M.BOTS)


def kelly(rs):
    rs = np.array(rs); best, bf = 0.0, 0.0
    for f in np.arange(0.002, 0.6, 0.002):
        if np.any(1 + f * rs <= 0):
            break
        v = np.log1p(f * rs).mean()
        if v > best:
            best, bf = v, f
    return bf


def shares(ev, kind):
    if kind == "equal":
        return {b: 1.0 for b in BOTS}
    k = {b: kelly([e[3] for e in ev if e[2] == b]) for b in BOTS}
    m = np.mean(list(k.values()))
    k = {b: 0.5 * v + 0.5 * m for b, v in k.items()}            # shrink toward the mean: estimates are noisy
    if kind == "sqrt":
        k = {b: math.sqrt(v) for b, v in k.items()}
    m = np.mean(list(k.values()))
    return {b: min(2.5, max(0.3, v / m)) for b, v in k.items()}


class Pol:
    def __init__(self, w, wname, level, dd, ladder):
        self.w, self.level, self.dd, self.ladder = w, level, dd, ladder
        self.name = f"{wname:<5} {level}% dd:{dd:<8} ladder:{ladder}"
        self.S = M.START

    def restart(self):
        self.S = M.START

    def risk(self, bal, peak, bot):
        r = self.level * self.w[bot]
        if self.ladder == "reset3":
            if bal >= self.S * 3:
                self.S = bal
            if bal > self.S:
                r *= 1 + 0.6 * min(1.0, math.log(bal / self.S) / math.log(3))
        if self.dd == "throttle":
            r *= max(0.35, 1 - (1 - bal / peak) / 0.40)
        elif self.dd == "mild":                                   # untouched until DD 25%, then down to x0.5 at DD 50%
            r *= max(0.5, 1 - max(0.0, (1 - bal / peak) - 0.25) / 0.5)
        return r


def sim(ev, pol, cap_pct=30.0, min_mult=1.5):
    pol.restart()
    bal, peak, mdd, busts, open_pos, hit, t0 = M.START, M.START, 0.0, 0, [], {}, ev[0][0]
    for o, c, bot, pr, per_lot in ev + [(dt.datetime.max, None, None, None, None)]:
        open_pos.sort(key=lambda x: x[0])
        while open_pos and open_pos[0][0] <= o:
            cc, pnl, _ = open_pos.pop(0)
            bal += pnl; peak = max(peak, bal); mdd = max(mdd, 1 - bal / peak)
            for m in (1000, 10000):
                if bal >= m and m not in hit:
                    hit[m] = (cc - t0).days / 30.4
            if bal <= M.BUST:
                busts += 1; bal = peak = M.START; pol.restart()
                open_pos = [(x[0], 0.0, 0.0) for x in open_pos]
        if c is None:
            break
        want = min(bal, M.SIZE_CAP) * pol.risk(bal, peak, bot) / 100.0
        lot = math.floor(want / per_lot / 0.01 + 1e-9) * 0.01
        if lot < M.MIN_LOT[bot]:
            if M.MIN_LOT[bot] * per_lot > want * min_mult:
                continue
            lot = M.MIN_LOT[bot]
        rm = lot * per_lot
        if sum(x[2] for x in open_pos) + rm > bal * cap_pct / 100.0:
            continue
        open_pos.append((c, pr * rm, rm))
    return dict(final=bal, mdd=100 * mdd, busts=busts, t1k=hit.get(1000, 99), t10k=hit.get(10000, 99))


def mc(args):
    ev, pol, n, seed = args
    by = {}
    for e in ev:
        by.setdefault(e[2], []).append(e[3])
    rnd = random.Random(seed); out = []
    for _ in range(n):
        out.append(sim([(o, c, b, rnd.choice(by[b]), pl) for o, c, b, pr, pl in ev], pol))
    N = len(out)
    q = lambda xs, f: sorted(xs)[int(f * (N - 1))]
    return dict(bust=sum(x["busts"] > 0 for x in out) / N, k1_12=sum(x["t1k"] <= 12 for x in out) / N,
                k10_24=sum(x["t10k"] <= 24 for x in out) / N, dd50=q([x["mdd"] for x in out], .5),
                dd90=q([x["mdd"] for x in out], .9), fin50=q([x["final"] for x in out], .5))


if __name__ == "__main__":
    ev = M.load()
    train = [e for e in ev if e[0].year <= 2024]
    test = [e for e in ev if e[0].year >= 2025]
    W = {k: shares(train, k) for k in ("equal", "kelly", "sqrt")}
    lines = ["risk shares learned on 2022-2024: " + "; ".join(f"{k}: " + ", ".join(f"{b} {v:.2f}" for b, v in w.items())
                                                            for k, w in W.items() if k != "equal")]
    pols = [Pol(W[w], w, lv, dd, ld) for w in W for lv in (3, 4, 5, 6, 7) for dd in ("none", "throttle", "mild")
            for ld in ("none", "reset3")]
    N = 200
    with ProcessPoolExecutor(max_workers=max(2, os.cpu_count() - 4)) as ex:
        tr = list(ex.map(mc, [(train, p, N, 21) for p in pols]))
        te = list(ex.map(mc, [(test, p, N, 22) for p in pols]))
    hist = [sim(test, p) for p in pols]
    rows = list(zip(pols, tr, te, hist))
    hdr = ("policy                                 | TRAIN 22-24 MC: bust  $1k<=12m $10k<=24m DD50 | TEST 25-26 MC: bust  $1k<=12m"
           " $10k<=24m DD50/DD90 | real 25-26 path: final, DD")
    lines.append(hdr)
    for p, a, b, h in rows:
        lines.append(f"{p.name:<38} | {a['bust']:>5.2f} {a['k1_12']:>6.2f} {a['k10_24']:>8.2f} {a['dd50']:>5.0f} | "
                     f"{b['bust']:>5.2f} {b['k1_12']:>6.2f} {b['k10_24']:>8.2f} {b['dd50']:>4.0f}/{b['dd90']:<4.0f} | "
                     f"${h['final']:>8.0f} {h['mdd']:>3.0f}% busts {h['busts']}")
    # pick on TRAIN only: fastest ($1k within 12 months) among policies with train bust <= 5% / 10%
    for cap in (0.05, 0.10):
        ok = [r for r in rows if r[1]["bust"] <= cap]
        best = max(ok, key=lambda r: (r[1]["k1_12"], r[1]["k10_24"]))
        lines.append(f"\nchosen on TRAIN (bust <= {cap:.0%}): {best[0].name}\n   train {best[1]}\n   TEST  {best[2]}\n   real 25-26 {best[3]}")
    txt = "\n".join(lines); print(txt)
    open(os.path.join(ROOT, "research", "risk_tune_out.txt"), "w", encoding="utf8").write(txt + "\n")
