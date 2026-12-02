"""Round 4: crude oil (USOIL), ideas at the daily scale. Dukascopy M5 2021 - 11/2026 with Exness hour-of-day spreads.
Session day = 18:00 NY -> 17:00 NY (the oil futures day). Choose on DEV (< 2024), read VAL once. Results in R, costs included.

  nr      Crabel narrow-range day (NR4 / NR7): next session, first M5 close beyond yesterday's high/low -> trade it, stop at the
          other side of yesterday's range, flat 16:55 NY
  mr      daily mean reversion: session close below the lowest close of the last N days -> long (above highest -> short),
          hold k days, stop 2 x mean daily range
  gap     Sunday 18:00 NY reopen vs Friday close: fade the weekend gap toward the Friday close
  fail    failed break of yesterday's high/low in the NY session (poke beyond, M5 close back inside) -> fade toward the middle
          of yesterday's range, stop beyond today's extreme
  trendpb trend pullback: price above the 20-day mean and the NY session dips to yesterday's close -> long (mirror for shorts),
          stop 1 x mean daily range, flat 16:55 NY
"""
import math, sys, time
from duka import load_duka
from engines2 import X, DEV_END
from engines3 import sim, line


def sessions(x):
    """per bar: session day id; per session: open/high/low/close, first and last bar index."""
    sd = [x.nyday[i] + (1 if x.ny[i] >= 18 * 60 else 0) for i in range(x.n)]
    S = {}
    for i in range(x.n):
        d = sd[i]; b = x.b[i]
        if d not in S: S[d] = {"o": b[1], "h": b[2], "l": b[3], "c": b[4], "i0": i, "i1": i}
        else:
            s = S[d]; s["h"] = max(s["h"], b[2]); s["l"] = min(s["l"], b[3]); s["c"] = b[4]; s["i1"] = i
    days = sorted(d for d in S if time.gmtime(d * 86400).tm_wday < 5 and S[d]["i1"] - S[d]["i0"] > 100)
    return sd, S, days


def mean_range(S, days, k, n=20):
    return sum(S[days[j]]["h"] - S[days[j]]["l"] for j in range(k - n, k)) / n


def sig_nr(x, sd, S, days, look=7, flat=16 * 60 + 55):
    out = []
    for k in range(max(look, 21), len(days)):
        y = S[days[k - 1]]; ry = y["h"] - y["l"]
        if ry >= min(S[days[j]]["h"] - S[days[j]]["l"] for j in range(k - look, k - 1)): continue
        t = S[days[k]]
        for i in range(t["i0"], t["i1"] + 1):
            if x.ny[i] >= flat - 30 and x.ny[i] < 18 * 60: break
            c = x.b[i][4]
            if c > y["h"] or c < y["l"]:
                s = 1 if c > y["h"] else -1
                left = sum(1 for j in range(i, t["i1"] + 1) if not (flat <= x.ny[j] < 18 * 60))
                out.append((i, s, (c - y["l"]) if s > 0 else (y["h"] - c), None, max(1, left))); break
    return out


def sig_mr(x, sd, S, days, N=3, hold=2, stop=2.0, trend=0):
    out = []
    for k in range(max(N, 101), len(days) - 1):
        t = S[days[k]]; c = t["c"]
        prev = [S[days[j]]["c"] for j in range(k - N, k)]
        s = 1 if c < min(prev) else (-1 if c > max(prev) else 0)
        if not s: continue
        if trend:
            sma = sum(S[days[j]]["c"] for j in range(k - trend, k)) / trend
            if (c - sma) * s < 0: continue                     # buy dips only above the mean, sell rips only below it
        out.append((t["i1"], s, stop * mean_range(S, days, k), None, hold * 276))
    return out


def sig_gap(x, sd, S, days, g=0.1, stop=1.0):
    out = []
    for k in range(21, len(days)):
        a, b = days[k - 1], days[k]
        if time.gmtime(a * 86400).tm_wday != 4 or time.gmtime(b * 86400).tm_wday != 0: continue
        fc = S[a]["c"]; i = S[b]["i0"] + 1; gap = x.b[i][4] - fc; mr = mean_range(S, days, k)
        if abs(gap) > g * mr:
            out.append((i, -1 if gap > 0 else 1, stop * abs(gap), fc, 12 * 20))
    return out


def sig_fail(x, sd, S, days, start=9 * 60, end=14 * 60, flat=16 * 60 + 55):
    out = []
    for k in range(21, len(days)):
        y, t = S[days[k - 1]], S[days[k]]; mid = (y["h"] + y["l"]) / 2
        hi = lo = None
        for i in range(t["i0"], t["i1"] + 1):
            b = x.b[i]; hi = b[2] if hi is None else max(hi, b[2]); lo = b[3] if lo is None else min(lo, b[3])
            m = x.ny[i]
            if not (start <= m < end): continue
            if hi > y["h"] and b[4] < y["h"] and b[4] > mid:
                out.append((i, -1, hi - b[4] + 0.05 * (y["h"] - y["l"]), mid, (flat - m) // 5)); break
            if lo < y["l"] and b[4] > y["l"] and b[4] < mid:
                out.append((i, 1, b[4] - lo + 0.05 * (y["h"] - y["l"]), mid, (flat - m) // 5)); break
    return out


def sig_trendpb(x, sd, S, days, n=20, start=9 * 60, end=14 * 60, flat=16 * 60 + 55):
    out = []
    for k in range(max(n, 21), len(days)):
        y, t = S[days[k - 1]], S[days[k]]
        sma = sum(S[days[j]]["c"] for j in range(k - n, k)) / n
        s = 1 if y["c"] > sma else -1
        R = mean_range(S, days, k)
        for i in range(t["i0"], t["i1"] + 1):
            m = x.ny[i]
            if not (start <= m < end): continue
            b = x.b[i]
            if (s > 0 and b[3] <= y["c"]) or (s < 0 and b[2] >= y["c"]):
                out.append((i, s, R, None, (flat - m) // 5)); break
    return out


if __name__ == "__main__":
    sym = sys.argv[1] if len(sys.argv) > 1 else "USOIL"
    x = X(load_duka(sym)); sd, S, days = sessions(x)
    print("=====", sym, len(days), "sessions")
    for lk in (4, 7): print(line(sim(x, sig_nr(x, sd, S, days, lk)), f"NR{lk} breakout"))
    for N in (2, 3, 5):
        for hold in (1, 3):
            print(line(sim(x, sig_mr(x, sd, S, days, N, hold)), f"MR {N}d extreme hold {hold}d"))
            print(line(sim(x, sig_mr(x, sd, S, days, N, hold, trend=100)), f"MR {N}d extreme hold {hold}d with 100d trend"))
    for g in (0.05, 0.15, 0.3): print(line(sim(x, sig_gap(x, sd, S, days, g)), f"weekend gap fade >{g} day range"))
    print(line(sim(x, sig_fail(x, sd, S, days)), "failed break of yesterday H/L 9-14 NY"))
    print(line(sim(x, sig_fail(x, sd, S, days, 3 * 60, 9 * 60)), "failed break of yesterday H/L 3-9 NY"))
    for n in (10, 20, 50): print(line(sim(x, sig_trendpb(x, sd, S, days, n)), f"trend pullback to yesterday close, {n}d mean"))
