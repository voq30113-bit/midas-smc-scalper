"""MIDAS phases: split 2022-2026 into market phases, let a tuning agent pick per-phase rules for each live bot, and test
whether a macro agent (FRED data, release-lagged) can predict the coming phase.

Everything is walk-forward: for test year Y the agents only see years < Y (and macro values already published).

Phase of an asset on day d (known before d opens, from D1 closes up to d-1):
  trend  z = 20-day log return / (daily stdev over 60 days * sqrt(20))   UP z>0.75 | DOWN z<-0.75 | RANGE
  vol    ATR14/close vs its own past 250 days: HIGH above the 60th percentile, else LOW
Forward phase (target of the macro agent): the same trend rule on the 20 trading days after d (unknowable live).

Tuning agent, per bot and phase, chooses: all trades | longs only | shorts only | off.
  cautious: leaves 'all' only when the dropped side has n>=15 and t<-1.0 in training
  greedy:   whatever maximised training sum-R (n>=5)        -> shows how much is overfitting

Macro agent: multinomial ridge-logistic on lagged macro features -> forward trend phase of each bot's asset (refit monthly).
Baselines: 'persistence' (forward phase = current phase) and 'class prior'.

  python research/phases.py            -> writes research/phases_out.txt
"""
import csv, os, math, datetime as dt, json, collections, sys
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MAC = os.path.join(ROOT, "research", "cache", "macro")
sys.path.insert(0, os.path.join(ROOT, "research"))
import mini100

BOTS = {"XAU": ("x15_final_XAU", "XAUUSD"), "US30": ("x15_final_US30mom", "US30"), "DE30": ("x15_final_DE30", "DE30"),
        "USTEC": ("x15_final_USTEC", "USTEC"), "BTC": ("x15_final_BTC", "BTCUSD"), "ETH": ("x15_final_ETH", "ETHUSD")}
TRENDS = ("UP", "RANGE", "DOWN")
OUT = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s); OUT.append(s)


# ---------------------------------------------------------------- prices and phases
def load_d1(sym):
    rows = json.load(open(os.path.join(MAC, sym + "_D1.json")))
    out = []
    for r in rows:
        d = dt.date.fromisoformat(r["time"][:10])
        if sym not in ("BTCUSD", "ETHUSD") and d.weekday() >= 5:
            continue  # Sunday stub bars of FX/metal/index feeds
        out.append((d, r["high"], r["low"], r["close"]))
    return out


def phases(sym):
    """{date: (trend_now, vol_now, fwd_trend, ret20)} where *_now uses bars strictly before date."""
    b = load_d1(sym)
    c = np.array([x[3] for x in b]); lr = np.diff(np.log(c), prepend=np.log(c[0]))
    tr = np.array([max(b[i][1] - b[i][2], abs(b[i][1] - b[i - 1][3]), abs(b[i][2] - b[i - 1][3])) if i else b[i][1] - b[i][2]
                   for i in range(len(b))])
    out = {}
    for i in range(80, len(b)):
        j = i - 1                                           # last completed bar before day i
        sd = lr[j - 59:j + 1].std() or 1e-9
        z = (math.log(c[j] / c[j - 20])) / (sd * math.sqrt(20))
        trend = "UP" if z > 0.75 else "DOWN" if z < -0.75 else "RANGE"
        atrp = tr[j - 13:j + 1].mean() / c[j]
        hist = [tr[k - 13:k + 1].mean() / c[k] for k in range(max(14, j - 250), j)]
        vol = "HIGH" if sum(h < atrp for h in hist) / max(1, len(hist)) > 0.6 else "LOW"
        fwd = None
        if i + 20 < len(b):
            zf = math.log(c[i + 19] / c[i - 1]) / (sd * math.sqrt(20))
            fwd = "UP" if zf > 0.75 else "DOWN" if zf < -0.75 else "RANGE"
        out[b[i][0]] = (trend, vol, fwd, z)
    return out


def phase_on(ph, d):
    for k in range(6):                                       # weekend / holiday entries take the last trading day
        x = ph.get(d - dt.timedelta(days=k))
        if x:
            return x
    return None


# ---------------------------------------------------------------- trades
def load_trades():
    tr = []
    for bot, (f, sym) in BOTS.items():
        ph = phases(sym)
        for r in csv.DictReader(open(os.path.join(ROOT, "backtests", f + "_journal.csv"), encoding="utf8", errors="replace")):
            o = dt.datetime.fromisoformat(r["open_utc"]); c = dt.datetime.fromisoformat(r["close_utc"])
            p = phase_on(ph, o.date())
            if not p:
                continue
            pr, pm, lot = float(r["pnl_r"]), float(r["pnl_money"]), float(r["lot"])
            per_lot = abs(pm / pr) / lot if abs(pr) >= 0.05 and lot > 0 else None
            tr.append(dict(o=o, c=c, bot=bot, sym=sym, dir=r["dir"], r=pr, per_lot=per_lot,
                           trend=p[0], vol=p[1], fwd=p[2]))
    tr.sort(key=lambda t: t["o"])
    return tr


