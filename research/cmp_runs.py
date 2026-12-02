"""Compare backtest journals: trades, R/trade, t, PF(R), DD in R, per year."""
import csv, collections, math, sys, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backtests")
for n in sys.argv[1:]:
    p = os.path.join(ROOT, n + "_journal.csv")
    if not os.path.exists(p): print(f"{n:24} (missing)"); continue
    r = list(csv.DictReader(open(p, encoding="utf-8")))
    v = [float(x["pnl_r"]) for x in r]; k = len(v)
    if not k: print(f"{n:24} 0 trades"); continue
    m = sum(v) / k; sd = math.sqrt(sum((a - m) ** 2 for a in v) / max(1, k - 1)) or 1
    gp = sum(a for a in v if a > 0); gl = -sum(a for a in v if a < 0)
    cum = pk = dd = 0
    for a in v: cum += a; pk = max(pk, cum); dd = max(dd, pk - cum)
    y = collections.defaultdict(list)
    for x in r: y[x["close_utc"][:4]].append(float(x["pnl_r"]))
    print(f"{n:24} n={k:3d} exp={m:+.2f}R t={m / sd * math.sqrt(k):+.1f} PF={gp / gl if gl else 99:4.2f} sumR={cum:+6.1f} DD={dd:4.1f}R | "
          + " ".join(f"{a[2:]}:{sum(b) / len(b):+.2f}({len(b)})" for a, b in sorted(y.items())))
