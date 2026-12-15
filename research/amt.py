"""AMT / order-flow proxy test of Fabio Valentino's two models (see research/ORDERFLOW_FABIO.md, pre-registered 15/12/2026).

Data: Exness M1 bars with tick volume, dumped from the strategy tester by tools/MIDAS_DumpM1.mq5 to
Common\\Files\\MIDAS\\m1\\<SYM>_M1.csv  (time UTC epoch, o, h, l, c, tick_volume, spread_points). Prices are bid.

  python research/amt.py USTEC              -> train results (2022-01-01 .. 2025-06-30) + placebo
  python research/amt.py USTEC --holdout    -> hold-out (2025-07-01 .. 2026-12-12): run ONCE, after train is judged
"""
import bisect, calendar, datetime as dt, os, random, statistics, sys
from zoneinfo import ZoneInfo

M1DIR = os.path.join(os.environ.get("APPDATA", ""), "MetaQuotes", "Terminal", "Common", "Files", "MIDAS", "m1")
NY = ZoneInfo("America/New_York")
TRAIN = ("2022-01-01", "2025-06-30")
HOLD = ("2025-07-01", "2026-12-12")

# pre-registered parameters (do not tune on hold-out)
BIN_FRAC = 0.0002          # profile bin = 0.02% of price
VA_PCT = 0.70
LEG_ATR5 = 3.0             # impulse leg >= 3 x ATR14(M5)
LVN_ZONE = (0.25, 0.75)    # LVN searched in the middle of the leg
WIN = 10                   # trigger must come within 10 M1 bars of the LVN touch
VOL_MULT = 2.0             # trigger bar tick volume >= 2 x median of previous 30 bars
CLOSE_FRAC = 0.4           # trigger closes in the top (long) / bottom (short) 40% of its range
SL_ATR1 = 0.25             # stop buffer beyond the pullback extreme, x ATR14(M1)
MAX_R_LEG = 0.5            # skip if the stop is wider than half the leg
MAX_SPR_R = 0.15           # skip if spread > 15% of R
BE_R = 1.0
FALLBACK_TP_R = 3.0
MAX_TRADES_DAY, MAX_LOSSES_DAY = 4, 4


def load(sym):
    T, O, H, L, C, V, S = [], [], [], [], [], [], []
    with open(os.path.join(M1DIR, sym + "_M1.csv")) as f:
        point = float(f.readline().split(",")[1])
        for ln in f:
            p = ln.split(",")
            T.append(int(p[0])); O.append(float(p[1])); H.append(float(p[2])); L.append(float(p[3])); C.append(float(p[4]))
            V.append(int(p[5])); S.append(int(p[6]) * point)
    return T, O, H, L, C, V, S


def et_minutes(T):
    """ET calendar date and minute-of-day for every bar (DST-aware, offset cached per UTC hour)."""
    cache, D, M = {}, [], []
    for t in T:
        hk = t // 3600
        off = cache.get(hk)
        if off is None:
            off = cache[hk] = int(dt.datetime.fromtimestamp(hk * 3600, NY).utcoffset().total_seconds())
        lt = t + off
        D.append(lt // 86400); M.append((lt % 86400) // 60)
    return D, M


def atr_series(H, L, C, n=14):
    out, a = [], None
    for i in range(len(H)):
        tr = H[i] - L[i] if i == 0 else max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1]))
        a = tr if a is None else a + (tr - a) / n
        out.append(a)
    return out


def m5_atr(T, H, L, C):
    """ATR14 of M5 bars built from M1, mapped back to each M1 bar (value of the last completed M5 bar)."""
    out, a, cur, pc = [], None, None, None
    for i in range(len(T)):
        k = T[i] // 300
        if cur is None or cur[0] != k:
            if cur is not None:
                tr = cur[1] - cur[2] if pc is None else max(cur[1] - cur[2], abs(cur[1] - pc), abs(cur[2] - pc))
                pc = cur[3]; a = tr if a is None else a + (tr - a) / 14
            cur = [k, H[i], L[i], C[i]]
        else:
            cur[1] = max(cur[1], H[i]); cur[2] = min(cur[2], L[i]); cur[3] = C[i]
        out.append(a)
    return out


