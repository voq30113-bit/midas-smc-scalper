"""Build the MIDAS live map for the real Exness Pro account from the Holy Grail page (docs/holygrail.html).

The output goes to pro_web/midas.html. That folder is git-ignored and not on GitHub Pages: the page is for this PC only,
served by tools/midas_pro_server.py (http://127.0.0.1:8771/midas.html). Changes from Holy Grail:
  - name / texts: "MIDAS", Pro account, real money, the 7 Pro bots (6 x v45 + v3.2) with their risk
  - bots are keyed by b.key instead of b.sym, because v3.2 and the live gold bot both trade XAUUSD
  - layout for 7 nodes (3 left, v3.2 on top of the sphere, 3 right), sample data = the Pro setup
Every replacement must match exactly once, so a changed Holy Grail page stops the build instead of producing a broken copy.

  python tools/make_midas_pro_page.py
"""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "docs", "holygrail.html")
OUT = os.path.join(ROOT, "pro_web", "midas.html")

R = [
    ("<title>Holy Grail · MIDAS</title>", "<title>MIDAS · Pro live</title>"),
    ("<b>HOLY GRAIL</b><span>MIDAS · bản đồ bot live</span>", "<b>MIDAS</b><span>tài khoản Pro · bản đồ bot live</span>"),
    ('<a class="back" href="index.html">← MIDAS Control</a>', '<span class="back" style="color:var(--amb)">TIỀN THẬT · chỉ xem</span>'),
    ("<h2>Lõi <em>// 6 bot quanh chén thánh</em></h2>", "<h2>Lõi <em>// 7 bot MIDAS · tài khoản Pro</em></h2>"),
    ('<span id="fL">MIDAS v4 · Exness demo</span>', '<span id="fL">MIDAS · Exness Pro (tiền thật) · Kelly trần 4% + v3.2 2%</span>'),
    ("Bản đồ live chỉ chạy trên máy này: mở <b>http://127.0.0.1:8770/holygrail.html</b> (server “MIDAS Control Local”).",
     "Bản đồ live chỉ chạy trên máy này: mở <b>http://127.0.0.1:8771/midas.html</b> (server MIDAS Pro: <b>python tools/midas_pro_server.py</b>)."),
    # layout: 3 left, v3.2 on top (class T: label above the orb, link drops straight into the sphere), 3 right; keyed by bot key
    ('const LAYOUT={XAUUSD:["L",.2,.18],US30:["L",.17,.5],DE30:["L",.2,.82],USTEC:["R",.8,.18],BTCUSD:["R",.83,.5],ETHUSD:["R",.8,.82]};',
     'const LAYOUT={XAU:["L",.2,.14],V32:["T",.5,.17],US30:["L",.17,.5],DE30:["L",.2,.86],USTEC:["R",.8,.18],BTC:["R",.83,.5],ETH:["R",.8,.82]};'),
    ("let el=nodes[b.sym];const lay=LAYOUT[b.sym]||", "let el=nodes[b.key];const lay=LAYOUT[b.key]||"),
    ("el.onclick=()=>{sel=b.sym;", "el.onclick=()=>{sel=b.key;"),
    ("st.appendChild(el);nodes[b.sym]=el;}", "st.appendChild(el);nodes[b.key]=el;}"),
    ('el.className="node "+lay[0]+" st-"+b.state+(sel===b.sym?" sel":"");', 'el.className="node "+lay[0]+" st-"+b.state+(sel===b.key?" sel":"");'),
    ('bots.map(b=>`<tr class="click${sel===b.sym?" sel":""}" data-s="${b.sym}">', 'bots.map(b=>`<tr class="click${sel===b.key?" sel":""}" data-s="${b.key}">'),
    ("const b=(data.bots||[]).find(x=>x.sym===sel);", "const b=(data.bots||[]).find(x=>x.key===sel);"),
    ("if(!narrow)bots.forEach(b=>{const el=nodes[b.sym];", "if(!narrow)bots.forEach(b=>{const el=nodes[b.key];"),
    ("const f=flows[b.sym]=flows[b.sym]||", "const f=flows[b.key]=flows[b.key]||"),
    # Pro: 7 bots, open-risk cap 30% (presets/pro), not the demo's 6 bots / 8%
    ('ss=(6-off)+"/6 bot hoạt động";', 'ss=(NB-off)+"/"+NB+" bot hoạt động";'),
    ('" tới SL · trần 8%";', '" tới SL · trần "+CAP+"%";'),
    ('$("kRiskBar").style.width=Math.min(100,(a.at_risk_pct||0)/8*100)+"%";', '$("kRiskBar").style.width=Math.min(100,(a.at_risk_pct||0)/CAP*100)+"%";'),
    ('Math.round(Math.min(100,(a.at_risk_pct||0)/8*100))+"% trần rủi ro 8%";', 'Math.round(Math.min(100,(a.at_risk_pct||0)/CAP*100))+"% trần rủi ro "+CAP+"%";'),
    ("const used=Math.min(1,((data&&data.account.at_risk_pct)||0)/8);", "const used=Math.min(1,((data&&data.account.at_risk_pct)||0)/CAP);"),
    ('const STATE_TXT={', 'const NB=7, CAP=30;\nconst STATE_TXT={'),
    # top node: label above the orb, a vertical link into the top of the sphere
    (".stage{position:relative;margin:6px 26px 0;height:640px}", ".stage{position:relative;margin:6px 26px 0;height:720px}"),
    (".node.L{flex-direction:row-reverse;text-align:right}",
     ".node.L{flex-direction:row-reverse;text-align:right}\n.node.T{flex-direction:column-reverse;text-align:center;gap:8px}.node.T .dots{justify-content:center}"),
    ("const side=nx<cx?1:-1,ex=cx-side*CR*.92,ey=cy+(ny-cy)*.28,c1x=nx+side*Math.abs(cx-nx)*.45,c2x=ex-side*CR*.9;\n    const path=new Path2D();path.moveTo(nx+side*34,ny);path.bezierCurveTo(c1x,ny,c2x,ey,ex,ey);",
     "const side=nx<cx?1:-1;let sx,sy,c1x,c1y,c2x,c2y,ex,ey;\n    if(el.classList.contains(\"T\")){sx=nx;sy=ny+34;ex=cx;ey=cy-CR*.92;c1x=nx;c1y=(sy+ey)/2;c2x=ex;c2y=c1y;}\n    else{sx=nx+side*34;sy=ny;ex=cx-side*CR*.92;ey=cy+(ny-cy)*.28;c1x=nx+side*Math.abs(cx-nx)*.45;c1y=ny;c2x=ex-side*CR*.9;c2y=ey;}\n    const path=new Path2D();path.moveTo(sx,sy);path.bezierCurveTo(c1x,c1y,c2x,c2y,ex,ey);"),
    ("bez(nx+side*34,ny,c1x,ny,c2x,ey,ex,ey,u)", "bez(sx,sy,c1x,c1y,c2x,c2y,ex,ey,u)"),
]
R_ALL = [  # every occurrence (open-trade / order rows)
    ('<tr class="click" data-s="${b.sym}">', '<tr class="click" data-s="${b.key}">'),
]