def stats(rs):
    n = len(rs)
    if not n:
        return dict(n=0, avg=0.0, sum=0.0, t=0.0, pf=0.0)
    m = sum(rs) / n
    sd = (sum((x - m) ** 2 for x in rs) / max(1, n - 1)) ** .5 or 1e-9
    gp = sum(x for x in rs if x > 0); gl = -sum(x for x in rs if x < 0)
    return dict(n=n, avg=round(m, 3), sum=round(sum(rs), 1), t=round(m / sd * n ** .5, 2), pf=round(gp / gl, 2) if gl else 99)


def maxdd_r(rs):
    eq = pk = dd = 0.0
    for x in rs:
        eq += x; pk = max(pk, eq); dd = max(dd, pk - eq)
    return round(dd, 1)


# ---------------------------------------------------------------- tuning agent
ACTIONS = ("all", "long", "short", "off")


def keep(action, d):
    return action == "all" or (action == "long" and d == "L") or (action == "short" and d == "S")


def tune(train, key, mode):
    """rules[(bot, phase)] -> action, learned from training trades only."""
    cells = collections.defaultdict(list)
    for t in train:
        cells[(t["bot"], key(t))].append(t)
    rules = {}
    for k, ts in cells.items():
        L = [t["r"] for t in ts if t["dir"] == "L"]; S = [t["r"] for t in ts if t["dir"] == "S"]
        if mode == "greedy":
            if len(ts) < 5:
                continue
            score = {"all": sum(L) + sum(S), "long": sum(L), "short": sum(S), "off": 0.0}
            rules[k] = max(score, key=score.get)
        else:
            sa, sl, ss = stats(L + S), stats(L), stats(S)
            if sa["n"] >= 15 and sa["t"] < -1.0:
                rules[k] = "off"
            elif ss["n"] >= 15 and ss["t"] < -1.0 and sl["avg"] > 0:
                rules[k] = "long"
            elif sl["n"] >= 15 and sl["t"] < -1.0 and ss["avg"] > 0:
                rules[k] = "short"
    return rules


def apply(test, rules, key):
    return [t for t in test if keep(rules.get((t["bot"], key(t)), "all"), t["dir"])]


# ---------------------------------------------------------------- macro agent
def fred(sid, lag_days):
    """[(available_date, value)] : a value observed on date x is usable from x + lag_days."""
    out = []
    for r in csv.DictReader(open(os.path.join(MAC, sid + ".csv"))):
        v = r[sid]
        if v in ("", "."):
            continue
        out.append((dt.date.fromisoformat(r["observation_date"]) + dt.timedelta(days=lag_days), float(v)))
    return out


def asof(series, d):
    lo, hi = 0, len(series) - 1
    if not series or series[0][0] > d:
        return None
    while lo < hi:
        m = (lo + hi + 1) // 2
        if series[m][0] <= d: lo = m
        else: hi = m - 1
    return series[lo][1]


def macro_features():
    S = {"ry": fred("DFII10", 2), "y10": fred("DGS10", 2), "y2": fred("DGS2", 2), "be": fred("T10YIE", 2),
         "usd": fred("DTWEXBGS", 7), "vix": fred("VIXCLS", 2), "ff": fred("DFF", 2), "nfci": fred("NFCI", 6),
         "cpi": fred("CPIAUCSL", 45), "curve": fred("T10Y2Y", 2)}
    names = ["real_yield", "d_real_yield_20d", "d_y10_20d", "d_y2_20d", "d_breakeven_20d", "usd_ret_20d", "usd_ret_60d",
             "vix", "d_vix_20d", "d_fedfunds_60d", "nfci", "cpi_yoy", "curve_2s10s"]

    def f(d):
        g = lambda k, back=0: asof(S[k], d - dt.timedelta(days=back))
        try:
            v = [g("ry"), g("ry") - g("ry", 28), g("y10") - g("y10", 28), g("y2") - g("y2", 28), g("be") - g("be", 28),
                 math.log(g("usd") / g("usd", 28)), math.log(g("usd") / g("usd", 84)), g("vix"), g("vix") - g("vix", 28),
                 g("ff") - g("ff", 84), g("nfci"), 100 * (g("cpi") / g("cpi", 365) - 1), g("curve")]
        except TypeError:
            return None
        return v
    return names, f


