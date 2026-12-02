"""Index confirmation for the OPEN engine, causal: trade index A only once index B has also broken its own 09:00-10:00
Frankfurt range in the same direction; entry at the bar where both have broken (no look-ahead). Dukascopy 2021-26."""
import sys; sys.path.insert(0, ".")
from orb2 import X, daily, sim, stat, filt, signals
from duka import load_duka


def ranges(x, start=540, mins=60):
    rng = {}
    for i in range(x.n):
        m = x.eu[i]
        if start <= m < start + mins:
            d = x.nyday[i]; r = rng.setdefault(d, [x.b[i][2], x.b[i][3]]); r[0] = max(r[0], x.b[i][2]); r[1] = min(r[1], x.b[i][3])
    return rng


def first_break(x, rng, start=540, mins=60, last=180):
    """day -> (time, side) of the first M5 close outside the range."""
    out = {}
    for i in range(x.n):
        d, m = x.nyday[i], x.eu[i]
        if start + mins <= m < start + mins + last and d in rng and d not in out:
            c = x.b[i][4]; hi, lo = rng[d]
            if c > hi: out[d] = (x.b[i][0], 1)
            elif c < lo: out[d] = (x.b[i][0], -1)
    return out


def confirmed(xa, Da, ra, fa, fb, trend=True, start=540, mins=60, last=180):
    """signals for A: at the first bar (time >= both breaks) inside the window where A's close is still outside its range
    on the agreed side and B broke the same way."""
    from orb2 import signals as _s
    base = {xa.nyday[s[0]]: s for s in _s(xa, start, mins, last, "eu", D=Da)}       # for the trend feature only
    idx = {xa.b[i][0]: i for i in range(xa.n)}
    out = []
    for d, (ta, sa) in fa.items():
        if d not in fb or fb[d][1] != sa: continue
        if trend and (d not in base or base[d][3]["tr"] <= 0): continue
        t0 = max(ta, fb[d][0]); i = idx.get(t0)
        while i is not None and i < xa.n and xa.nyday[i] == d and xa.eu[i] < start + mins + last:
            c = xa.b[i][4]; hi, lo = ra[d]
            if (sa > 0 and c > hi) or (sa < 0 and c < lo):
                out.append((i, sa, (c - lo) if sa > 0 else (hi - c), base[d][3] if d in base else {})); break
            i += 1
    return sorted(out)


if __name__ == "__main__":
    xd, xu = X(load_duka("DE30")), X(load_duka("USTEC"))
    Dd, Du = daily(xd), daily(xu)
    rd, ru = ranges(xd), ranges(xu)
    fd, fu = first_break(xd, rd), first_break(xu, ru)
    for name, x, D, r, fa, fb in (("USTEC", xu, Du, ru, fu, fd), ("DE30", xd, Dd, rd, fd, fu)):
        base = filt(signals(x, 540, 60, 180, "eu", D=D), "tr", lambda v: v > 0)
        print(stat(sim(x, base), f"{name} current (trend filter)"))
        print(stat(sim(x, confirmed(x, D, r, fa, fb)), f"{name} + other index confirms"))
        print(stat(sim(x, confirmed(x, D, r, fa, fb, trend=False)), f"{name} confirm, no trend filter"))
