"""Parallel test queue: every job is one MT5 *optimisation* whose passes are the variants, so all local agents run at once.
usage: python -u tools/opt_queue.py jobs.json [wait_log] [wait_marker] [--cent]
  --cent: run on the portable cent terminal (C:/MT5_Cent, MCP server "mt5-cent") instead of the main one
job = {name, sym, magic, from, to, model, tf, ex5 (default MIDAS_SMC_v45.ex5, needs v4.79+ for journals),
       inputs: {...} | inputs_from: [variants.json, variant_name],
       sweep: {param: [start, step, stop], ...}}      # full grid; each pass = one variant
Writes backtests/<name>/pass_<n>.csv + .params, backtests/<name>/summary.json, backtests/<name>/report.xml."""
import json, time, shutil, os, glob, datetime, sys, re, urllib.request
import xml.etree.ElementTree as ET

CENT = "--cent" in sys.argv
sys.argv = [a for a in sys.argv if a != "--cent"]

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
HERE = os.path.dirname(os.path.abspath(sys.argv[1])) if len(sys.argv) > 1 else os.getcwd()   # inputs_from is relative to the jobs file
COMMON = r"C:\Users\MyPC\AppData\Roaming\MetaQuotes\Terminal\Common\Files\MIDAS"
TERM = r"C:\MT5_Cent" if CENT else r"C:\Users\MyPC\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075"
SERVER = "mt5-cent" if CENT else "mt5-terminal"
OUTD = os.path.join(ROOT, "backtests")
EXP = os.path.join(TERM, "MQL5", "Experts", "MIDAS") + os.sep
TST = os.path.join(TERM, "MQL5", "Profiles", "Tester") + os.sep
JOBS = sys.argv[1]
WAIT = sys.argv[2] if len(sys.argv) > 2 else ""
MARK = sys.argv[3] if len(sys.argv) > 3 else "VARIANTS DONE"