def fit_logit(X, y, k=3, lam=1.0, it=300, lr=0.5):
    n, p = X.shape
    W = np.zeros((p + 1, k)); Xb = np.hstack([X, np.ones((n, 1))]); Y = np.eye(k)[y]
    for _ in range(it):
        Z = Xb @ W; Z -= Z.max(1, keepdims=True); P = np.exp(Z); P /= P.sum(1, keepdims=True)
        G = Xb.T @ (P - Y) / n; G[:-1] += lam * W[:-1] / n
        W -= lr * G
    return W


def predict(W, X):
    Z = np.hstack([X, np.ones((len(X), 1))]) @ W
    return Z.argmax(1)


def macro_agent(sym, ph, names, feat, use_price, start=dt.date(2022, 1, 1)):
    """Walk-forward: for each month M from 2023-01, fit on days < M-20 trading days (targets must be complete), predict M."""
    days = sorted(d for d in ph if d >= start and ph[d][2] is not None)
    rows = []
    for d in days:
        v = feat(d)
        if v is None:
            continue
        if use_price:
            v = v + [ph[d][3], {"UP": 1, "RANGE": 0, "DOWN": -1}[ph[d][0]]]
        rows.append((d, v, TRENDS.index(ph[d][2]), TRENDS.index(ph[d][0])))
    preds = {}
    months = sorted({(d.year, d.month) for d, *_ in rows if d.year >= 2023})
    for (y, m) in months:
        m0 = dt.date(y, m, 1)
        tr = [r for r in rows if r[0] < m0 - dt.timedelta(days=30)]
        te = [r for r in rows if (r[0].year, r[0].month) == (y, m)]
        if len(tr) < 200 or not te:
            continue
        X = np.array([r[1] for r in tr]); mu, sd = X.mean(0), X.std(0) + 1e-9
        W = fit_logit((X - mu) / sd, np.array([r[2] for r in tr]))
        p = predict(W, (np.array([r[1] for r in te]) - mu) / sd)
        for r, k in zip(te, p):
            preds[r[0]] = TRENDS[k]
    test = [r for r in rows if r[0] in preds]
    acc = sum(TRENDS[r[2]] == preds[r[0]] for r in test) / len(test)
    pers = sum(r[2] == r[3] for r in test) / len(test)
    prior = max(collections.Counter(r[2] for r in test).values()) / len(test)
    return preds, dict(days=len(test), n_eff=len(test) // 20, acc=round(acc, 3), persistence=round(pers, 3),
                       majority_class=round(prior, 3))


# ---------------------------------------------------------------- main
def summary(label, ts, base_n=None):
    rs = [t["r"] for t in ts]
    s = stats(rs)
    say(f"  {label:<34} trades {s['n']:>5}  sumR {s['sum']:>7}  avgR {s['avg']:>6}  PF {s['pf']:>5}  DD(R) {maxdd_r(rs):>6}")
    return s


def to_ev(ts):
    return [(t["o"], t["c"], t["bot"], t["r"], t["per_lot"]) for t in ts if t["per_lot"]]


