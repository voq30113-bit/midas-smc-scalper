"""MIDAS on a cent account: same replay as research/min_capital.py, but min lot and lot step = 0.0001 standard lot
(0.01 cent lot), i.e. the min-lot problem disappears. Two cases: gold only (cent accounts usually carry forex + metals),
and all six bots (only if the broker offers indices/crypto on cent). Monte Carlo 300 runs, 'bust' = -50% of start.

  python research/cent_account.py   -> research/cent_account_out.txt
"""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini100 as M

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def sim(ev, C, risk, cent, bots, cap_pct=30.0):
    bal, peak, mdd, open_pos, t0, x10, bust = C, C, 0.0, [], ev[0][0], None, False
    taken = skipped = 0
    for o, c, bot, pr, per_lot in ev:
        if bot not in bots:
            continue
        open_pos.sort(key=lambda x: x[0])
        while open_pos and open_pos[0][0] <= o:
            cc, pnl, _ = open_pos.pop(0)
            bal += pnl; peak = max(peak, bal); mdd = max(mdd, 1 - bal / peak)
            if x10 is None and bal >= 10 * C: x10 = (cc - t0).days / 30.4
            if bal <= C / 2: bust = True
        if bust: break
        r = risk * (0.5 if bot == "US30" else 1.0)
        want = min(bal, max(M.SIZE_CAP, 100 * C)) * r / 100.0
        step = 0.0001 if cent else 0.01
        mn = 0.0001 if cent else M.MIN_LOT[bot]
        lot = math.floor(want / per_lot / step + 1e-9) * step
        if lot < mn:
            if mn * per_lot > want * 1.5:
                skipped += 1; continue
            lot = mn
        rm = lot * per_lot
        if sum(x[2] for x in open_pos) + rm > bal * cap_pct / 100.0: continue
        taken += 1; open_pos.append((c, pr * rm, rm))
    return dict(bust=bust, x10=x10 if x10 is not None else 99, mdd=100 * mdd, final=bal, skip=skipped / max(1, taken + skipped))


if __name__ == "__main__":
    ev = M.load(); lines = []
    by = {}
    for e in ev: by.setdefault(e[2], []).append(e[3])
    q = lambda xs, f: sorted(xs)[int(f * (len(xs) - 1))]
    lines.append("case                         C    risk | hist final  DD  skip | MC bust  x10<=24m  x10<=48m  final p50   DD p50")
    for name, bots in (("gold only", {"XAU"}), ("all six bots", set(M.BOTS)), ("five, no DE30", set(M.BOTS) - {"DE30"})):
        for cent in (False, True):
            for C in (100,):
                for risk in ((3, 4, 6, 8, 10) if name == "gold only" else (2, 3, 4, 5)):
                    rnd = random.Random(risk * 7 + cent)
                    res = [sim([(o, c, b, rnd.choice(by[b]), pl) for o, c, b, pr, pl in ev], C, risk, cent, bots) for _ in range(300)]
                    h = sim(ev, C, risk, cent, bots)
                    lines.append(f"{name:<13} {'cent' if cent else 'std ':<5} ${C:<4} {risk:>3}% | ${h['final']:>9.0f} {h['mdd']:>3.0f}% {100*h['skip']:>3.0f}% | "
                                 f"{100*sum(r['bust'] for r in res)/300:>5.0f}%  {100*sum(r['x10']<=24 for r in res)/300:>6.0f}%  "
                                 f"{100*sum(r['x10']<=48 for r in res)/300:>7.0f}%  ${q([r['final'] for r in res],.5):>9.0f}  {q([r['mdd'] for r in res],.5):>4.0f}%")
    txt = "\n".join(lines); print(txt)
    open(os.path.join(ROOT, "research", "cent_account_out.txt"), "w", encoding="utf8").write(txt + "\n")