class MCP:
    """Minimal client for the terminal's MCP server; URL + token come from MT5/.mcp.json (git-ignored, never printed)."""
    def __init__(self):
        c = json.load(open(os.path.join(ROOT, "MT5", ".mcp.json"), encoding="utf-8"))["mcpServers"][SERVER]
        self.url, self.auth, self.sid = c["url"], c["headers"]["Authorization"], None
        self._rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "opt-queue", "version": "1"}})
        self._rpc("notifications/initialized", None, note=True)

    def _rpc(self, method, params, note=False):
        body = {"jsonrpc": "2.0", "method": method}
        if not note: body["id"] = 1
        if params is not None: body["params"] = params
        h = {"Authorization": self.auth, "Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.sid: h["Mcp-Session-Id"] = self.sid
        r = urllib.request.urlopen(urllib.request.Request(self.url, json.dumps(body).encode(), h), timeout=120)
        self.sid = self.sid or r.headers.get("Mcp-Session-Id")
        raw = r.read().decode("utf-8")
        return json.loads(raw) if raw else None

    def call(self, tool, args):
        """-> (text, is_error)"""
        r = self._rpc("tools/call", {"name": tool, "arguments": args})
        res = r.get("result", r)
        if isinstance(res, dict) and "content" in res:
            return "\n".join(c.get("text", "") for c in res["content"]), res.get("isError")
        return json.dumps(res), None


def log(*a):
    print(datetime.datetime.now().strftime("%H:%M:%S"), *a, flush=True)


def fmt(v):
    return ("%.10g" % v) if isinstance(v, float) else str(v)


def parse_xml(path):
    """MT5 optimisation report (SpreadsheetML): header row + one row per pass."""
    ns = {"ss": "urn:schemas-microsoft-com:office:spreadsheet"}
    rows = []
    for r in ET.parse(path).getroot().iter("{urn:schemas-microsoft-com:office:spreadsheet}Row"):
        rows.append([(c.find("ss:Data", ns).text if c.find("ss:Data", ns) is not None else "") for c in r.findall("ss:Cell", ns)])
    hi = next(i for i, r in enumerate(rows) if r and r[0] == "Pass")
    head = rows[hi]
    return [dict(zip(head, r)) for r in rows[hi + 1:] if r and r[0].isdigit()]


def journal_stats(p):
    import csv
    if not os.path.exists(p):
        return {"jn": 0, "sumR": 0.0}
    rs = list(csv.DictReader(open(p, encoding="utf8", errors="replace")))
    return {"jn": len(rs), "sumR": round(sum(float(r["pnl_r"]) for r in rs), 3)}


def run(sid, job):
    name, sym, magic = job["name"], job["sym"], str(job["magic"])
    ex5 = EXP + job.get("ex5", "MIDAS_SMC_v45.ex5")
    if "inputs_from" in job:
        vf, vn = job["inputs_from"]
        P = dict(next(v for v in json.load(open(os.path.join(HERE, vf), encoding="utf-8")) if v["name"] == vn)["inputs"])
    else:
        P = {}
    P.update(job.get("inputs", {}))
    P["InpMagic"] = magic
    params = [f"{k}={v}" for k, v in P.items() if k not in job["sweep"]]
    npass = 1
    for k, (a, s, b) in job["sweep"].items():
        params.append(f"{k}={fmt(a)}||{fmt(a)}||{fmt(s)}||{fmt(b)}||Y")
        npass *= int(round((b - a) / s)) + 1
    setp = TST + name + ".set"
    t, e = sid.call("tester_prepare_inputs", {"mql5_program_path": ex5, "parameters": params, "output_path": setp})
    log("set", name, e, t[:200])
    cfg = TST + name + ".ini"
    t, e = sid.call("tester_prepare_config", {"mql5_program_path": ex5, "symbol": sym, "model": job.get("model", "m1 ohlc"),
                 "timeframe": job.get("tf", "M5"), "from_date": job["from"] + "T00:00:00", "to_date": job["to"] + "T00:00:00",
                 "deposit": job.get("deposit", 5000), "deposit_currency": "USD", "leverage": 500, "execution_delay": 0,
                 "output_path": cfg, "optimization": True, "genetic": False, "optimization_criterion": job.get("criterion", "custom_max"),
                 "forward_mode": 0})
    log("cfg", name, e, t[:200])
    # a cached optimisation is replayed without running passes (= no journals): clear the cache and old frames
    for f in glob.glob(os.path.join(TERM, "Tester", "cache", os.path.basename(ex5)[:-4] + "." + sym + ".*.opt")):
        os.remove(f)
    od = os.path.join(COMMON, "opt", f"{sym}_{magic}")
    shutil.rmtree(od, ignore_errors=True)
    t0 = time.time()
    t, e = sid.call("tester_run_optimization", {"config_path": cfg, "inputs_path": setp, "wait": False})
    log("opt", name, npass, "passes", e, t[:200])
    rid = json.loads(t)["run_id"]
    while True:
        time.sleep(15)
        try:
            st = sid.call("tester_get_status", {"run_id": rid})[0]
            if '"started"' not in st:
                break
        except Exception:
            time.sleep(5)
            try:
                sid = MCP()
            except Exception:
                pass
    mins = (time.time() - t0) / 60
    dst = os.path.join(OUTD, name)
    os.makedirs(dst, exist_ok=True)
    xmlp = os.path.join(dst, "report.xml")
    tmpx = os.path.join(TERM, "MQL5", "Files", "Temp", name + "_opt.xml")   # the MCP may only write under MQL5 / Common
    t, e = sid.call("tester_get_report", {"run_id": rid, "path": tmpx, "file_format": "xml"})
    time.sleep(3)
    if os.path.exists(tmpx):
        shutil.move(tmpx, xmlp)
    for f in glob.glob(os.path.join(od, "pass_*")):
        shutil.copy(f, dst)
    out = []
    try:
        for row in parse_xml(xmlp):
            p = row["Pass"]
            d = {k: row[k] for k in job["sweep"] if k in row}
            d.update({"pass": int(p), "profit": float(row.get("Profit", 0) or 0), "pf": float(row.get("Profit Factor", 0) or 0),
                      "dd_pct": float(row.get("Equity DD %", 0) or 0), "trades": int(float(row.get("Trades", 0) or 0))})
            d.update(journal_stats(os.path.join(dst, f"pass_{p}.csv")))
            out.append(d)
    except Exception as ex:
        log("report parse failed", ex, t[:300])
    out.sort(key=lambda d: d["pass"])
    json.dump({"job": job, "minutes": round(mins, 1), "passes": out}, open(os.path.join(dst, "summary.json"), "w"), indent=1)
    log(name, f"{mins:.1f} min", len(out), "passes")
    for d in out:
        log("  ", d)
    return sid


while WAIT and MARK not in open(WAIT, encoding="utf-8", errors="replace").read():
    time.sleep(20)
sid = MCP()
for job in json.load(open(JOBS, encoding="utf-8")):
    try:
        sid = run(sid, job)
    except Exception as ex:
        log(job["name"], "FAILED", ex)
log("OPT DONE")
