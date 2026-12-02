"""Round 5: engines for FX majors (EURUSD, GBPUSD), Dukascopy M5 2021 - 11/2026 with Exness hour spreads (0.6 / 0.7 pip).
Choose on DEV (< 2024), read VAL once. Results in R, costs included (engines3.sim / orb2.sim conventions).

  orb      London-open range (Frankfurt clock 08:00-09:00 / 09:00-10:00), first close outside -> follow, flat NY 11:00 or 15:55
  asia     00-07 UTC range, first close outside 07-12 UTC -> follow (classic London breakout), flat 16 UTC
  asiafade same break, faded back into the range (stop = range height beyond the close, target = range middle)
  shock    hourly shock follow / fade (engines3)
  fix      London 16:00 fix: the 15:00-16:00 London move, faded for 2 hours after 16:00
  lnmom    London-morning direction (07-12 UTC) -> follow through the NY afternoon (12-16 UTC)
  mr       Asian-session mean reversion: M5 close beyond 2.5 sd Bollinger (20) between 00-06 UTC -> fade to the mean
"""
import math, sys, time
from duka import load_duka
from engines2 import X, DEV_END, bands
from engines3 import sim, hourly_atr, sig_shock, sig_asia, line
import orb2

UTC = lambda x, i: (x.b[i][0] % 86400) // 60


def sig_asiafade(x, last=12 * 60):
    out, rng = [], {}
    for i in range(x.n):
        t = x.b[i][0]; d = t // 86400; m = UTC(x, i)
        if m < 7 * 60:
            r = rng.setdefault(d, [x.b[i][2], x.b[i][3], False]); r[0] = max(r[0], x.b[i][2]); r[1] = min(r[1], x.b[i][3])
        elif m < last and d in rng and not rng[d][2]:
            hi, lo, _ = rng[d]; c = x.b[i][4]
            if c > hi or c < lo:
                s = -1 if c > hi else 1; rng[d][2] = True
                out.append((i, s, hi - lo, (hi + lo) / 2, (16 * 60 - m) // 5))
    return out


def sig_fix(x, H, stop=1.5):
    """Frankfurt clock = London + 1h: 16:00 London = 17:00 eu clock."""
    out, base = [], {}
    for i in range(x.n):
        d, m = x.nyday[i], x.eu[i]
        if m == 16 * 60 - 5: base[d] = x.b[i][4]
        elif m == 17 * 60 - 5 and d in base:
            mv = x.b[i][4] - base[d]
            if mv: out.append((i, -1 if mv > 0 else 1, stop * H[i], None, 24))
    return out


def sig_lnmom(x, H, stop=1.5):
    out, base = [], {}
    for i in range(x.n):
        d = x.b[i][0] // 86400; m = UTC(x, i)
        if m == 7 * 60 - 5: base[d] = x.b[i][4]
        elif m == 12 * 60 - 5 and d in base:
            mv = x.b[i][4] - base[d]
            if mv: out.append((i, 1 if mv > 0 else -1, stop * H[i], None, 48))
    return out


def sig_mr(x, k=2.5, stop=1.5, H=None):
    mid, sd = x.bb
    out = []
    for i in range(30, x.n):
        m = UTC(x, i)
        if not (0 <= m < 6 * 60) or sd[i] <= 0: continue
        c = x.b[i][4]
        if c > mid[i] + k * sd[i]: out.append((i, -1, stop * H[i], mid[i], 24))
        elif c < mid[i] - k * sd[i]: out.append((i, 1, stop * H[i], mid[i], 24))
    return out


if __name__ == "__main__":
    for sym in sys.argv[1:] or ["EURUSD", "GBPUSD"]:
        x = X(load_duka(sym)); H = hourly_atr(x); D = orb2.daily(x); x.bb = bands(x)
        print("=====", sym); sys.stdout.flush()
        for st in (480, 540):
            S = orb2.signals(x, st, 60, 180, "eu", D=D)
            for ex in (11 * 60, 15 * 60 + 55):
                print(orb2.stat(orb2.sim(x, S, exit_ny=ex), f"orb eu{st // 60}:00 flat NY {ex // 60}:{ex % 60:02d}"))
            print(orb2.stat(orb2.sim(x, orb2.filt(S, "tr", lambda v: v > 0)), f"orb eu{st // 60}:00 + 20d trend"))
        print(line(sim(x, sig_asia(x, 12 * 60, 16 * 60)), "asia 00-07 break 07-12 flat 16"))
        print(line(sim(x, sig_asiafade(x)), "asia break faded to the middle"))
        for k in (2.0, 3.0):
            for fol in (True, False):
                print(line(sim(x, sig_shock(x, H, k, fol, 6)), f"shock k{k} {'follow' if fol else 'fade'} 6h"))
        print(line(sim(x, sig_fix(x, H)), "London fix fade 2h"))
        print(line(sim(x, sig_lnmom(x, H)), "London morning -> NY afternoon"))
        for k in (2.0, 2.5, 3.0): print(line(sim(x, sig_mr(x, k, 1.5, H)), f"Asian MR bb{k}"))
        sys.stdout.flush()
