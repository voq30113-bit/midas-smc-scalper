"""Live state of the MIDAS demo bots for the Holy Grail map (docs/holygrail.html), served by midas_local_server.py at
/api/live on 127.0.0.1 only. Read-only: account, open positions/orders, recent closed positions, open charts and the
Agent's news windows. Nothing here can place, change or close a trade. Results are cached for a few seconds so a
browser polling every 3 s costs the terminal one snapshot per CACHE_S."""
import datetime as dt, json, os, sys, threading, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "Agent"))
from mt5_client import MT5  # noqa: E402

CACHE_S = 4
# magic -> what the map shows. Engine names are the EA's; blurbs say in a few words what each bot waits for.
BOTS = [
    {"magic": "580001", "sym": "XAUUSD", "name": "AURUM", "engine": "SWEEP", "risk": 1.5,
     "blurb": "Quét thanh khoản → limit vào vùng"},
    {"magic": "580021", "sym": "US30", "name": "TITAN", "engine": "MOMENTUM", "risk": 0.25,
     "blurb": "Nến thân lớn → giữ tới cuối ngày"},
    {"magic": "580023", "sym": "DE30", "name": "BASTION", "engine": "OPEN", "risk": 0.5,
     "blurb": "Mở cửa EU theo xu hướng · nhồi +1R"},
    {"magic": "580024", "sym": "USTEC", "name": "VECTOR", "engine": "OPEN", "risk": 0.5,
     "blurb": "Mở cửa EU theo xu hướng · hòa vốn +1R"},
    {"magic": "580026", "sym": "BTCUSD", "name": "TEMPEST", "engine": "SHOCK", "risk": 0.5,
     "blurb": "Theo nến giờ đột biến · giữ 12h"},
    {"magic": "580027", "sym": "ETHUSD", "name": "ZEPHYR", "engine": "SHOCK", "risk": 0.5,
     "blurb": "Theo nến giờ đột biến · giữ 12h"},
]

_lock = threading.Lock()
_cache = {"t": 0.0, "data": None}
_mt5 = None
_vpp = {}          # symbol -> account money per 1.0 price unit per 1.0 lot, learned from closed trades


def _client():
    global _mt5
    if _mt5 is None:
        _mt5 = MT5()
    return _mt5


def _call(tool, args=None):
    global _mt5
    try:
        return _client().call(tool, args or {})
    except Exception:
        _mt5 = None                      # session dropped (terminal restart): reconnect once
        return _client().call(tool, args or {})


