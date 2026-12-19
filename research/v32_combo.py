import csv, datetime as dt, numpy as np, collections
P=lambda s: dt.datetime.strptime(s.replace(".","-"),"%Y-%m-%d %H:%M:%S")
hair=11513.39/12324.8  # swap/commission not in log
v=[dict(o=P(r["open"]),c=P(r["close"]),d=int(r["dir"]),ret=float(r["pnl"])*hair/float(r["bal_before"]),b="v32") for r in csv.DictReader(open(r"C:/Users/MyPC/Desktop/SMC Scalper/backtests/old_v32_full/trades_single.csv"))]
L=[]
for r in csv.DictReader(open(r"C:/Users/MyPC/Desktop/SMC Scalper/backtests/old_live44_full/pass_0.csv")):
    pm=float(r["pnl_money"]); L.append(dict(o=P(r["open_utc"]),c=P(r["close_utc"]),d=1 if r["dir"]=="L" else -1,ret=pm/(float(r["balance_after"])-pm),b="live"))
L.sort(key=lambda x:x["o"])
# overlap
ov=same=0
for t in L:
    hits=[x for x in v if x["o"]<t["c"] and x["c"]>t["o"]]
    if hits: ov+=1; same+=any(h["d"]==t["d"] for h in hits)
print(f"live trades {len(L)}; overlapping a v3.2 trade {ov} ({ov/len(L):.0%}), same dir {same}")
vh=sum((x['c']-x['o']).total_seconds() for x in v)/3600/len(v); lh=sum((x['c']-x['o']).total_seconds() for x in L)/3600/len(L)
print(f"avg hold v32 {vh:.1f}h live {lh:.1f}h")
def agg(ts,key):
    d=collections.defaultdict(float)
    for x in ts: d[key(x["c"])]+=x["ret"]
    return d
for name,key in [("day",lambda c:c.date()),("week",lambda c:c.isocalendar()[:2]),("month",lambda c:(c.year,c.month))]:
    a,b=agg(L,key),agg(v,key); ks=sorted(set(a)|set(b))
    x=np.array([a.get(k,0) for k in ks]); y=np.array([b.get(k,0) for k in ks])
    both=[k for k in ks if k in a and k in b]
    print(f"{name}: corr {np.corrcoef(x,y)[0,1]:+.2f} (periods {len(ks)}, both active {len(both)})")
def sim(kl,kv,start=dt.datetime(2021,1,1)):
    ts=sorted([dict(x,k=kl) for x in L]+[dict(x,k=kv) for x in v if kv>0],key=lambda x:x["c"])
    E=5000;pk=E;dd=0;mon=collections.defaultdict(lambda:[None,None])
    for x in ts:
        if x["k"]==0: continue
        E*=1+x["ret"]*x["k"];pk=max(pk,E);dd=max(dd,1-E/pk)
        m=(x["c"].year,x["c"].month); mon[m][1]=E
    yrs=(dt.datetime(2026,12,13)-start).days/365.25
    # worst month by month-end equity change
    ms=sorted(mon); prev=5000; worst=0
    for m in ms: worst=min(worst,mon[m][1]/prev-1); prev=mon[m][1]
    yr=collections.Counter(); 
    return E,(E/5000)**(1/yrs)-1,dd,worst
print("\nscenario            final     CAGR   maxDD  worstMonth  CAGR/DD")
for nm,kl,kv in [("live only",1,0),("v3.2 only (2%)",0,1),("live + v3.2 @0.5%",1,.25),("live + v3.2 @1%",1,.5),("live + v3.2 @2%",1,1),("live 1.5x alone",1.5,0)]:
    E,c,d,w=sim(kl,kv); print(f"{nm:18s} {E:9.0f} {c:6.1%} {d:6.1%} {w:8.1%}   {c/d:5.2f}")
# yearly
print("\nyear  live%  v32%")
for y in range(2021,2027):
    a=np.prod([1+x["ret"] for x in L if x["c"].year==y])-1; b=np.prod([1+x["ret"] for x in v if x["c"].year==y])-1
    print(y,f"{a:+.0%} {b:+.0%}")
