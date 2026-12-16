"""Shadow scoring of live MIDAS trades by the analyst panel (research/agents.py). OBSERVE ONLY: it never changes a bot,
a profile, a risk setting or an order. It only writes Agent/shadow_scores.csv and a summary into agent_state.json.

Two frozen panels, fitted once on the 2022-2026 backtest trades of the six live bots (python Agent/shadow_scorer.py --freeze):
  vol   volatility agent alone
  pvcb  price + volatility + cross-market + bot-form agents
Each live trade is scored with data from before its entry day (D1 bars from MT5, VIX from FRED), so scoring it after it
closes gives exactly the score it would have had at entry. Tier = HIGH / MID / LOW by the training terciles.
The test: after ~3 months, do HIGH trades beat LOW trades on live data the panel never saw?

    python Agent/shadow_scorer.py --freeze    # fit + save shadow_model.json (done once, 16/12/2026)
    python Agent/shadow_scorer.py             # score new live trades now and print the summary
"""
import csv, datetime as dt, hashlib, json, os, sys, urllib.request, collections
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "research"))
import agents as A          # noqa: E402
import phases as P          # noqa: E402

MODEL = os.path.join(HERE, "shadow_model.json")
SCORES = os.path.join(HERE, "shadow_scores.csv")
VIXF = os.path.join(HERE, "cache", "VIXCLS.csv")
PANELS = {"vol": ["vol"], "pvcb": ["price", "vol", "cross", "bot"]}
SYM2BOT = {"XAUUSD": "XAU", "US30": "US30", "DE30": "DE30", "USTEC": "USTEC", "BTCUSD": "BTC", "ETHUSD": "ETH"}
FIELDS = ["key", "symbol", "magic", "dir", "open_utc", "close_utc", "pnl_r", "vol_score", "vol_tier", "pvcb_score",
          "pvcb_tier", "scored_utc", "model"]


def freeze():
    rows = A.build()
    out = {"fitted_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "bots": A.BOTS,
           "trades": len(rows), "from": str(rows[0][0]["o"].date()), "to": str(rows[-1][0]["o"].date()), "panels": {}}
    for name, ag in PANELS.items():
        X = A.design(rows, ag); nf = X.shape[1] - len(A.BOTS)
        mu, sd = X[:, :nf].mean(0), X[:, :nf].std(0) + 1e-9
        X[:, :nf] = (X[:, :nf] - mu) / sd
        w = A.ridge(X, np.clip([r[0]["r"] for r in rows], -3, 5), nf)
        s = X @ w
        out["panels"][name] = {"agents": ag, "mu": mu.tolist(), "sd": sd.tolist(), "w": w.tolist(),
                               "lo": float(np.quantile(s, 1 / 3)), "hi": float(np.quantile(s, 2 / 3))}
    txt = json.dumps(out, indent=1)
    out["sha"] = hashlib.sha256(txt.encode()).hexdigest()[:12]
    json.dump(out, open(MODEL, "w", encoding="utf-8"), indent=1)
    print("frozen", out["sha"], out["trades"], "trades", out["from"], "->", out["to"])


def vix_series():
    try:
        fresh = os.path.exists(VIXF) and dt.date.fromtimestamp(os.path.getmtime(VIXF)) == dt.date.today()
        if not fresh:
            os.makedirs(os.path.dirname(VIXF), exist_ok=True)
            data = urllib.request.urlopen("https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS&cosd=2024-01-01",
                                          timeout=30).read()
            open(VIXF, "wb").write(data)
        path = VIXF
    except Exception as e:
        print("shadow: VIX download failed, using research cache:", e)
        path = os.path.join(ROOT, "research", "cache", "macro", "VIXCLS.csv")
    out = []
    for r in csv.DictReader(open(path)):
        if r["VIXCLS"] not in ("", "."):
            out.append((dt.date.fromisoformat(r["observation_date"]) + dt.timedelta(days=2), float(r["VIXCLS"])))
    return out


def d1(mt5, sym, now):
    rows = []
    for k in (2, 1, 0):                                   # three ~1-year windows (the MCP refuses very long ranges)
        a = now - dt.timedelta(days=365 * (k + 1) - 1); b = now - dt.timedelta(days=365 * k)
        rows += mt5.bars(sym, "D1", a.strftime("%Y-%m-%dT00:00:00"), b.strftime("%Y-%m-%dT23:59:59"))
    seen, out = set(), []
    for r in rows:
        d = dt.date.fromisoformat(r["time"][:10])
        if d in seen or (sym not in ("BTCUSD", "ETHUSD") and d.weekday() >= 5):
            continue
        seen.add(d); out.append((d, r["high"], r["low"], r["close"]))
    return sorted(out)


