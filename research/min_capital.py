"""MIDAS mini: how much starting capital does the six-bot system need?

Same replay as research/mini100.py (x15 journals 2022-2026, Exness min lots, min-lot rule 1.5x, 30% open-risk cap),
risk 4% per trade (US30 2%) or 3% (US30 1.5%). For each starting capital C:
  skipped   share of trades the account cannot take (min lot would risk > 1.5x the wanted money)
  bust      balance falls to half of C (Monte Carlo, 300 runs, R drawn from each bot's own outcomes)
  x10/24m   reaches 10x C within 24 months
  stuck     after 12 months the account still skips > 40% of trades (alive but crippled by min lots)

  python research/min_capital.py   -> research/min_capital_out.txt
"""
import os, sys, math, random
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini100 as M

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def sim(ev, C, risk, cap_pct=30.0):
    bal, peak, mdd, bust, open_pos, t0 = C, C, 0.0, False, [], ev[0][0]
    taken = skipped = 0; sk12 = [0, 0]; x10 = None
    for o, c, bot, pr, per_lot in ev:
        open_pos.sort(key=lambda x: x[0])
        while open_pos and open_pos[0][0] <= o:
            cc, pnl, _ = open_pos.pop(0)
            bal += pnl; peak = max(peak, bal); mdd = max(mdd, 1 - bal / peak)
            if x10 is None and bal >= 10 * C:
                x10 = (cc - t0).days / 30.4
            if bal <= C / 2:
                bust = True
        if bust:
            break
        r = risk * (0.5 if bot == "US30" else 1.0)
        want = min(bal, max(M.SIZE_CAP, 100 * C)) * r / 100.0
        lot = math.floor(want / per_lot / 0.01 + 1e-9) * 0.01
        mo = (o - t0).days / 30.4
        if lot < M.MIN_LOT[bot]:
            if M.MIN_LOT[bot] * per_lot > want * 1.5:
                skipped += 1
                if 12 <= mo < 18: sk12[1] += 1
                continue
            lot = M.MIN_LOT[bot]
        rm = lot * per_lot
        if sum(x[2] for x in open_pos) + rm > bal * cap_pct / 100.0:
            continue
        taken += 1
        if 12 <= mo < 18: sk12[0] += 1
        open_pos.append((c, pr * rm, rm))
    stuck = (sk12[0] + sk12[1]) > 0 and sk12[1] / (sk12[0] + sk12[1]) > 0.4
    return dict(skip=skipped / max(1, taken + skipped), bust=bust, x10=x10 if x10 is not None else 99, mdd=100 * mdd, stuck=stuck)


EV = None


def _init():
    global EV
    EV = M.load()


def run(args):
    C, risk, n = args
    by = {}
    for e in EV:
        by.setdefault(e[2], []).append(e[3])
    rnd = random.Random(int(C * 10 + risk))
    res = [sim([(o, c, b, rnd.choice(by[b]), pl) for o, c, b, pr, pl in EV], C, risk) for _ in range(n)]
    hist = sim(EV, C, risk)
    q = lambda xs, f: sorted(xs)[int(f * (len(xs) - 1))]
    return (C, risk, hist, sum(r["bust"] for r in res) / n, sum(r["x10"] <= 24 for r in res) / n,
            sum(r["stuck"] for r in res) / n, q([r["skip"] for r in res], .5), q([r["mdd"] for r in res], .5))


if __name__ == "__main__":
    grid = [(C, r, 300) for r in (4.0, 3.0) for C in (100, 150, 200, 300, 500, 1000, 2000)]
    with ProcessPoolExecutor(max_workers=max(2, os.cpu_count() - 4), initializer=_init) as ex:
        rows = list(ex.map(run, grid))
    lines = ["capital risk | history: skipped  DD | MC: bust(-50%)  x10 in 24m  stuck@12m  skipped p50  DD p50"]
    for C, r, h, b, x, st, sk, dd in rows:
        lines.append(f"${C:>5} {r:>3}% | {100 * h['skip']:>6.0f}% {h['mdd']:>4.0f}% | {100 * b:>6.0f}%  {100 * x:>9.0f}%  {100 * st:>8.0f}%"
                     f"  {100 * sk:>9.0f}%  {dd:>5.0f}%")
    txt = "\n".join(lines); print(txt)
    open(os.path.join(ROOT, "research", "min_capital_out.txt"), "w", encoding="utf8").write(txt + "\n")
