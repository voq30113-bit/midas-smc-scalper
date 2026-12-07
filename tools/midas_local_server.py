"""Serve MIDAS Control (docs/) on this PC only: http://127.0.0.1:8770

Run by the Windows task "MIDAS Control Local" at logon (pythonw, no window). pythonw has no console, so request logs go to
tools/midas_local_server.log instead of stderr (the stock http.server crashes on every request without a stderr).
The page decrypts docs/data/performance.enc.json in the browser; Agent/publish_performance.py rewrites that file every cycle,
so the local page is as fresh as the Agent, with or without the GitHub push.
"""
import functools, http.server, os, socketserver, sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8770
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs"))
LOG = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "midas_local_server.log"), "a", buffering=1, encoding="utf-8")
sys.stdout = sys.stderr = LOG


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        LOG.write("%s %s\n" % (self.log_date_time_string(), fmt % args))

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")          # always serve the newest perf.js / data
        super().end_headers()


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    with Server(("127.0.0.1", PORT), functools.partial(Handler, directory=ROOT)) as s:
        LOG.write(f"serving {ROOT} on http://127.0.0.1:{PORT}\n")
        s.serve_forever()