def score(model, name, F, bot):
    m = model["panels"][name]
    x = np.array([v for a in m["agents"] for v in F[a]])
    x = (x - np.array(m["mu"])) / np.array(m["sd"])
    x = np.concatenate([x, [1.0 if bot == b else 0.0 for b in model["bots"]]])
    s = float(x @ np.array(m["w"]))
    return s, ("HIGH" if s > m["hi"] else "LOW" if s < m["lo"] else "MID")


def summary():
    if not os.path.exists(SCORES):
        return {}
    rows = list(csv.DictReader(open(SCORES, encoding="utf-8")))
    out = {"trades": len(rows)}
    for name in PANELS:
        tiers = collections.defaultdict(list)
        for r in rows:
            tiers[r[name + "_tier"]].append(float(r["pnl_r"]))
        out[name] = {t: {"n": len(v), "avg_r": round(sum(v) / len(v), 3), "sum_r": round(sum(v), 2)}
                     for t, v in sorted(tiers.items())}
    return out


def run(mt5=None):
    if not os.path.exists(MODEL):
        return {"error": "no frozen model"}
    model = json.load(open(MODEL, encoding="utf-8"))
    import performance_analyzer as pa
    live = [r for r in pa.load() if r.get("symbol") in SYM2BOT]
    done = set()
    if os.path.exists(SCORES):
        done = {r["key"] for r in csv.DictReader(open(SCORES, encoding="utf-8"))}
    todo = [r for r in live if f"{r['magic']}|{r['open_utc']}" not in done]
    if todo:
        if mt5 is None:
            import mt5_client; mt5 = mt5_client.MT5()
        now = dt.datetime.now(dt.timezone.utc)
        px = {s: A.Px(s, d1(mt5, s, now)) for s in A.SYMS}
        vix = vix_series()
        hist = collections.defaultdict(list)
        first_live = min(dt.datetime.fromisoformat(r["open_utc"]) for r in live)
        for bot, (f, _) in P.BOTS.items():                 # bot form: backtest history up to go-live, then live trades
            for r in csv.DictReader(open(os.path.join(ROOT, "backtests", f + "_journal.csv"), encoding="utf8", errors="replace")):
                c = dt.datetime.fromisoformat(r["close_utc"])
                if c < first_live:
                    hist[bot].append((c, float(r["pnl_r"])))
        for r in live:
            hist[SYM2BOT[r["symbol"]]].append((dt.datetime.fromisoformat(r["close_utc"]), float(r["pnl_r"])))
        new = not os.path.exists(SCORES)
        with open(SCORES, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, FIELDS)
            if new:
                w.writeheader()
            for r in todo:
                bot = SYM2BOT[r["symbol"]]
                t = {"o": dt.datetime.fromisoformat(r["open_utc"]), "bot": bot, "sym": r["symbol"], "dir": r["dir"]}
                F = A.features(t, px, vix, sorted(hist[bot]))
                if F is None:
                    print("shadow: not enough data to score", r["symbol"], r["open_utc"]); continue
                (sv, tv), (sp, tp) = score(model, "vol", F, bot), score(model, "pvcb", F, bot)
                w.writerow({"key": f"{r['magic']}|{r['open_utc']}", "symbol": r["symbol"], "magic": r["magic"], "dir": r["dir"],
                            "open_utc": r["open_utc"], "close_utc": r["close_utc"], "pnl_r": r["pnl_r"],
                            "vol_score": round(sv, 4), "vol_tier": tv, "pvcb_score": round(sp, 4), "pvcb_tier": tp,
                            "scored_utc": now.strftime("%Y-%m-%d %H:%M:%S"), "model": model["sha"]})
                print(f"shadow: {r['symbol']} {r['dir']} {r['open_utc']} R {r['pnl_r']:+.2f}  vol {tv}  pvcb {tp}")
    s = summary(); s["model"] = model["sha"]; s["mode"] = "shadow (observe only)"
    return s


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    if "--freeze" in sys.argv:
        freeze()
    else:
        print(json.dumps(run(), indent=1))
