"""Give a portable MT5 copy (default C:\\MT5_Cent) its own MCP ports and register it for Claude as "mt5-cent".

A fresh MT5 copy writes config\\assistant.ini with the default ports 22345/22346 - the same as the main terminal.
Two terminals cannot listen on one port, and if the main one ever started after the copy, the copy would take 22346
and the MIDAS Agent would talk to the wrong terminal. This script:
  - refuses to run while that copy's terminal64.exe is running (MT5 rewrites its config on exit);
  - sets MetaEditor -> 127.0.0.1:<base>, MetaTrader -> 127.0.0.1:<base+1> (default 22355/22356);
  - asks for the copy's API key with a hidden prompt (MT5 stores it encrypted in the ini; the plain key is shown in
    the terminal's own MCP settings) and adds "mt5-cent" / "metaeditor-cent" to MT5/.mcp.json (git-ignored).
The key is never printed. The MIDAS Agent keeps using "mt5-terminal" (the main terminal) only.

    python tools/setup_cent_mcp.py [C:\\MT5_Cent] [22355]
"""
import getpass, json, os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
inst = sys.argv[1] if len(sys.argv) > 1 else r"C:\MT5_Cent"
base = int(sys.argv[2]) if len(sys.argv) > 2 else 22355
ini = os.path.join(inst, "config", "assistant.ini")
exe = os.path.normcase(os.path.join(inst, "terminal64.exe"))

out = subprocess.run(["powershell", "-NoProfile", "-Command",
                      "Get-Process terminal64 -ErrorAction SilentlyContinue | ForEach-Object { $_.Path }"],
                     capture_output=True, text=True).stdout
if any(os.path.normcase(p.strip()) == exe for p in out.splitlines() if p.strip()):
    sys.exit(f"{exe} is running - close that MT5 window first, then run this again.")

text = open(ini, encoding="utf-16").read()
for sec, port in (("MetaEditor", base), ("MetaTrader", base + 1)):
    text, n = re.subn(rf"(\[MCP\.{sec}\][^\[]*?Endpoint=http://127\.0\.0\.1:)\d+(/mcp)", rf"\g<1>{port}\g<2>", text)
    if n != 1:
        sys.exit(f"could not find the [MCP.{sec}] endpoint in {ini}")
open(ini, "w", encoding="utf-16").write(text)
print(f"{inst}: MetaEditor -> :{base}, MetaTrader -> :{base + 1}")

key = getpass.getpass("Paste the copy's MCP API key (hidden; Enter to skip): ").strip()
if key:
    cfgp = os.path.join(ROOT, "MT5", ".mcp.json")
    cfg = json.load(open(cfgp, encoding="utf-8"))
    for name, port in (("metaeditor-cent", base), ("mt5-cent", base + 1)):
        cfg["mcpServers"][name] = {"type": "http", "url": f"http://127.0.0.1:{port}/mcp",
                                   "headers": {"Authorization": "Bearer " + key}}
    json.dump(cfg, open(cfgp, "w", encoding="utf-8"), indent=2)
    print("MT5/.mcp.json: added mt5-cent / metaeditor-cent")
print("Start the copy again:  & \"" + os.path.join(inst, "terminal64.exe") + "\" /portable")
