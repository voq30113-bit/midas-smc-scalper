"""Dukascopy M1 (2021 - 11/2026) resampled to M5, with Exness-like costs.
The Dukascopy files carry a fixed nominal spread, so the spread used here is the Exness median spread for that UTC hour
(from the exported Exness bars), never below the Dukascopy value. Cached as a pickle next to this file."""
import calendar, os, pickle
from data import load, median

FILES = os.path.join(os.environ.get("APPDATA", ""), "MetaQuotes", "Terminal", "D0E8209F77C8CF37AD8BF550E51FF075", "MQL5", "Files")
NAMES = {"USTEC": "ustec", "DE30": "de30", "XAUUSD": "xau", "XAGUSD": "xag", "USOIL": "usoil", "BTCUSD": "btc", "EURUSD": "eurusd", "GBPUSD": "gbpusd"}
POINT = {"USTEC": 0.01, "DE30": 0.1, "XAUUSD": 0.001, "XAGUSD": 0.001, "USOIL": 0.001, "BTCUSD": 0.1, "EURUSD": 0.00001, "GBPUSD": 0.00001}
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")


def exness_spread_by_hour(sym):
    by = {}
    for b in load(sym):
        by.setdefault((b[0] % 86400) // 3600, []).append(b[5])
    return {h: median(v) for h, v in by.items()}


def load_duka(sym):
    os.makedirs(CACHE, exist_ok=True)
    pk = os.path.join(CACHE, sym + "_duka_m5.pkl")
    if os.path.exists(pk):
        return pickle.load(open(pk, "rb"))
    sp = exness_spread_by_hour(sym)
    fallback = median(list(sp.values()))
    out, cur, days = [], None, {}
    with open(os.path.join(FILES, "duka_" + NAMES[sym] + ".csv")) as f:
        for ln in f:
            d, tm, o, h, l, c, _, _, s = ln.split(",")
            base = days.get(d)
            if base is None:
                base = days[d] = calendar.timegm((int(d[:4]), int(d[5:7]), int(d[8:10]), 0, 0, 0))
            t = base + int(tm[:2]) * 3600 + int(tm[3:5]) // 5 * 300
            o, h, l, c = float(o), float(h), float(l), float(c)
            if cur is None or cur[0] != t:
                hr = (t % 86400) // 3600
                cur = [t, o, h, l, c, max(sp.get(hr, fallback), int(s) * POINT[sym])]
                out.append(cur)
            else:
                cur[2] = max(cur[2], h); cur[3] = min(cur[3], l); cur[4] = c
    pickle.dump(out, open(pk, "wb"))
    return out


if __name__ == "__main__":
    import sys, time
    for s in sys.argv[1:] or NAMES:
        t0 = time.time(); b = load_duka(s)
        print(s, len(b), "bars", round(time.time() - t0), "s", "median spread", median([x[5] for x in b[-20000:]]))