def _f(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def _agent_state():
    try:
        return json.load(open(os.path.join(ROOT, "Agent", "agent_state.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _snapshot():
    now = dt.datetime.now(dt.timezone.utc)
    acct = _call("get_trading_account_info")
    a, term = acct.get("account", {}), acct.get("terminal", {})
    opn = _call("get_trading_open_positions")
    t30 = (now - dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%S")
    t_end = (now + dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S")
    hist = _call("get_trading_history_positions", {"datetime_from": t30, "datetime_to": t_end}).get("positions", [])
    deals = _call("get_trading_history_orders", {"datetime_from": t30, "datetime_to": t_end, "include_orders": False}).get("deals", [])
    charts = _call("list_open_charts").get("charts", [])
    st = _agent_state()

    # server clock = UTC on this Exness server; "today" is the UTC day
    today = now.strftime("%Y-%m-%d")
    for p in hist:                                                    # learn money-per-point from closed trades
        d = (1 if p.get("type") == "buy" else -1) * (_f(p.get("close_price")) - _f(p.get("open_price")))
        v = _f(p.get("close_volume") or p.get("open_volume"))
        if abs(d) > 0 and v > 0 and p.get("profit") not in (None, ""):
            _vpp[p["symbol"]] = _f(p["profit"]) / (d * v)
    sl0 = {d.get("position_id"): _f(d.get("stop_loss")) for d in deals if d.get("entry") == "in"}
    ea_on = {}
    for c in charts:
        e = (c.get("expert") or {}).get("name", "")
        m = next((i.get("InpMagic") for i in (c.get("expert") or {}).get("inputs", []) if "InpMagic" in i), None)
        if e.startswith("MIDAS") and m:
            ea_on[str(m)] = {"ea": e, "tf": c.get("period")}

    bots, risk_total, open_pl = [], 0.0, 0.0
    bal = _f(a.get("balance"))
    for b in BOTS:
        mg, sym = b["magic"], b["sym"]
        pos = [p for p in opn.get("positions", []) if str(p.get("magic_number")) == mg]
        ords = [o for o in opn.get("orders", []) if str(o.get("magic_number")) == mg]
        trades = []
        for p in pos:
            side = 1 if p.get("action") == "buy" else -1
            e, last, sl = _f(p.get("price_open")), _f(p.get("price_last")), _f(p.get("stop_loss"))
            s0 = sl0.get(p.get("position_id")) or sl
            R = abs(e - s0) if s0 else 0.0
            r_now = side * (last - e) / R if R else 0.0
            vpp = _vpp.get(sym)
            if vpp is None and abs(last - e) > 0:
                vpp = _f(p.get("profit")) / (side * (last - e) * _f(p.get("volume"), 1))
            risk_money = max(0.0, side * (e - sl) * _f(p.get("volume")) * (vpp or 0)) if sl else None
            if risk_money:
                risk_total += risk_money
            open_pl += _f(p.get("profit"))
            trades.append({"id": p.get("position_id"), "side": "BUY" if side > 0 else "SELL", "vol": _f(p.get("volume")),
                           "entry": e, "last": last, "sl": sl, "sl0": s0, "r": round(r_now, 3), "pl": _f(p.get("profit")),
                           "risk": round(risk_money, 2) if risk_money is not None else None,
                           "locked": bool(sl and side * (sl - e) >= 0), "addon": "OPEN+" in (p.get("comment") or ""),
                           "since": p.get("create_time")})
        orders = []
        for o in ords:
            px = _f(o.get("price_order") or o.get("price_open"))
            cur = _f(o.get("price_current") or o.get("price_last"))
            orders.append({"type": o.get("type"), "price": px, "vol": _f(o.get("volume_current") or o.get("volume")),
                           "dist": round(abs(cur - px), 5) if cur else None, "sl": _f(o.get("stop_loss"))})
        closed = [p for p in hist if str(p.get("magic_number")) == mg]
        closed.sort(key=lambda p: p.get("close_time", ""))
        net30 = sum(_f(p.get("profit")) for p in closed)
        wins30 = sum(1 for p in closed if _f(p.get("profit")) > 0)
        today_c = [p for p in closed if (p.get("close_time") or "").startswith(today)]
        news = (st.get("news") or {}).get(sym) or {}
        win = news.get("window")
        paused = False
        if win:
            f, u = (dt.datetime.strptime(x, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc) for x in win[:2])
            paused = f <= now <= u
        if not term.get("experts_trade_allowed", True) or a.get("read_only") or mg not in ea_on:
            state = "OFFLINE"
        elif paused:
            state = "PAUSED"
        elif trades:
            state = "IN_TRADE"
        elif orders:
            state = "ORDER_SET"
        else:
            state = "WATCHING"
        bots.append({**b, "state": state, "trades": trades, "orders": orders, "ea": ea_on.get(mg, {}).get("ea"),
                     "pl_open": round(sum(t["pl"] for t in trades), 2),
                     "r_open": round(sum(t["r"] for t in trades), 3) if trades else None,
                     "net30": round(net30, 2), "n30": len(closed), "wins30": wins30,
                     "today": [round(_f(p.get("profit")), 2) for p in today_c],
                     "news_window": win, "news_next": (news.get("next") or [])[:2],
                     "regime": ((st.get("regimes") or {}).get(sym) or {}).get("regime")})

    all30 = [p for p in hist if str(p.get("magic_number")) in {b["magic"] for b in BOTS}]
    today_pl = sum(_f(p.get("profit")) for p in all30 if (p.get("close_time") or "").startswith(today))
    return {"ok": True, "utc": now.strftime("%Y-%m-%d %H:%M:%S"),
            "account": {"server": a.get("server"), "type": a.get("type"), "read_only": a.get("read_only"),
                        "balance": bal, "equity": _f(a.get("equity")), "currency": a.get("currency", "USD"),
                        "today": round(today_pl, 2), "open_pl": round(open_pl, 2),
                        "at_risk": round(risk_total, 2), "at_risk_pct": round(100 * risk_total / bal, 2) if bal else 0,
                        "n30": len(all30), "wins30": sum(1 for p in all30 if _f(p.get("profit")) > 0),
                        "net30": round(sum(_f(p.get("profit")) for p in all30), 2)},
            "terminal": {"connected": (term.get("connection") or {}).get("state") == "synchronized",
                         "algo": bool(term.get("experts_trade_allowed")), "build": term.get("build")},
            "agent": {"updated": st.get("updated_utc"), "mode": st.get("mode"), "phase": st.get("phase")},
            "bots": bots}


def live_state():
    with _lock:
        if _cache["data"] is None or time.time() - _cache["t"] > CACHE_S:
            try:
                _cache["data"] = _snapshot()
            except Exception as e:                         # terminal closed / MCP down: say so, keep the page alive
                _cache["data"] = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300],
                                  "utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")}
            _cache["t"] = time.time()
        return _cache["data"]


if __name__ == "__main__":
    print(json.dumps(live_state(), indent=1, ensure_ascii=False))
