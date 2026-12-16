"""MIDAS analyst panel: several agents score every bot trade at its entry, a combiner sizes the trade, walk-forward.

Agents (each sees only data published before the entry day; direction-aware: features are signed by the trade side):
  price   momentum 5/20/60/120 days (vol-normalised), distance from the 200-day average in ATR, |20-day trend|
  vol     ATR percentile over a year, ATR14/ATR60, yesterday's range / ATR
  cross   related markets: gold <- silver, EURUSD (USD inverse), oil; indices <- the other indices, VIX;
          crypto <- BTC/ETH, USTEC; all 20-day momentum signed by the trade side
  macro   the 13 FRED features of phases.py (release-lagged), signed by the trade side (reference only)
  bot     the bot's own recent form: mean R of its last 10 and 30 closed trades, trades in the last 30 days

Combiner: ridge regression of the trade's R (clipped to [-3, 5]) on an agent's features + one intercept per bot,
refit each year on all trades closed before that year. Policy in the test year, from the training terciles of the score:
  top third x1.5 risk, middle x1.0, bottom x0.5        ("size")
  bottom third skipped, rest x1.0                      ("skip")
Significance: 500 permutations shuffling the scores inside each test year (same multipliers, random trades).

  python research/agents.py      -> research/agents_out.txt
"""
import os, sys, math, random, datetime as dt, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phases as P
import mini100

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = []
CROSS = {"XAU": ["XAGUSD", "EURUSD", "USOIL"], "US30": ["USTEC", "DE30"], "DE30": ["US30", "USTEC"],
         "USTEC": ["US30", "DE30"], "BTC": ["ETHUSD", "USTEC"], "ETH": ["BTCUSD", "USTEC"]}


def say(*a):
    s = " ".join(str(x) for x in a); print(s); OUT.append(s)


class Px:
    """Per-symbol daily table; row(d) = stats from bars strictly before d."""
    def __init__(self, sym, bars=None):
        b = bars if bars is not None else P.load_d1(sym)      # [(date, high, low, close)]
        self.d = [x[0] for x in b]
        c = np.array([x[3] for x in b]); h = np.array([x[1] for x in b]); l = np.array([x[2] for x in b])
        pc = np.concatenate([[c[0]], c[:-1]])
        tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
        self.c, self.tr, self.lr = c, tr, np.diff(np.log(c), prepend=np.log(c[0]))
        self.idx = {d: i for i, d in enumerate(self.d)}

    def at(self, d):
        for k in range(1, 8):
            i = self.idx.get(d - dt.timedelta(days=k))
            if i is not None and i >= 250:
                return i
        return None

    def mom(self, i, n):
        sd = self.lr[i - 59:i + 1].std() or 1e-9
        return math.log(self.c[i] / self.c[i - n]) / (sd * math.sqrt(n))

    def row(self, i):
        c, tr = self.c, self.tr
        a14, a60 = tr[i - 13:i + 1].mean(), tr[i - 59:i + 1].mean()
        hist = [tr[k - 13:k + 1].mean() / c[k] for k in range(max(14, i - 250), i)]
        return dict(m5=self.mom(i, 5), m20=self.mom(i, 20), m60=self.mom(i, 60), m120=self.mom(i, 120),
                    sma200=(c[i] - c[i - 199:i + 1].mean()) / a14,
                    atr_pct=sum(x < a14 / c[i] for x in hist) / len(hist), atr_ratio=a14 / a60, lastrange=tr[i] / a14)


SYMS = ("XAUUSD", "US30", "DE30", "USTEC", "BTCUSD", "ETHUSD", "XAGUSD", "EURUSD", "USOIL")


def features(t, px, vix, hist, mfeat=None):
    """Agent features of trade t (dict with o, bot, sym, dir) from data before its entry day; None if data is short.
    hist: [(close_time, r)] of the same bot. mfeat: macro feature function, or None to skip the macro agent."""
    d, sgn = t["o"].date(), (1 if t["dir"] == "L" else -1)
    p = px[t["sym"]]; i = p.at(d)
    if i is None:
        return None
    r = p.row(i)
    F = {}
    F["price"] = [sgn * r["m5"], sgn * r["m20"], sgn * r["m60"], sgn * r["m120"], sgn * r["sma200"], abs(r["m20"])]
    F["vol"] = [r["atr_pct"], r["atr_ratio"], r["lastrange"]]
    cr = []
    for s in CROSS[t["bot"]]:            # EURUSD up = USD down = gold-supportive: same sign as a gold long
        j = px[s].at(d)
        cr.append(sgn * px[s].mom(j, 20) if j is not None else 0.0)
    v0 = P.asof(vix, d) or 20.0
    F["cross"] = [float(np.mean(cr)), cr[0], v0, sgn * (v0 - (P.asof(vix, d - dt.timedelta(days=28)) or 20.0))]
    if mfeat is not None:
        m = mfeat(d)
        if m is None:
            return None
        F["macro"] = [sgn * x for x in m]
    past = [x for c_, x in hist if c_ < t["o"]]
    F["bot"] = [float(np.mean(past[-10:])) if past else 0.0, float(np.mean(past[-30:])) if past else 0.0,
                sum(1 for c_, _ in hist if t["o"] - dt.timedelta(days=30) <= c_ < t["o"])]
    return F


