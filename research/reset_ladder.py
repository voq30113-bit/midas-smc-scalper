"""MIDAS mini $100: risk ladder that climbs with the balance and resets at milestones ("reset ladder").

Cycle: starts at balance S (first S = $100). Risk climbs from BASE% at S to TOP% at S x M (log-linear in the balance,
or in N equal steps). When the balance reaches S x M the cycle resets: S = that balance, risk back to BASE%.
Below S the risk stays at BASE% (optionally halved under S x 0.7: "brake"). A bust (balance <= $50) refills $100 and
restarts the cycle. Same replay as research/mini100.py: six live bots, real min lots, 30% open-risk cap, size cap $10k.

  python research/reset_ladder.py        -> research/reset_ladder_out.txt
"""
import os, sys, math, random, datetime as dt
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini100 as M

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


class Policy:
    def __init__(self, base, top, mult, steps=0, brake=False, reset=True, name=None):
        self.base, self.top, self.mult, self.steps, self.brake, self.reset = base, top, mult, steps, brake, reset
        self.name = name or f"{base}->{top}% x{mult}{' steps' + str(steps) if steps else ''}{' brake' if brake else ''}{'' if reset else ' NO-RESET'}"
        self.S = M.START

    def restart(self):
        self.S = M.START

    def risk(self, bal):
        if self.reset and bal >= self.S * self.mult:
            self.S = bal
        if bal < self.S:
            return self.base * (0.5 if self.brake and bal < 0.7 * self.S else 1.0)
        f = min(1.0, math.log(bal / self.S) / math.log(self.mult))
        if self.steps:
            f = math.floor(f * self.steps) / self.steps
        return self.base + (self.top - self.base) * f


class Fixed:
    def __init__(self, r): self.r, self.name = r, f"fixed {r}%"
    def restart(self): pass
    def risk(self, bal): return self.r


class OldLadder:
    name = "old ladder 10/7/5/3/2"
    def restart(self): pass
    def risk(self, bal): return M.ladder(bal)


def sim(ev, pol, cap_pct=30.0, min_mult=1.5):
    """Same rules as mini100.sim; the risk % comes from the policy at each entry."""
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
            if bal <= M.BUST:                       # bust: refill $100, open positions dropped, cycle restarts
                busts += 1; bal = peak = M.START; pol.restart()
                open_pos = [(x[0], 0.0, 0.0) for x in open_pos]
        if c is None:
            break
        want = min(bal, M.SIZE_CAP) * pol.risk(bal) / 100.0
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


EV = None


def _init():
    global EV
    EV = M.load()


def _mc(args):
    pol, n, seed = args
    by = {}
    for e in EV:
        by.setdefault(e[2], []).append(e[3])
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        ev2 = [(o, c, b, rnd.choice(by[b]), pl) for o, c, b, pr, pl in EV]
        out.append(sim(ev2, pol))
    return pol.name, out


def q(xs, f):
    xs = sorted(xs); return xs[int(f * (len(xs) - 1))]


if __name__ == "__main__":
    pols = [Fixed(3), Fixed(4), Fixed(5), OldLadder()]
    for base in (2, 3, 4):
        for top in (6, 8, 10, 12):
            for mult in (2, 3, 5, 10):
                pols.append(Policy(base, top, mult))
    pols += [Policy(4, 10, 5, steps=3), Policy(4, 10, 5, brake=True), Policy(3, 8, 5, brake=True),
             Policy(4, 10, 5, reset=False), Policy(3, 8, 5, reset=False), Policy(4, 10, 3, brake=True),
             Policy(5, 5, 5, brake=True, name="fixed 5% brake (x5 cycle)"), Policy(4, 4, 3, brake=True, name="fixed 4% brake (x3 cycle)"),
             Policy(4, 6, 3, brake=True), Policy(5, 8, 3, brake=True), Policy(3, 6, 2, brake=True), Policy(4, 8, 2, brake=True),
             Policy(5, 7, 2, brake=True)]
    _init()
    hist = {p.name: sim(EV, p) for p in pols}
    N = 300
    with ProcessPoolExecutor(max_workers=max(2, os.cpu_count() - 4), initializer=_init) as ex:
        res = dict(ex.map(_mc, [(p, N, 11) for p in pols]))
    lines = ["policy                         | hist: $1k mo / $10k mo / DD% / busts | MC: P(bust) P($1k<=12m) P($10k<=24m) DD p50/p90  median months to $1k"]
    rows = []
    for p in pols:
        h, r = hist[p.name], res[p.name]
        pb = sum(x["busts"] > 0 for x in r) / N
        p1 = sum(x["t1k"] <= 12 for x in r) / N
        p10 = sum(x["t10k"] <= 24 for x in r) / N
        rows.append((p.name, h, pb, p1, p10, q([x["mdd"] for x in r], .5), q([x["mdd"] for x in r], .9), q([x["t1k"] for x in r], .5)))
    for name, h, pb, p1, p10, d5, d9, m1 in rows:
        lines.append(f"{name:<30} | {h['t1k']:>5.1f} / {h['t10k']:>5.1f} / {h['mdd']:>4.0f} / {h['busts']} | "
                     f"{pb:>5.2f} {p1:>6.2f} {p10:>6.2f}   {d5:>3.0f}/{d9:>3.0f}   {m1:>5.1f}")
    txt = "\n".join(lines)
    print(txt)
    open(os.path.join(ROOT, "research", "reset_ladder_out.txt"), "w", encoding="utf8").write(txt + "\n")
