"""Run the MIDAS Agent publisher with no window (Windows task "MIDAS Agent Publisher", started with pythonw.exe).

Under python.exe the task owned a console window; closing that window killed the Agent (it stopped 2026-12-14 and nobody
noticed for a day). pythonw has no console, so:
  - stdout/stderr go to Agent/agent_run.log (rotated at ~5 MB), with a timestamp per line;
  - child processes (git) get CREATE_NO_WINDOW, otherwise every push would flash a console.
Arguments are passed straight to Agent/publish_performance.py, e.g.  --agent --watch 10 --push
"""
import datetime as dt, os, runpy, subprocess, sys, traceback

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LOG = os.path.join(ROOT, "Agent", "agent_run.log")
if os.path.exists(LOG) and os.path.getsize(LOG) > 5_000_000:
    os.replace(LOG, LOG + ".1")


class Stamped:
    def __init__(self, f):
        self.f, self.bol = f, True

    def write(self, s):
        for part in s.splitlines(keepends=True):
            if self.bol:
                self.f.write(dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S "))
            self.f.write(part)
            self.bol = part.endswith("\n")
        self.f.flush()
        return len(s)

    def flush(self):
        self.f.flush()


sys.stdout = sys.stderr = Stamped(open(LOG, "a", encoding="utf-8"))

_Popen = subprocess.Popen


class _HiddenPopen(_Popen):
    def __init__(self, *a, **k):
        k["creationflags"] = k.get("creationflags", 0) | 0x08000000      # CREATE_NO_WINDOW
        super().__init__(*a, **k)


subprocess.Popen = _HiddenPopen

if __name__ == "__main__":
    os.chdir(ROOT)
    sys.argv = [os.path.join(ROOT, "Agent", "publish_performance.py")] + sys.argv[1:]
    sys.path.insert(0, os.path.join(ROOT, "Agent"))
    print("start", " ".join(sys.argv[1:]))
    try:
        runpy.run_path(sys.argv[0], run_name="__main__")
    except SystemExit:
        raise
    except BaseException:
        traceback.print_exc()
        raise
