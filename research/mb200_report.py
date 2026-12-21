"""HTML report of the chosen small-account setup: $200, per-bot "Kelly cap 4%" risk + v3.2 at 2%,
replayed from the MT5 mb200 trades (same engine/rules as mini200_v32.sim). Drawdown shown in % of the running peak.

  python research/mb200_report.py   -> reports/MIDAS_200usd_kelly_cap4_v32.html (+ _trades.csv)
"""
import os, sys, csv, math, json, random, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini200_v32 as V
import mb200_check as MB
from mb200_kelly import KELLY

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TOP = max(KELLY.values())
RISK = {b: round(v * 4 / TOP, 2) for b, v in KELLY.items()}
V32 = 2.0
C = V.C
NAMES = {"XAU": "Vàng (live)", "US30": "US30", "DE30": "DE30", "USTEC": "USTEC", "BTC": "BTC", "ETH": "ETH", "V32": "Vàng v3.2"}


def logged(ev, cap_pct=30.0, floor=0.0, tiers=False):
    """Same rules as mini200_v32.sim, keeping every trade taken."""
    bal, open_pos, out, skip = C, [], [], {}
    for o, c, bot, pr, per_lot in ev:
        open_pos.sort(key=lambda x: x[0])
        while open_pos and open_pos[0][0] <= o:
            bal += open_pos.pop(0)[1]
        r = V32 if bot == "V32" else RISK[bot]
        want = V.stake(bal, r, floor, tiers)
        lot = math.floor(want / per_lot / 0.01 + 1e-9) * 0.01
        if lot < V.MIN_LOT[bot]:
            if V.MIN_LOT[bot] * per_lot > want * 1.5:
                skip[bot] = skip.get(bot, 0) + 1; continue
            lot = V.MIN_LOT[bot]
        rm = lot * per_lot
        if sum(x[2] for x in open_pos) + rm > bal * cap_pct / 100.0:
            skip[bot] = skip.get(bot, 0) + 1; continue
        open_pos.append((c, pr * rm, rm))
        out.append(dict(open=o, close=c, bot=bot, lot=round(lot, 2), risk_usd=rm, risk_pct=100 * rm / bal, r=pr, pnl=pr * rm))
    # balance path in close order
    b, peak = C, C
    for t in sorted(out, key=lambda x: x["close"]):
        b += t["pnl"]; peak = max(peak, b)
        t["bal"] = b; t["dd"] = 100 * (1 - b / peak)
    return out, skip


def svg_line(xs, ys, w, h, logy=False, fill_down=False, color="#257de0", yfmt=str, yticks=None, xticks=None, invert=False):
    pad_l, pad_r, pad_t, pad_b = 64, 12, 10, 26
    x0, x1 = min(xs), max(xs)
    f = (lambda v: math.log10(v)) if logy else (lambda v: v)
    lo, hi = (0, max(ys)) if invert else (f(min(ys)), f(max(ys)))
    if yticks: lo, hi = min(lo, f(min(yticks))), max(hi, f(max(yticks)))
    X = lambda x: pad_l + (x - x0) / (x1 - x0) * (w - pad_l - pad_r)
    Y = (lambda y: pad_t + y / hi * (h - pad_t - pad_b)) if invert else (lambda y: h - pad_b - (f(y) - lo) / (hi - lo) * (h - pad_t - pad_b))
    pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in zip(xs, ys))
    g = []
    for t in yticks or []:
        g.append(f'<line x1="{pad_l}" x2="{w - pad_r}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" class="grid"/>'
                 f'<text x="{pad_l - 6}" y="{Y(t) + 4:.1f}" class="ax" text-anchor="end">{yfmt(t)}</text>')
    for xv, lab in xticks or []:
        g.append(f'<text x="{X(xv):.1f}" y="{h - 8}" class="ax" text-anchor="middle">{lab}</text>')
    area = ""
    if fill_down:
        area = f'<polygon points="{X(xs[0]):.1f},{Y(0):.1f} {pts} {X(xs[-1]):.1f},{Y(0):.1f}" fill="{color}" fill-opacity="0.18"/>'
    return (f'<svg viewBox="0 0 {w} {h}" class="chart" data-x0="{x0}" data-x1="{x1}" data-pl="{pad_l}" data-pr="{pad_r}">'
            + "".join(g) + area + f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round"/>'
            + f'<line class="xh" x1="0" x2="0" y1="{pad_t}" y2="{h - pad_b}" visibility="hidden"/></svg>')


