"""Build the MT5 presets for the small real Exness Pro account (portable terminal C:\\MT5_Cent, MCP "mt5-cent").

Source = the exact tester .set files of the MT5 $200 runs (jobs mb200_*, research/mb200_check.py): same EA binary
(MIDAS_SMC_v45.ex5 for the six bots, MIDAS_Gold_SMC_v3.2.ex5 for v3.2) and the same inputs. Optimisation ranges are
dropped (value before "||" kept). Changed on top:
  - risk: chosen setup "Kelly cap 4% + v3.2 2%" (research/FINDINGS.md top section); InpMaxRiskPct = base (no scale-up)
  - magic 5900xx, comment MIDAS_pro
  - shared open-risk cap 30% across magics 590000-590999 (as in the shared-account replay); per-bot cap was 100% in the tester
The balance tiers (risk x0.85 from $10k ... x0.375 from $100k) are NOT in the EA: lower InpBaseRiskPct by hand at each step.

  python tools/make_pro_presets.py   -> presets/pro/*.set (UTF-16, MT5 format) + copies in C:\\MT5_Cent\\MQL5\\Presets
"""
import os, shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TESTER = r"C:\Users\MyPC\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Profiles\Tester"
OUT = os.path.join(ROOT, "presets", "pro")
TERM_PRESETS = r"C:\MT5_Cent\MQL5\Presets"

KELLY = {"XAU": 5.01, "US30": 2.0, "DE30": 3.77, "USTEC": 3.28, "BTC": 4.83, "ETH": 5.1}
TOP = max(KELLY.values())
BOTS = [  # name, chart symbol, EA, magic, risk %
    ("XAU", "XAUUSD", "MIDAS_SMC_v45.ex5", 590001),
    ("US30", "US30", "MIDAS_SMC_v45.ex5", 590021),
    ("DE30", "DE30", "MIDAS_SMC_v45.ex5", 590023),
    ("USTEC", "USTEC", "MIDAS_SMC_v45.ex5", 590024),
    ("BTC", "BTCUSD", "MIDAS_SMC_v45.ex5", 590026),
    ("ETH", "ETHUSD", "MIDAS_SMC_v45.ex5", 590027),
    ("V32", "XAUUSD", "MIDAS_Gold_SMC_v3.2.ex5", 590032),
]


def risk(b):
    return 2.0 if b == "V32" else round(KELLY[b] * 4 / TOP, 2)


def build(b, sym, ex5, magic):
    src = open(os.path.join(TESTER, f"mb200_{b}.set"), encoding="utf-16").read().splitlines()
    over = {"InpMagic": str(magic), "InpComment": "MIDAS_pro_v32" if b == "V32" else "MIDAS_pro",
            "InpBaseRiskPct": f"{risk(b):.2f}", "InpMaxRiskPct": f"{risk(b):.2f}"}
    if b != "V32":
        over.update(InpUseRiskMgr="true", InpRiskMagicLo="590000", InpRiskMagicHi="590999", InpMaxOpenRiskPct="30.0")
    seen, lines = set(), []
    for l in src:
        if not l.strip() or l.startswith(";"):
            continue
        k, v = l.split("=", 1)
        v = v.split("||", 1)[0]
        if k in over:
            v = over[k]; seen.add(k)
        lines.append(f"{k}={v}")
    missing = set(over) - seen
    assert not missing, (b, missing)
    head = (f"; MIDAS Pro preset - {b} on {sym} M5 - EA {ex5} - risk {risk(b):.2f}%, magic {magic}"
            f" - from tester set mb200_{b} (Kelly cap 4% + v3.2 2%)")
    return "\r\n".join([head] + lines) + "\r\n"


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for b, sym, ex5, magic in BOTS:
        fn = os.path.join(OUT, f"MIDAS_pro_{b}.set")
        open(fn, "w", encoding="utf-16", newline="").write(build(b, sym, ex5, magic))
        print(f"{b:6s} {sym:7s} {ex5:26s} magic {magic} risk {risk(b):.2f}%  -> {os.path.relpath(fn, ROOT)}")
    if os.path.isdir(TERM_PRESETS):
        for f in os.listdir(OUT):
            if f.endswith(".set"):
                shutil.copy2(os.path.join(OUT, f), TERM_PRESETS)
        print("copied to", TERM_PRESETS)
