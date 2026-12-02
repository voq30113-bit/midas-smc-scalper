"""Synthetic gold crosses from Dukascopy M1: XAUEUR = XAUUSD / EURUSD, XAUGBP = XAUUSD / GBPUSD (minute by minute).
Writes the MT5 bar-import CSV (date,time,o,h,l,c,tickvol,realvol,spread_points) for tools/MIDAS_DukaImport.mq5.
Spread = the Exness median spread of the real cross for that UTC hour (from the exported Exness bars).

    python duka_synth.py XAUEUR eurusd      ->  MQL5\\Files\\duka_xaueur.csv
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "research"))
from data import BARS, median

FILES = os.path.join(os.environ["APPDATA"], "MetaQuotes", "Terminal", "D0E8209F77C8CF37AD8BF550E51FF075", "MQL5", "Files")


def read(name):
    d = {}
    with open(os.path.join(FILES, name)) as f:
        for ln in f:
            p = ln.split(",")
            d[p[0] + "," + p[1]] = (float(p[2]), float(p[3]), float(p[4]), float(p[5]), p[6])
    return d


def exness_spread_points(sym):
    with open(os.path.join(BARS, sym + ".csv")) as f:
        point = float(f.readline().split(",")[1]); by = {}
        for ln in f:
            t, *_, s = ln.split(","); by.setdefault((int(t) % 86400) // 3600, []).append(int(s))
    return {h: int(median(v)) for h, v in by.items()}, point


if __name__ == "__main__":
    sym, fx = sys.argv[1], sys.argv[2]
    sp, point = exness_spread_points(sym)
    # Exness bar history stores a flat 2.3 spread for XAUEUR/XAUGBP; real ticks (Nov 2026) show ~0.31 / ~0.26.
    # --spread-json=<file> {"SYM": {"hour": spread_price}} overrides the bar-history spread with tick-measured medians.
    js = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--spread-json=")), None)
    if js:
        import json
        sp = {int(h): int(round(v / point)) for h, v in json.load(open(js))[sym].items()}
    digits = max(0, round(-__import__("math").log10(point)))
    xau, cur = read("duka_xau.csv"), read("duka_" + fx + ".csv")
    out, n = open(os.path.join(FILES, "duka_" + sym.lower() + ".csv"), "w"), 0
    fallback = int(median(list(sp.values())))
    keys = sorted(set(xau) & set(cur))
    # tick-measured spreads are from Nov 2026: scale them with the price level so 2021 (gold half as dear) is not over-charged
    ref = median([xau[k][3] / cur[k][3] for k in keys[-20000:]]) if js else None
    for k in keys:
        a, b = xau[k], cur[k]
        o, c = a[0] / b[0], a[3] / b[3]
        bm = (b[0] + b[3]) / 2                       # FX barely moves inside a minute next to gold: divide gold's extremes by its mid
        h, l = max(o, c, a[1] / bm), min(o, c, a[2] / bm)
        hr = int(k.split(",")[1][:2])
        spr = sp.get(hr, fallback)
        if ref: spr = max(1, int(round(spr * c / ref)))
        out.write(f"{k},{o:.{digits}f},{h:.{digits}f},{l:.{digits}f},{c:.{digits}f},{a[4]},0,{spr}\n"); n += 1
    out.close()
    print(sym, n, "bars, digits", digits, "median spread points", fallback)