if __name__ == "__main__":
    streams = {b: (lambda e: e[max(e)])(MB.mt5_passes(b)[1]) for b in MB.BOTS}
    base = sorted(sum(streams.values(), []))
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    TIERS = "--tiers" in sys.argv
    FLOOR = float(next((a[8:] for a in sys.argv[1:] if a.startswith("--floor=")), 0))
    START = dt.datetime.fromisoformat(args[0]) if args else None
    if START: base = [e for e in base if e[0] >= START]
    t0 = base[0][0]
    ev = sorted(base + [e for e in V.load() if e[2] == "V32" and e[0] >= t0])
    tr, skip = logged(ev, floor=FLOOR, tiers=TIERS)
    h = V.sim(ev, RISK, V32, floor=FLOOR, tiers=TIERS)
    path = sorted(tr, key=lambda x: x["close"])
    final, mdd = path[-1]["bal"], max(t["dd"] for t in path)
    assert abs(final - h["final"]) < 1 and abs(mdd - h["mdd"]) < 0.1, (final, h)
    t_end = path[-1]["close"]
    years = (t_end - t0).days / 365.25
    wins = [t for t in tr if t["pnl"] > 0]; losses = [t for t in tr if t["pnl"] <= 0]
    pf = sum(t["pnl"] for t in wins) / -sum(t["pnl"] for t in losses)
    first_k = lambda k: next((t["close"] for t in path if t["bal"] >= k), None)
    mdd_t = max(path, key=lambda t: t["dd"])

    # Monte Carlo (same as mb200_kelly)
    by_all, by_oos = {}, {}
    for e in ev:
        by_all.setdefault(e[2], []).append(e[3])
        if e[0] >= dt.datetime(2025, 1, 1): by_oos.setdefault(e[2], []).append(e[3])
    mc = {}
    for nm, pool in (("Toàn kỳ 2022–2026", by_all), ("Chỉ R 2025–2026 (ngoài mẫu)", by_oos)):
        rnd = random.Random(2026)
        res = [V.sim([(o, c, b, rnd.choice(pool[b]), pl) for o, c, b, pr, pl in ev], RISK, V32, floor=FLOOR, tiers=TIERS) for _ in range(300)]
        q = lambda xs, f: sorted(xs)[int(f * (len(xs) - 1))]
        mc[nm] = dict(bust=100 * sum(r["bust"] for r in res) / 300, x10=100 * sum(r["x10"] <= 24 for r in res) / 300,
                      b24=q([r["bal24"] for r in res], .5), b24lo=q([r["bal24"] for r in res], .1),
                      dd50=q([r["mdd"] for r in res], .5), dd90=q([r["mdd"] for r in res], .9))

    # yearly / monthly
    def period_rows(keyf):
        rows, start, peak_all, cur = [], C, C, None
        b = C; pk = C
        for t in path:
            k = keyf(t["close"])
            if k != cur:
                if cur is not None: rows.append(row)
                cur = k; row = dict(k=k, start=b, dd=0.0, n=0)
            b = t["bal"]; pk = max(pk, b)
            row["end"] = b; row["n"] += 1; row["dd"] = max(row["dd"], t["dd"])
        rows.append(row)
        for r in rows: r["ret"] = 100 * (r["end"] / r["start"] - 1)
        return rows
    yrs = period_rows(lambda d: d.year)
    mon = period_rows(lambda d: (d.year, d.month))

    # per bot
    bots = []
    for b in MB.BOTS + ["V32"]:
        x = [t for t in tr if t["bot"] == b]
        if not x: continue
        w = sum(t["pnl"] for t in x if t["pnl"] > 0); l = -sum(t["pnl"] for t in x if t["pnl"] <= 0)
        bots.append(dict(b=b, risk=V32 if b == "V32" else RISK[b], n=len(x), skip=skip.get(b, 0),
                         win=100 * sum(t["pnl"] > 0 for t in x) / len(x), avgr=sum(t["r"] for t in x) / len(x),
                         net=w - l, pf=w / l if l else float("inf")))

    # charts
    ts = [t0.timestamp()] + [t["close"].timestamp() for t in path]
    bal = [C] + [t["bal"] for t in path]
    dds = [0.0] + [t["dd"] for t in path]
    if years > 3:
        xt = [(dt.datetime(y, 1, 1).timestamp(), str(y)) for y in range(t0.year + 1, t_end.year + 1)]
    else:
        xt = [(dt.datetime(y, m, 1).timestamp(), f"{m:02d}/{y}") for y in range(t0.year, t_end.year + 1) for m in (1, 4, 7, 10)
              if t0 < dt.datetime(y, m, 1) < t_end]
    eq_svg = svg_line(ts, bal, 900, 300, logy=True, yticks=[v for v in (100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 300000) if min(bal) / 1.6 <= v <= max(bal) * 1.6],
                      yfmt=lambda v: f"${v:,.0f}", xticks=xt)
    dd_svg = svg_line(ts, dds, 900, 200, invert=True, fill_down=True, color="#dc3c3d",
                      yticks=[0, 10, 20, 30, 40], yfmt=lambda v: f"−{v:.0f}%", xticks=xt)
    series = json.dumps({"t": [round(x) for x in ts], "b": [round(x, 2) for x in bal], "d": [round(x, 2) for x in dds]})

    money = lambda v: f"${v:,.0f}"
    pct = lambda v: f"{v:+.1f}%"
    cls = lambda v: "pos" if v > 0 else "neg" if v < 0 else ""
    yr_rows = "".join(f'<tr><td>{r["k"]}</td><td>{money(r["start"])}</td><td>{money(r["end"])}</td>'
                      f'<td class="{cls(r["ret"])}">{pct(r["ret"])}</td><td>−{r["dd"]:.1f}%</td><td>{r["n"]}</td></tr>' for r in yrs)
    mmap = {r["k"]: r for r in mon}
    mo_rows = ""
    for y in range(t0.year, t_end.year + 1):
        cells = ""
        for m in range(1, 13):
            r = mmap.get((y, m))
            cells += f'<td class="{cls(r["ret"])}" title="DD trong tháng −{r["dd"]:.1f}% · {r["n"]} lệnh">{r["ret"]:+.0f}%</td>' if r else "<td>·</td>"
        yr = next(r for r in yrs if r["k"] == y)
        mo_rows += f"<tr><td>{y}</td>{cells}<td class='{cls(yr['ret'])}'><b>{yr['ret']:+.0f}%</b></td></tr>"
    bot_rows = "".join(f'<tr><td>{NAMES[r["b"]]}</td><td>{r["risk"]:.2f}%</td><td>{r["n"]}</td><td>{r["skip"]}</td><td>{r["win"]:.0f}%</td>'
                       f'<td class="{cls(r["avgr"])}">{r["avgr"]:+.2f}R</td><td>{r["pf"]:.2f}</td><td class="{cls(r["net"])}">{money(r["net"])}</td></tr>' for r in bots)
    mc_rows = "".join(f'<tr><td>{k}</td><td>{v["bust"]:.1f}%</td><td>{v["x10"]:.0f}%</td><td>{money(v["b24lo"])}</td><td>{money(v["b24"])}</td>'
                      f'<td>−{v["dd50"]:.0f}%</td><td>−{v["dd90"]:.0f}%</td></tr>' for k, v in mc.items())
    risk_txt = " · ".join(f"{NAMES[b]} {RISK[b]:.2f}%" for b in sorted(RISK, key=lambda b: -RISK[b])) + f" · Vàng v3.2 {V32:.1f}%"
    k1, k10 = first_k(2000), first_k(20000)
    CAP_TXT = '' if TIERS else ('Từ $10,000 trở lên khối lượng ngừng lãi kép' + (f' nhưng risk không xuống dưới {FLOOR:g}% số dư (bot nào đặt thấp hơn thì giữ mức của nó).' if FLOOR else ' (tăng tuyến tính).'))
    TIER_LI = ""
    if TIERS:
        lims = ["≤ $10k", "$10k–20k", "$20k–35k", "$35k–60k", "$60k–100k", "≥ $100k"]
        TIER_LI = "<li>Nấc risk theo số dư (hệ số × risk gốc): " + " · ".join(f"{l}: {f:.0%}".replace(".", ",") for l, (_, f) in zip(lims, V.TIERS)) + \
                  " — ở ≥ $100k ETH 1,5%, vàng live 1,47%, BTC 1,42%, DE30 1,11%, USTEC 0,96%, v3.2 0,75%, US30 0,59%. Không còn khóa khối lượng ở $10k.</li>"
    mo = lambda k: f"{(k - t0).days / 30.4:.0f} tháng" if k else "chưa chạm"

    html = f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MIDAS — tài khoản $200, Kelly trần 4% + v3.2 2%</title>