DEMO = '''function demo(){
  const t=new Date(Date.now()-95*60000).toISOString().slice(0,19);
  const b=(key,sym,name,engine,risk,blurb,state,extra)=>Object.assign({key,sym,name,engine,risk,blurb,state,trades:[],orders:[],pl_open:0,r_open:null,net30:0,n30:0,wins30:0,today:[],news_window:null,news_next:[["2026-12-22 13:30","GDP q/q"]],regime:"TRANSITION",ea:"MIDAS_SMC_v45"},extra||{});
  return {ok:true,demo:true,utc:new Date().toISOString().slice(0,19).replace("T"," "),
    account:{balance:227.96,equity:231.1,currency:"USD",today:3.1,open_pl:3.14,at_risk:8.9,at_risk_pct:3.9,n30:0,wins30:0,net30:0,server:"demo"},
    terminal:{connected:true,algo:true},agent:{mode:"observe-only",updated:new Date(Date.now()-4*60000).toISOString().slice(0,19).replace("T"," ")},
    bots:[
      b("XAU","XAUUSD","AURUM","SWEEP",3.93,"Quét thanh khoản → limit vào vùng","ORDER_SET",{orders:[{type:"buy limit",price:3612.4,vol:.01,dist:7.2,sl:3606.1}]}),
      b("V32","XAUUSD","SOVEREIGN","LEGACY",2.0,"Vàng cũ: sweep + FVG / BOS, xác nhận M1","IN_TRADE",{ea:"MIDAS_Gold_SMC_v3.2",trades:[{id:"1",side:"BUY",vol:.01,entry:3615.0,last:3618.1,sl:3610.4,sl0:3610.4,r:.67,pl:3.1,risk:4.6,locked:false,since:t}],pl_open:3.1,r_open:.67}),
      b("US30","US30","TITAN","MOMENTUM",1.57,"Nến thân lớn → giữ tới cuối ngày","WATCHING"),
      b("DE30","DE30","BASTION","OPEN",2.96,"Mở cửa EU theo xu hướng · nhồi +1R","WATCHING"),
      b("USTEC","USTEC","VECTOR","OPEN",2.57,"Mở cửa EU theo xu hướng · hòa vốn +1R","WATCHING"),
      b("BTC","BTCUSD","TEMPEST","SHOCK",3.79,"Theo nến giờ đột biến · giữ 12h","PAUSED",{news_window:["2026-12-22 13:10","2026-12-22 14:00"]}),
      b("ETH","ETHUSD","ZEPHYR","SHOCK",4.0,"Theo nến giờ đột biến · giữ 12h","WATCHING")]};
}
'''


def main():
    s = open(SRC, encoding="utf-8").read()
    for a, b in R:
        n = s.count(a)
        if n != 1:
            raise SystemExit(f"expected 1 match, found {n}: {a[:70]}")
        s = s.replace(a, b)
    for a, b in R_ALL:
        if a not in s:
            raise SystemExit(f"not found: {a[:70]}")
        s = s.replace(a, b)
    i = s.index("function demo(){")
    j = s.index("\n}\n", i) + 3
    s = s[:i] + DEMO + s[j:]
    if "b.sym]" in s or "sel===b.sym" in s:
        raise SystemExit("a bot is still keyed by symbol")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(s)
    print("wrote", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
