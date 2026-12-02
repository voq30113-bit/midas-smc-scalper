"""Add-to-winners test: when the original trade first reaches +a R (bar close), open a second equal-risk position at that
price with its stop at the original entry (so its risk = a R of the original); both exit with the original's exit rule."""
import sys; sys.path.insert(0, ".")
import math, time
from duka import load_duka
import orb2
from engines2 import X, DEV_END
from engines3 import hourly_atr, sig_shock


def run(x, sig, a=1.0, exit_ny=None, max_bars=None):
    b = x.b; out, free = [], 0
    for s in sig:
        i, side, R = s[0], s[1], s[2]
        mb = max_bars if max_bars else 400
        if i < free or i + 1 >= x.n: continue
        sp = b[i][5]
        if R <= 0 or sp > 0.3 * R: continue
        j = i + 1; e = b[j][1] + (sp if side > 0 else 0); sl = e - side * R
        add = None; res = None; res2 = None
        while j < x.n and j <= i + mb:
            o, h, l, c = b[j][1:5]; ask = 0 if side > 0 else b[j][5]
            if exit_ny is not None and (x.ny[j] >= exit_ny or x.nyday[j] != x.nyday[i]):
                px = o + ask; res = side * (px - e); res2 = None if add is None else side * (px - add); break
            if add is not None and ((side > 0 and l <= e) or (side < 0 and h + ask >= e)) and res2 is None:
                res2 = side * (e - add)                                   # add-on stopped at the original entry
            if (side > 0 and l <= sl) or (side < 0 and h + ask >= sl):
                res = side * ((min(o, sl) if side > 0 else max(o + ask, sl)) - e); break
            if add is None and side * (c + ask - e) >= a * R:
                add = c + (sp if side > 0 else 0)
            j += 1
        if res is None:
            j = min(j, x.n - 1); px = b[j][4]; res = side * (px - e)
        if add is not None and res2 is None: res2 = side * ((b[min(j, x.n - 1)][4]) - add)
        cost = 0.02 * x.A[i]
        out.append((b[i][0], (res - cost) / R, None if add is None else (res2 - cost) / (a * R)))
        free = j + 1
    return out


def report(tr, label):
    base = [r for _, r, _ in tr]; adds = [q for _, _, q in tr if q is not None]
    comb = [r + (q if q is not None else 0) for _, r, q in tr]
    def s(v):
        n = len(v); m = sum(v) / n; sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)) or 1
        cum = pk = dd = 0
        for x in v: cum += x; pk = max(pk, cum); dd = max(dd, pk - cum)
        return f"n={n:4d} exp={m:+.3f} t={m / sd * math.sqrt(n):+.1f} sum={cum:+6.1f}R DD={dd:4.1f}R"
    y = {}
    for t, _, q in tr:
        if q is not None: y.setdefault(time.gmtime(t).tm_year, []).append(q)
    print(f"{label:30} base   {s(base)}\n{'':30} add-on {s(adds)} | " + " ".join(f"{k % 100}:{sum(v) / len(v):+.2f}" for k, v in sorted(y.items()))
          + f"\n{'':30} both   {s(comb)}")


if __name__ == "__main__":
    for sym in ("DE30", "USTEC"):
        x = X(orb2.load_duka(sym)); D = orb2.daily(x)
        S = orb2.filt(orb2.signals(x, 540, 60, 180, "eu", D=D), "tr", lambda v: v > 0)
        for a in (1.0, 2.0): report(run(x, S, a, exit_ny=955), f"{sym} OPEN, add at +{a}R")
    x = X(load_duka("BTCUSD")); H = hourly_atr(x)
    S = [(i, s, R) for i, s, R, _, _ in sig_shock(x, H, 2.0, True, 12)]
    S = [q for q in S if time.gmtime(x.b[q[0]][0]).tm_wday < 5 and not 20 <= (x.b[q[0]][0] % 86400) // 3600 < 24]
    for a in (1.0, 2.0): report(run(x, S, a, max_bars=144), f"BTC SHOCK filt, add at +{a}R")
