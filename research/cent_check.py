"""MIDAS on the Exness cent account: MT5 backtests on the c-symbols (MT5_Cent, tools/opt_queue.py --cent),
2022-01 .. 2026-12, 1000 USC (= $10) per bot, live configs, risk 2/3/4% (US30 1/1.5/2%).

  1. per bot: final USC, max DD, trades, avg R, PF for each risk level
  2. edge check: the same bot on the standard symbol (x15 journals, $5,000) over the same dates - avg R and PF
  3. shared 1000 USC account (five bots) replayed from the cent trades, Monte Carlo 300 runs (bust = -50%)

  python research/cent_check.py   -> research/cent_check_out.txt
"""
import os, sys, csv, glob, random, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini100 as M
import min_capital as MC

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BOTS = ["XAU", "US30", "USTEC", "BTC", "ETH"]
OUT = []


def say(*a):
    s = " ".join(str(x) for x in a); print(s); OUT.append(s)


def stats(rs):
    gp = sum(x for x in rs if x > 0); gl = -sum(x for x in rs if x < 0)
    return len(rs), (sum(rs) / len(rs) if rs else 0.0), (gp / gl if gl else 99.0)


def load_pass(f, bot):
    rows = list(csv.DictReader(open(f, encoding="utf8", errors="replace")))
    ev, bal = [], [1000.0]
    for r in rows:
        pr, pm, lot = float(r["pnl_r"]), float(r["pnl_money"]), float(r["lot"])
        bal.append(float(r["balance_after"]))
        if abs(pr) >= 0.05 and lot > 0:
            ev.append((dt.datetime.fromisoformat(r["open_utc"]), dt.datetime.fromisoformat(r["close_utc"]), bot, pr, abs(pm / pr) / lot))
    pk, dd = 1000.0, 0.0
    for b in bal:
        pk = max(pk, b); dd = max(dd, 1 - b / pk)
    return rows, sorted(ev), bal[-1], 100 * dd


if __name__ == "__main__":
    say("1+2. per bot, cent MT5 (1000 USC) vs standard symbol (x15 journals), 2022-01..2026-12")
    picks = {}
    for bot in BOTS:
        std = [float(r["pnl_r"]) for r in csv.DictReader(open(os.path.join(ROOT, "backtests", M.BOTS[bot] + "_journal.csv")))
               if "2022-01-01" <= r["open_utc"] <= "2026-12-13"]
        n, a, pf = stats(std)
        say(f"  {bot:<6} standard: n {n:>4} avgR {a:+.3f} PF {pf:.2f}")
        for f in sorted(glob.glob(os.path.join(ROOT, "backtests", f"cent_{bot}", "pass_*.csv"))):
            prm = dict(l.strip().split("=", 1) for l in open(f[:-4] + ".params") if "=" in l)
            rows, ev, fin, dd = load_pass(f, bot)
            n, a, pf = stats([float(r["pnl_r"]) for r in rows])
            risk = float(prm["InpBaseRiskPct"])
            say(f"         cent {risk:>3}%: n {n:>4} avgR {a:+.3f} PF {pf:.2f}  final {fin:>12,.0f} USC  DD {dd:>4.0f}%")
            if (bot == "US30" and abs(risk - 1.5) < 0.01) or (bot != "US30" and abs(risk - 3.0) < 0.01):
                picks[bot] = ev
    ev = sorted(e for v in picks.values() for e in v)
    if not ev:
        sys.exit()
    say("\n3. shared 1000 USC account, five bots, replayed from the cent MT5 trades (bust = -50%)")
    for label, keep in (("five bots", set(BOTS)), ("four bots, no US30", set(BOTS) - {"US30"})):
      say(f" {label}")
      evk = [e for e in ev if e[2] in keep]
      by = {}
      for e in evk:
        by.setdefault(e[2], []).append(e[3])
      for risk in (2.0, 3.0, 4.0):
        h = MC.sim(evk, 1000.0, risk)
        rnd = random.Random(int(risk * 10))
        res = [MC.sim([(o, c, b, rnd.choice(by[b]), pl) for o, c, b, pr, pl in evk], 1000.0, risk) for _ in range(300)]
        q = lambda xs, f: sorted(xs)[int(f * (len(xs) - 1))]
        say(f"  {risk}% (US30 {risk / 2}%): real path x10 at {h['x10']:.1f} months, DD {h['mdd']:.0f}%, skipped {100 * h['skip']:.0f}%"
            f" | MC bust {100 * sum(r['bust'] for r in res) / 300:.0f}%  x10<=12m {100 * sum(r['x10'] <= 12 for r in res) / 300:.0f}%"
            f"  x10<=24m {100 * sum(r['x10'] <= 24 for r in res) / 300:.0f}%  DD p50/p90 {q([r['mdd'] for r in res], .5):.0f}/{q([r['mdd'] for r in res], .9):.0f}%")
    open(os.path.join(ROOT, "research", "cent_check_out.txt"), "w", encoding="utf8").write("\n".join(OUT) + "\n")
