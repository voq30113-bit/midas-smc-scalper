"""Neighbourhood / stress test of the hourly-shock follow engine (engines3.sig_shock)."""
import sys
from duka import load_duka
from data import load
from engines2 import X
from engines3 import sim, hourly_atr, sig_shock, line

def run(x, H, k=2.0, hold=6, stop=1.5, side=0, sp=1.0):
    if sp != 1.0:
        for b in x.b: b[5] *= sp
    s = [q for q in sig_shock(x, H, k, True, hold, stop) if side == 0 or q[1] == side]
    tr = sim(x, s)
    if sp != 1.0:
        for b in x.b: b[5] /= sp
    return tr

if __name__ == "__main__":
    x = X(load_duka("BTCUSD")); H = hourly_atr(x)
    print("== BTC Dukascopy")
    for k in (1.5, 2.0, 2.5, 3.0): print(line(run(x, H, k=k), f"k {k}"))
    for hold in (3, 6, 12, 24): print(line(run(x, H, hold=hold), f"hold {hold}h"))
    for st in (1.0, 1.5, 2.0, 3.0): print(line(run(x, H, stop=st), f"stop {st} hourly ATR"))
    print(line(run(x, H, side=1), "long only")); print(line(run(x, H, side=-1), "short only"))
    print(line(run(x, H, sp=2.0), "spread x2")); print(line(run(x, H, sp=3.0), "spread x3"))
    for name, bars in (("BTC Exness", load("BTCUSD")), ("ETH Exness", load("ETHUSD")), ("XAU Dukascopy", load_duka("XAUUSD")),
                       ("USTEC Dukascopy", load_duka("USTEC")), ("USOIL Dukascopy", load_duka("USOIL")), ("XAG Dukascopy", load_duka("XAGUSD"))):
        y = X(bars); G = hourly_atr(y)
        print(line(run(y, G), name + " k2 6h"))
        sys.stdout.flush()