if __name__ == "__main__":
    T = load_trades()
    say("trades", len(T), T[0]["o"].date(), "->", T[-1]["o"].date())

    # 1. phase map: how each bot does in each phase (full period, descriptive only)
    say("\n== 1. Bot x phase (current phase at entry, 2022-2026, descriptive) ==")
    for bot in BOTS:
        line = []
        for tr_ in TRENDS:
            for vol in ("LOW", "HIGH"):
                s = stats([t["r"] for t in T if t["bot"] == bot and t["trend"] == tr_ and t["vol"] == vol])
                line.append(f"{tr_[:2]}-{vol[:1]} {s['n']:>3}/{s['avg']:+.2f}")
        say(f"  {bot:<6}", " | ".join(line))
    say("  (cell = trades/avgR)  direction split:")
    for bot in BOTS:
        line = []
        for tr_ in TRENDS:
            for d in "LS":
                s = stats([t["r"] for t in T if t["bot"] == bot and t["trend"] == tr_ and t["dir"] == d])
                line.append(f"{tr_[:2]}-{d} {s['n']:>3}/{s['avg']:+.2f}")
        say(f"  {bot:<6}", " | ".join(line))
    gold = phases("XAUUSD")
    say("  every bot by GOLD's phase:")
    for bot in BOTS:
        line = []
        for tr_ in TRENDS:
            s = stats([t["r"] for t in T if t["bot"] == bot and (phase_on(gold, t["o"].date()) or ("?",))[0] == tr_])
            line.append(f"gold {tr_:<5} {s['n']:>3}/{s['avg']:+.2f} t{s['t']:+.1f}")
        say(f"  {bot:<6}", " | ".join(line))

    # 2. tuning agent, walk-forward by year
    say("\n== 2. Tuning agent, walk-forward (train = all years before, test = that year) ==")
    keys = {"trend": lambda t: t["trend"], "trend+vol": lambda t: t["trend"] + "-" + t["vol"]}
    oos = collections.defaultdict(list)
    for Y in (2023, 2024, 2025, 2026):
        train = [t for t in T if t["o"].year < Y and t["c"].date() < dt.date(Y, 1, 1)]
        test = [t for t in T if t["o"].year == Y]
        oos["baseline"] += test
        for kn, kf in keys.items():
            for mode in ("cautious", "greedy"):
                rules = tune(train, kf, mode)
                oos[f"{kn}/{mode}"] += apply(test, rules, kf)
                if Y == 2026 and mode == "cautious":
                    say(f"  rules for 2026 ({kn}, cautious):", {f"{a}|{b}": v for (a, b), v in sorted(rules.items())})
    for k, ts in oos.items():
        summary(k, ts)

    # 3. macro agent: predict each asset's forward 20-day phase
    say("\n== 3. Macro agent: forward 20-day trend phase, walk-forward monthly refit, 2023-2026 ==")
    names, feat = macro_features()
    say("  features:", ", ".join(names))
    PRED = {}
    for bot, (_, sym) in BOTS.items():
        ph = phases(sym)
        for up in (False, True):
            preds, r = macro_agent(sym, ph, names, feat, up)
            say(f"  {sym:<7} {'macro+price' if up else 'macro only ':<12}", r)
            if not up:
                PRED[bot] = (preds, ph)
    # gold vs macro: plain correlations (2022-2026), forward 20d gold return vs each feature
    gph = phases("XAUUSD")
    gd = load_d1("XAUUSD"); gc = {d: c for d, _, _, c in gd}; gdays = [d for d, *_ in gd]
    say("  gold: correlation of each macro feature with gold's next-20-day return, by year")
    yrs = (2022, 2023, 2024, 2025, 2026)
    cols = collections.defaultdict(lambda: collections.defaultdict(list))
    for i, d in enumerate(gdays[:-20]):
        if d.year < 2022:
            continue
        v = feat(d)
        if v is None:
            continue
        fr = math.log(gc[gdays[i + 20]] / gc[gdays[i]])
        for j, nm in enumerate(names):
            cols[nm][d.year].append((v[j], fr))
    for nm in names:
        cs = []
        for y in yrs:
            a = np.array(cols[nm][y])
            cs.append(f"{np.corrcoef(a[:, 0], a[:, 1])[0, 1]:+.2f}" if len(a) > 30 else "  -  ")
        say(f"    {nm:<18}", " ".join(cs))

    # 4. does phase-switching help the bots out of sample?
    say("\n== 4. Bots switched by phase, out of sample 2023-2026 ==")
    say("  rules trained on the trade's realised forward phase, then applied with:")
    oos2 = collections.defaultdict(list)
    for Y in (2023, 2024, 2025, 2026):
        train = [t for t in T if t["o"].year < Y and t["c"].date() < dt.date(Y, 1, 1) - dt.timedelta(days=30)]
        test = [t for t in T if t["o"].year == Y]
        rules = tune(train, lambda t: t["fwd"] or "RANGE", "cautious")
        oos2["baseline"] += test
        oos2["oracle (true future phase)"] += apply(test, rules, lambda t: t["fwd"] or "RANGE")
        oos2["macro-predicted phase"] += apply(test, rules, lambda t: PRED[t["bot"]][0].get(t["o"].date(), t["trend"]))
        oos2["persistence (current phase)"] += apply(test, rules, lambda t: t["trend"])
    for k, ts in oos2.items():
        summary(k, ts)

    say("\n== 5. $100 account, 6 bots at 4%, 2023-2026 out-of-sample trades only ==")
    for k, ts in list(oos.items()) + [("oracle", oos2["oracle (true future phase)"]), ("macro-predicted", oos2["macro-predicted phase"])]:
        ev = sorted(to_ev(ts))
        s, _ = mini100.sim(ev, 4)
        say(f"  {k:<30} final ${s['final']:>9}  peakDD {s['peak_dd%']:>5}%  busts {s['busts']}  months_to {s['months_to']}")
    open(os.path.join(ROOT, "research", "phases_out.txt"), "w", encoding="utf8").write("\n".join(OUT) + "\n")