def build():
    T = P.load_trades()
    px = {s: Px(s) for s in SYMS}
    names, mfeat = P.macro_features()
    vix = P.fred("VIXCLS", 2)
    hist = collections.defaultdict(list)      # bot -> [(close_time, r)]
    for t in T:
        hist[t["bot"]].append((t["c"], t["r"]))
    rows = []
    for t in T:
        F = features(t, px, vix, hist[t["bot"]], mfeat)
        if F is not None:
            rows.append((t, F))
    return rows


BOTS = list(P.BOTS)


def design(rows, agents):
    X = []
    for t, F in rows:
        x = [v for a in agents for v in F[a]] + [1.0 if t["bot"] == b else 0.0 for b in BOTS]
        X.append(x)
    return np.array(X, float)


def ridge(X, y, nfeat, lam=50.0):
    A = X.T @ X + lam * np.diag([1.0] * nfeat + [0.01] * (X.shape[1] - nfeat))
    return np.linalg.solve(A, X.T @ y)


def walk(rows, agents):
    """-> list of (trade, score, lo, hi) for test years 2023-2026."""
    out = []
    nf = sum(len(rows[0][1][a]) for a in agents)
    for Y in (2023, 2024, 2025, 2026):
        tr = [x for x in rows if x[0]["c"].date() < dt.date(Y, 1, 1)]
        te = [x for x in rows if x[0]["o"].year == Y]
        Xtr, Xte = design(tr, agents), design(te, agents)
        mu, sd = Xtr[:, :nf].mean(0), Xtr[:, :nf].std(0) + 1e-9
        Xtr[:, :nf] = (Xtr[:, :nf] - mu) / sd; Xte[:, :nf] = (Xte[:, :nf] - mu) / sd
        y = np.clip([x[0]["r"] for x in tr], -3, 5)
        w = ridge(Xtr, y, nf)
        str_, ste = Xtr @ w, Xte @ w
        lo, hi = np.quantile(str_, 1 / 3), np.quantile(str_, 2 / 3)
        out += [(x[0], s, lo, hi) for x, s in zip(te, ste)]
    return out


def mult(policy, s, lo, hi):
    if policy == "size":
        return 1.5 if s > hi else 0.5 if s < lo else 1.0
    return 0.0 if s < lo else 1.0


def score(sc, policy):
    xs = sorted(((t["o"], mult(policy, s, lo, hi) * t["r"], mult(policy, s, lo, hi)) for t, s, lo, hi in sc))
    rs = [x[1] for x in xs]; risk = sum(x[2] for x in xs)
    return sum(rs), sum(rs) / risk, P.maxdd_r(rs), rs


def perm_p(sc, policy, real, n=500, seed=5):
    rnd = random.Random(seed); by = collections.defaultdict(list)
    for x in sc:
        by[x[0]["o"].year].append(x)
    better = 0
    for _ in range(n):
        tot = 0.0
        for y, xs in by.items():
            ss = [x[1] for x in xs]; rnd.shuffle(ss)
            tot += sum(mult(policy, s, x[2], x[3]) * x[0]["r"] for s, x in zip(ss, xs))
        better += tot >= real
    return better / n


if __name__ == "__main__":
    rows = build()
    say("trades with all features:", len(rows))
    base = [x[0] for x in rows if x[0]["o"].year >= 2023]
    rs = [t["r"] for t in sorted(base, key=lambda t: t["o"])]
    say(f"baseline 2023-2026: n {len(rs)}  sumR {sum(rs):.1f}  R per unit risk {np.mean(rs):.3f}  DD(R) {P.maxdd_r(rs)}")
    say("\nagent set                         policy  sumR   R/unit-risk  DD(R)  perm-p   ($100 @4%: final / peakDD)")
    panels = [["price"], ["vol"], ["cross"], ["macro"], ["bot"], ["price", "vol"], ["price", "vol", "cross"],
              ["price", "vol", "cross", "bot"], ["price", "vol", "cross", "macro", "bot"]]
    best = None
    for ag in panels:
        sc = walk(rows, ag)
        for pol in ("size", "skip"):
            s, per, dd, _ = score(sc, pol)
            p = perm_p(sc, pol, s)
            ev = sorted((t["o"], t["c"], t["bot"], t["r"] * m, t["per_lot"]) for t, sc_, lo, hi in sc
                        for m in [mult(pol, sc_, lo, hi)] if m > 0 and t["per_lot"])
            sim, _ = mini100.sim(ev, 4)
            say(f"  {'+'.join(ag):<32} {pol:<6} {s:>6.1f}  {per:>8.3f}   {dd:>6}  {p:>5.2f}    ${sim['final']:>9.0f} / {sim['peak_dd%']}%")
    ev = sorted((t["o"], t["c"], t["bot"], t["r"], t["per_lot"]) for t in base if t["per_lot"])
    sim, _ = mini100.sim(ev, 4)
    say(f"  {'baseline (all trades x1)':<32} {'-':<6} {sum(rs):>6.1f}  {np.mean(rs):>8.3f}   {P.maxdd_r(rs):>6}    -      ${sim['final']:>9.0f} / {sim['peak_dd%']}%")
    open(os.path.join(ROOT, "research", "agents_out.txt"), "w", encoding="utf8").write("\n".join(OUT) + "\n")