<style>
:root{{--bg:#fff;--fg:#191919;--mut:#666;--line:#e6e6e6;--pos:#1a7f45;--neg:#c22f30;--card:#f7f7f7}}
@media(prefers-color-scheme:dark){{:root{{--bg:#191919;--fg:#efefef;--mut:#9c9c9c;--line:#333;--pos:#4cc27a;--neg:#ff6b6b;--card:#222}}}}
body{{background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;max-width:960px;margin:24px auto;padding:0 16px}}
h1{{font-size:22px;margin:0 0 4px}} h2{{font-size:16px;margin:28px 0 8px}} .mut{{color:var(--mut)}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:16px 0}}
.card{{background:var(--card);border-radius:8px;padding:10px 12px}} .card b{{display:block;font-size:20px}} .card span{{color:var(--mut);font-size:12px}}
table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}} td,th{{padding:5px 8px;border-bottom:1px solid var(--line);text-align:right}}
td:first-child,th:first-child{{text-align:left}} th{{color:var(--mut);font-weight:500;font-size:12px}}
.pos{{color:var(--pos)}} .neg{{color:var(--neg)}} .mon td{{font-size:12px;padding:4px 5px}}
.chart{{width:100%;height:auto;display:block}} .grid{{stroke:var(--line)}} .ax{{fill:var(--mut);font-size:11px}} .xh{{stroke:var(--mut);stroke-dasharray:3 3}}
.wrap{{position:relative}} .tip{{position:absolute;pointer-events:none;background:var(--card);border:1px solid var(--line);border-radius:6px;padding:4px 8px;font-size:12px;display:none;white-space:nowrap}}
ul{{padding-left:18px}} li{{margin:3px 0}}
</style></head><body>
<h1>MIDAS — tài khoản $200, rủi ro cao: Kelly trần 4% + v3.2 2% · bắt đầu {t0:%m/%Y}{f' · sàn risk {FLOOR:g}%' if FLOOR else ''}{' · nấc risk theo số dư' if TIERS else ''}</h1>
<div class="mut">Replay từ lệnh backtest MT5 thật (mỗi bot chạy riêng, M1 OHLC, Exness), ghép vào một tài khoản chung · {t0:%d/%m/%Y} → {t_end:%d/%m/%Y} · tạo {dt.date.today():%d/%m/%Y}</div>
<div class="cards">
<div class="card"><span>Vốn đầu → cuối kỳ</span><b>{money(C)} → {money(final)}</b></div>
<div class="card"><span>Sụt vốn tối đa (từ đỉnh)</span><b class="neg">−{mdd:.1f}%</b><span>{mdd_t['close']:%m/%Y}</span></div>
<div class="card"><span>Số lệnh · thắng</span><b>{len(tr)} · {100 * len(wins) / len(tr):.0f}%</b></div>
<div class="card"><span>Profit factor</span><b>{pf:.2f}</b></div>
<div class="card"><span>Chạm ×10 ($2,000)</span><b>{mo(k1)}</b></div>
<div class="card"><span>Chạm ×100 ($20,000)</span><b>{mo(k10)}</b></div>
</div>
<h2>Số dư (thang log)</h2><div class="wrap" id="w1">{eq_svg}<div class="tip"></div></div>
<h2>Sụt vốn so với đỉnh (%)</h2><div class="wrap" id="w2">{dd_svg}<div class="tip"></div></div>
<h2>Theo năm</h2>
<table><tr><th>Năm</th><th>Đầu năm</th><th>Cuối năm</th><th>Lợi nhuận</th><th>Sụt vốn tối đa</th><th>Lệnh</th></tr>{yr_rows}</table>
<h2>Theo tháng (lợi nhuận %, rê chuột xem sụt vốn trong tháng)</h2>
<table class="mon"><tr><th>Năm</th>{''.join(f'<th>T{m}</th>' for m in range(1, 13))}<th>Năm</th></tr>{mo_rows}</table>
<h2>Theo bot</h2>
<table><tr><th>Bot</th><th>Risk/lệnh</th><th>Lệnh vào</th><th>Bị bỏ*</th><th>Thắng</th><th>TB/lệnh</th><th>PF</th><th>Lãi ròng</th></tr>{bot_rows}</table>
<div class="mut" style="font-size:12px">* Bị bỏ: lot tối thiểu quá 1,5× mức risk muốn, hoặc vượt trần tổng rủi ro mở 30%.</div>
<h2>Monte Carlo 300 lần (xáo kết quả lệnh, giữ thời điểm)</h2>
<table><tr><th>Nguồn R</th><th>Vỡ (còn ½ vốn)</th><th>×10 trong 24 tháng</th><th>Số dư tháng 24 (10% xấu)</th><th>Số dư tháng 24 (trung vị)</th><th>Sụt vốn trung vị</th><th>Sụt vốn 10% xấu</th></tr>{mc_rows}</table>
<h2>Cấu hình</h2>
<ul>
<li>Risk mỗi lệnh (% số dư): {risk_txt}. Tỷ trọng Kelly học trên 2022–2024.</li>
<li>Lot tối thiểu Exness (XAU/BTC/v3.2 0,01 · US30/USTEC 0,05 · DE30 0,07 · ETH 0,1); dưới mức đó chỉ vào nếu rủi ro ≤ 1,5× mức muốn.</li>
{TIER_LI}<li>Trần tổng rủi ro các lệnh đang mở: 30% số dư. {CAP_TXT}</li>
<li>Bot: vàng v44 (x17), US30 v46, DE30 v47, USTEC v41, BTC/ETH v43, vàng cũ v3.2 (LEGACY).</li>
</ul>
<h2>Lưu ý khi đọc</h2>
<ul>
<li>Backtest dùng M1 OHLC. Chạy tick thật 2025–2026: bot vàng live mất ~1/4 lãi (PF 3,2 → 2,5), v3.2 mất ~8%; các bot khác lệch không đáng kể. Phần vàng ở đây hơi lạc quan.</li>
<li>Các bot được chọn trên cả 2022–2026 nên lịch sử là trong mẫu; dòng Monte Carlo "ngoài mẫu" là ước lượng thận trọng hơn.</li>
<li>Con số triệu/trăm nghìn đô là kết quả lãi kép giả định; thực tế trượt giá, spread giãn và giới hạn sàn sẽ thấp hơn. Sụt vốn ~37–50% là bình thường với cấu hình này.</li>
</ul>
<script>
const S={series};
function hook(id,fmt){{const w=document.getElementById(id),s=w.querySelector('svg'),tip=w.querySelector('.tip'),xh=s.querySelector('.xh');
const x0=+s.dataset.x0,x1=+s.dataset.x1,pl=+s.dataset.pl,pr=+s.dataset.pr,vb=s.viewBox.baseVal;
s.addEventListener('mousemove',e=>{{const r=s.getBoundingClientRect(),vx=(e.clientX-r.left)/r.width*vb.width;
const t=x0+(vx-pl)/(vb.width-pl-pr)*(x1-x0);let lo=0,hi=S.t.length-1;while(lo<hi){{const m=(lo+hi+1)>>1;if(S.t[m]<=t)lo=m;else hi=m-1}}
const px=pl+(S.t[lo]-x0)/(x1-x0)*(vb.width-pl-pr);xh.setAttribute('x1',px);xh.setAttribute('x2',px);xh.setAttribute('visibility','visible');
const d=new Date(S.t[lo]*1000);tip.innerHTML=d.toLocaleDateString('vi-VN')+'<br>'+fmt(lo);tip.style.display='block';
tip.style.left=Math.min(e.clientX-r.left+12,r.width-150)+'px';tip.style.top='8px'}});
s.addEventListener('mouseleave',()=>{{tip.style.display='none';xh.setAttribute('visibility','hidden')}})}}
hook('w1',i=>'Số dư <b>$'+S.b[i].toLocaleString('en-US',{{maximumFractionDigits:0}})+'</b> · sụt −'+S.d[i].toFixed(1)+'%');
hook('w2',i=>'Sụt vốn <b>−'+S.d[i].toFixed(1)+'%</b> · số dư $'+S.b[i].toLocaleString('en-US',{{maximumFractionDigits:0}}));
</script></body></html>"""
    od = os.path.join(ROOT, "reports"); os.makedirs(od, exist_ok=True)
    fn = os.path.join(od, "MIDAS_200usd_kelly_cap4_v32" + (f"_from{START:%Y%m}" if START else "") + (f"_floor{FLOOR:g}" if FLOOR else "") + ("_tiers" if TIERS else "") + ".html")
    open(fn, "w", encoding="utf8").write(html)
    with open(fn.replace(".html", "_trades.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f); w.writerow(["open_utc", "close_utc", "bot", "lot", "risk_usd", "risk_pct", "r", "pnl_usd", "balance", "dd_pct"])
        for t in path:
            w.writerow([t["open"], t["close"], NAMES[t["bot"]], t["lot"], f"{t['risk_usd']:.2f}", f"{t['risk_pct']:.2f}",
                        f"{t['r']:.3f}", f"{t['pnl']:.2f}", f"{t['bal']:.2f}", f"{t['dd']:.2f}"])
    print(f"final {final:,.0f} mdd {mdd:.1f}% trades {len(tr)} pf {pf:.2f}", [round(v["bust"], 1) for v in mc.values()])
