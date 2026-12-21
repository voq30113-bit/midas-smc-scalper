"""MIDAS live map for the real Exness Pro account, on this PC only: http://127.0.0.1:8771/midas.html

Serves pro_web/ (built by tools/make_midas_pro_page.py) and /api/live with a read-only snapshot of the Pro terminal
(portable MT5 at C:\\MT5_Cent, MCP server "mt5-cent" in MT5/.mcp.json). It reuses tools/holygrail_live.py, pointed at
that terminal and at the 7 Pro bots, in this process only: the MIDAS Control server (8770, demo) is not touched.
Read-only: account, positions, orders, history, charts. Nothing here can place, change or close a trade.

  python tools/midas_pro_server.py [port]
"""
import functools, http.server, json, os, socketserver, sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8771
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
WEB = os.path.join(ROOT, "pro_web")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "Agent"))
import mt5_client       # noqa: E402
import holygrail_live   # noqa: E402

KELLY = {"XAU": 5.01, "US30": 2.0, "DE30": 3.77, "USTEC": 3.28, "BTC": 4.83, "ETH": 5.1}
R = {k: round(v * 4 / max(KELLY.values()), 2) for k, v in KELLY.items()}
PRO_BOTS = [  # same magics as presets/pro
    {"key": "XAU", "magic": "590001", "sym": "XAUUSD", "name": "AURUM", "engine": "SWEEP", "risk": R["XAU"],
     "blurb": "Quét thanh khoản → limit vào vùng"},
    {"key": "V32", "magic": "590032", "sym": "XAUUSD", "name": "MIDAS 3.2", "engine": "LEGACY", "risk": 2.0,
     "blurb": "Vàng cũ: sweep + FVG / BOS, xác nhận M1"},
    {"key": "US30", "magic": "590021", "sym": "US30", "name": "TITAN", "engine": "MOMENTUM", "risk": R["US30"],
     "blurb": "Nến thân lớn → giữ tới cuối ngày"},
    {"key": "DE30", "magic": "590023", "sym": "DE30", "name": "BASTION", "engine": "OPEN", "risk": R["DE30"],
     "blurb": "Mở cửa EU theo xu hướng · nhồi +1R"},
    {"key": "USTEC", "magic": "590024", "sym": "USTEC", "name": "VECTOR", "engine": "OPEN", "risk": R["USTEC"],
     "blurb": "Mở cửa EU theo xu hướng · hòa vốn +1R"},
    {"key": "BTC", "magic": "590026", "sym": "BTCUSD", "name": "TEMPEST", "engine": "SHOCK", "risk": R["BTC"],
     "blurb": "Theo nến giờ đột biến · giữ 12h"},
    {"key": "ETH", "magic": "590027", "sym": "ETHUSD", "name": "ZEPHYR", "engine": "SHOCK", "risk": R["ETH"],
     "blurb": "Theo nến giờ đột biến · giữ 12h"},
]


class ProMT5(mt5_client.MT5):
    """Same read-only client, but for the Pro terminal."""
    def __init__(self):
        c = json.load(open(os.path.join(ROOT, "MT5", ".mcp.json"), encoding="utf-8"))["mcpServers"]["mt5-cent"]
        self.url, self.auth, self.sid = c["url"], c["headers"]["Authorization"], None
        self._rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "midas-pro-map", "version": "1"}})
        self._rpc("notifications/initialized", None, note=True)


holygrail_live.MT5 = ProMT5          # every (re)connect in this process goes to the Pro terminal
holygrail_live.BOTS = PRO_BOTS


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/api/live":
            body = json.dumps(holygrail_live.live_state(), ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if p in ("/", ""):
            self.send_response(302); self.send_header("Location", "/midas.html"); self.end_headers(); return
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    if not os.path.exists(os.path.join(WEB, "midas.html")):
        sys.exit("pro_web/midas.html is missing: run python tools/make_midas_pro_page.py first")
    with Server(("127.0.0.1", PORT), functools.partial(Handler, directory=WEB)) as s:
        print(f"MIDAS Pro map: http://127.0.0.1:{PORT}/midas.html", flush=True)
        s.serve_forever()