def profile(H, L, V, i0, i1, bs):
    prof = {}
    for i in range(i0, i1 + 1):
        lo, hi = int(L[i] // bs), int(H[i] // bs)
        w = V[i] / (hi - lo + 1)
        for b in range(lo, hi + 1):
            prof[b] = prof.get(b, 0.0) + w
    return prof


def value_area(prof, bs):
    poc = max(prof, key=lambda b: (prof[b], -b))
    tot, acc, lo, hi = sum(prof.values()), prof[poc], poc, poc
    while acc < VA_PCT * tot:
        up, dn = prof.get(hi + 1, 0.0), prof.get(lo - 1, 0.0)
        if up == 0 and dn == 0:
            break
        if up >= dn: hi += 1; acc += up
        else: lo -= 1; acc += dn
    return (poc + 0.5) * bs, (hi + 1) * bs, lo * bs          # POC price, VAH, VAL


def lvn(H, L, V, i0, i1, a, b, bs):
    """Lowest-volume price bin inside the middle of leg a->b (a = leg start, b = leg end; works both directions)."""
    prof = profile(H, L, V, i0, i1, bs)
    z0, z1 = sorted((a + LVN_ZONE[0] * (b - a), a + LVN_ZONE[1] * (b - a)))
    cands = [k for k in prof if z0 <= (k + 0.5) * bs <= z1]
    if not cands:
        return None
    k = min(cands, key=lambda k: (prof[k], abs((k + 0.5) * bs - (a + b) / 2)))
    return (k + 0.5) * bs


def sim(X, i, side, sl, tp, flat_idx):
    """Enter at open of bar i. Returns (R, exit_index). Same-bar SL and TP counts as SL. BE at +1R from the next bar."""
    T, O, H, L, C, V, S = X
    if side > 0:
        e = O[i] + S[i]; R0 = e - sl
    else:
        e = O[i]; R0 = sl - e
    if R0 <= 0:
        return None, i
    stop, be = sl, False
    for j in range(i, flat_idx + 1):
        if side > 0:
            if L[j] <= stop: return (stop - e) / R0, j
            if H[j] >= tp: return (tp - e) / R0, j
            if not be and H[j] >= e + BE_R * R0: stop, be = max(stop, e), True
        else:
            if H[j] + S[j] >= stop: return (e - stop) / R0, j
            if L[j] + S[j] <= tp: return (e - tp) / R0, j
            if not be and L[j] + S[j] <= e - BE_R * R0: stop, be = min(stop, e), True
    j = flat_idx
    return ((C[j] - e) if side > 0 else (e - C[j] - S[j])) / R0, j


def run(X, D, M, A1, A5, frm, to, model, rng=None):
    """model 1 = trend (NY), model 2 = reversion (London). rng set -> placebo trigger (random bar in the window)."""
    T, O, H, L, C, V, S = X
    d0 = calendar.timegm(dt.date.fromisoformat(frm).timetuple()) // 86400
    d1 = calendar.timegm(dt.date.fromisoformat(to).timetuple()) // 86400
    # RTH bar ranges per ET day
    rth, days = {}, []
    for i in range(len(T)):
        if 570 <= M[i] < 960:
            r = rth.get(D[i])
            if r is None: rth[D[i]] = [i, i]; days.append(D[i])
            else: r[1] = i
    pocs = {}                                                   # day -> (POC, VAH, VAL, bs)
    trades = []
    win = (575, 900, 955) if model == 1 else (180, 510, 565)   # entry from, entry until, flat (ET minutes)
    day_first = {}
    for i in range(len(T)):
        day_first.setdefault(D[i], i)
    alldays = sorted(day_first)
    for di, d in enumerate(alldays):
        if not (d0 <= d <= d1):
            continue
        prev = [x for x in days if x < d]
        if not prev:
            continue
        pd = prev[-1]
        if pd not in pocs:
            a, b = rth[pd]
            bs = max(1e-9, BIN_FRAC * C[b])
            pocs[pd] = value_area(profile(H, L, V, a, b, bs), bs) + (bs,)
        POC, VAH, VAL, bs = pocs[pd]
        hist = []
        for x in prev[-10:]:
            if x not in pocs:
                a, b = rth[x]; bsx = max(1e-9, BIN_FRAC * C[b])
                pocs[x] = value_area(profile(H, L, V, a, b, bsx), bsx) + (bsx,)
            hist.append(pocs[x][0])
        # bars of this ET day inside the session window
        i0 = day_first[d]
        i1 = (day_first[alldays[di + 1]] - 1) if di + 1 < len(alldays) else len(T) - 1
        idx = [i for i in range(i0, i1 + 1) if win[0] <= M[i] <= win[2]]
        if len(idx) < 30:
            continue
        flat_idx = max(i for i in idx if M[i] <= win[2])
        busy, ntr, nloss = -1, 0, 0
        st = {+1: {"ph": 0}, -1: {"ph": 0}}
        for j in idx:
            if j <= busy or ntr >= MAX_TRADES_DAY or nloss >= MAX_LOSSES_DAY:
                continue
            m5close = (T[j] // 60) % 5 == 4
            for side in (+1, -1):
                s = st[side]
                out = (C[j] > VAH) if side > 0 else (C[j] < VAL)          # beyond value in this side's trend direction
                inside = (C[j] <= VAH) if side > 0 else (C[j] >= VAL)
                if model == 1:
                    if m5close and s["ph"] == 0 and out:
                        k0 = max(i0 - 0, j - 59)
                        ext = min(range(k0, j + 1), key=lambda k: L[k]) if side > 0 else max(range(k0, j + 1), key=lambda k: H[k])
                        s.update(ph=1, a=(L[ext] if side > 0 else H[ext]), ai=ext, b=(H[j] if side > 0 else L[j]), bi=j, lv=None, tch=None, done=False)
                        for k in range(ext, j + 1):
                            if (side > 0 and H[k] > s["b"]) or (side < 0 and L[k] < s["b"]): s["b"], s["bi"] = (H[k] if side > 0 else L[k]), k
                        continue
                    if s["ph"] == 1 and m5close and inside:
                        s["ph"] = 0; continue
                else:   # model 2: break out of value AGAINST this side, then back inside -> leg from extreme X back to H
                    brk = (C[j] < VAL) if side > 0 else (C[j] > VAH)
                    back = (C[j] >= VAL) if side > 0 else (C[j] <= VAH)
                    if s["ph"] == 0 and m5close and brk:
                        s.update(ph=-1, a=(L[j] if side > 0 else H[j]), ai=j); continue
                    if s["ph"] == -1:
                        if (side > 0 and L[j] < s["a"]) or (side < 0 and H[j] > s["a"]): s["a"], s["ai"] = (L[j] if side > 0 else H[j]), j
                        if m5close and back:
                            s.update(ph=1, b=(H[j] if side > 0 else L[j]), bi=j, lv=None, tch=None, done=False)
                        continue
                if s["ph"] != 1:
                    continue
                # leg extension resets the pullback
                if (side > 0 and H[j] > s["b"]) or (side < 0 and L[j] < s["b"]):
                    s.update(b=(H[j] if side > 0 else L[j]), bi=j, lv=None, tch=None, done=False)
                    continue
                if (side > 0 and L[j] <= s["a"]) or (side < 0 and H[j] >= s["a"]):
                    s["ph"] = 0; continue                                   # leg start broken: invalid
                if s["done"]:
                    continue
                leg = abs(s["b"] - s["a"])
                if A5[j] is None or leg < LEG_ATR5 * A5[j]:
                    continue
                if s["lv"] is None:
                    if (side > 0 and L[j] > s["b"] - LVN_ZONE[0] * leg) or (side < 0 and H[j] < s["b"] + LVN_ZONE[0] * leg):
                        continue                                            # no pullback yet
                    s["lv"] = lvn(H, L, V, min(s["ai"], s["bi"]), max(s["ai"], s["bi"]), s["a"], s["b"], bs)
                    if s["lv"] is None: s["done"] = True; continue
                if s["tch"] is None:
                    if (side > 0 and L[j] <= s["lv"] + bs / 2) or (side < 0 and H[j] >= s["lv"] - bs / 2):
                        s["tch"], s["ext"] = j, (L[j] if side > 0 else H[j])
                        s["pk"] = j + rng.randrange(WIN) if rng else None
                    else:
                        continue
                s["ext"] = min(s["ext"], L[j]) if side > 0 else max(s["ext"], H[j])
                if j - s["tch"] >= WIN:
                    s["done"] = True; continue
                rngv = H[j] - L[j]
                if rng:
                    trig = (j == s["pk"])
                else:
                    med = statistics.median(V[j - 30:j]) if j >= 30 else None
                    trig = (med and V[j] >= VOL_MULT * med and rngv > 0 and
                            ((side > 0 and C[j] > O[j] and (C[j] - L[j]) >= (1 - CLOSE_FRAC) * rngv) or
                             (side < 0 and C[j] < O[j] and (H[j] - C[j]) >= (1 - CLOSE_FRAC) * rngv)))
                if not trig:
                    continue
                s["done"] = True
                e_i = j + 1
                if e_i > flat_idx or M[e_i] > win[1] or M[e_i] < win[0]:
                    continue
                sl = s["ext"] - SL_ATR1 * A1[j] if side > 0 else s["ext"] + SL_ATR1 * A1[j]
                ent = O[e_i] + S[e_i] if side > 0 else O[e_i]
                R = (ent - sl) * side
                if R <= 0 or R > MAX_R_LEG * leg or S[e_i] > MAX_SPR_R * R:
                    continue
                if model == 1:
                    ahead = [p for p in hist if (p - ent) * side >= R]
                    tp = (min(ahead, key=lambda p: abs(p - ent)) if ahead else ent + side * FALLBACK_TP_R * R)
                else:
                    tp = POC
                    if (tp - ent) * side < R:
                        continue
                r, x = sim(X, e_i, side, sl, tp, flat_idx)
                if r is None:
                    continue
                trades.append((d, side, r))
                ntr += 1; nloss += r < -0.05; busy = x
                for sd in (+1, -1):                                         # one position at a time
                    if st[sd].get("ph") == 1: st[sd]["done"] = True
                break
    return trades


def stats(tr):
    if not tr:
        return {"n": 0}
    r = [x[2] for x in tr]
    gw, gl = sum(x for x in r if x > 0), -sum(x for x in r if x < 0)
    eq = pk = dd = 0.0
    for x in r:
        eq += x; pk = max(pk, eq); dd = max(dd, pk - eq)
    return {"n": len(r), "avgR": round(sum(r) / len(r), 3), "totR": round(sum(r), 1), "PF": round(gw / gl, 2) if gl else None,
            "win%": round(100 * sum(1 for x in r if x > 0.05) / len(r)), "maxDD_R": round(dd, 1),
            "long_avg": round(statistics.mean([x[2] for x in tr if x[1] > 0]), 3) if any(x[1] > 0 for x in tr) else None,
            "short_avg": round(statistics.mean([x[2] for x in tr if x[1] < 0]), 3) if any(x[1] < 0 for x in tr) else None}


def by_year(tr):
    ys = {}
    for d, s, r in tr:
        ys.setdefault(dt.date.fromtimestamp(d * 86400).year, []).append(r)
    return {y: (len(v), round(sum(v) / len(v), 3)) for y, v in sorted(ys.items())}


_W = {}


def _winit(sym, frm, to):
    X = load(sym)
    D, M = et_minutes(X[0])
    _W.update(X=X, D=D, M=M, A1=atr_series(X[2], X[3], X[4]), A5=m5_atr(X[0], X[2], X[3], X[4]), frm=frm, to=to)


def _placebo(args):
    model, k = args   # one placebo run per task; seed 7000+k keeps every run reproducible whatever the core count
    w = _W
    return stats(run(w["X"], w["D"], w["M"], w["A1"], w["A5"], w["frm"], w["to"], model,
                     random.Random(7000 + k))).get("avgR", 0)


def placebo_parallel(sym, frm, to, model, n):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 4),
                             initializer=_winit, initargs=(sym, frm, to)) as ex:
        return sorted(ex.map(_placebo, [(model, k) for k in range(n)], chunksize=4))


if __name__ == "__main__":
    sym = sys.argv[1]
    hold = "--holdout" in sys.argv
    nplace = 0 if hold else int(next((a.split("=")[1] for a in sys.argv if a.startswith("--placebo=")), "200"))
    X = load(sym)
    D, M = et_minutes(X[0])
    A1, A5 = atr_series(X[2], X[3], X[4]), m5_atr(X[0], X[2], X[3], X[4])
    frm, to = HOLD if hold else TRAIN
    print(sym, "HOLD-OUT" if hold else "TRAIN", frm, to, "bars", len(X[0]))
    for model in (1, 2):
        tr = run(X, D, M, A1, A5, frm, to, model)
        s = stats(tr)
        print(f"model {model}", s, by_year(tr))
        if nplace and s["n"]:
            pl = placebo_parallel(sym, frm, to, model, nplace)
            p95 = pl[int(0.95 * len(pl)) - 1]
            print(f"  placebo avgR median {pl[len(pl)//2]:.3f}  p95 {p95:.3f}  real {s['avgR']:.3f}  "
                  f"-> {'BEATS' if s['avgR'] > p95 else 'does not beat'} p95")
