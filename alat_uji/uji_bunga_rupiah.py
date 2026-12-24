# PROTOKOL_rupiah.txt RE. python uji_bunga_rupiah.py <cache> <jkse_lama.json>
import bisect, csv, json, os, random, statistics as st, sys
from datetime import date, datetime, timedelta, timezone
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_portofolio import tegang
C, J = sys.argv[1:3]; W = timezone(timedelta(hours=7)); r = json.load(open(J))["chart"]["result"][0]
D = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): x for t, x in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if x}
D.update({x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c") and x["t"] > max(D)})
T = sorted(D); c = [D[t] for t in T]; n = len(T); z = tegang(c); u = json.load(open(os.path.join(C, "MAKRO_usd.json"))); ut = [x[0] for x in u]; uv = [x[1] for x in u]
B = {}
for x in csv.DictReader(open(os.path.join(A, "..", "suku_bunga.csv"), encoding="utf-8")): B.setdefault(x["bank"], []).append((x["tanggal"], float(x["suku_bunga"])))
def arah(bk, t):
    L = B[bk]; o = None
    for (a, p), (b, q) in zip(L, L[1:]):
        if b < t and p != q: o = (b, q > p)
    return None if not o or (date.fromisoformat(t)-date.fromisoformat(o[0])).days > 250 else ("naik" if o[1] else "turun")
K = [i for i in range(bisect.bisect_left(T, "2010-08-01"), n, 5)]; f = lambda i: uv[bisect.bisect_left(ut, T[i])-1]
bi = [arah("BI", T[i]) for i in K]; fe = [arah("FED", T[i]) for i in K]; ru = [f(i)/f(i-60)-1 for i in K]; mul = [i for i in range(270, n-9) if not any(z[i:i+10])]
def y(i, h):
    if h != "biasa": return c[i+h]/c[i]-1 if i+h < n else None
    if not z[i] or i+70 >= n: return None
    q = bisect.bisect_right(mul, i); return float(q < len(mul) and mul[q] <= i+60)
gb = [("ya" if b == "turun" and r <= 0 else "tidak" if b == "naik" and r > 0 else None) for b, r in zip(bi, ru)]
rd = random.Random(3); G = [rd.randrange(50, len(K)-50) for _ in range(500)]; MS = (("2010-17", "2010", "2018"), ("2018-26", "2018", "2027"), ("semua", "2010", "2027"))
def ep(L): return sum(1 for a, b in zip([-99]+L, L) if b-a > 12)        # kelompok terpisah > 60 hari bursa
print("kini BI", bi[-1], "Fed", fe[-1], "rupiah 60h", f"{100*ru[-1]:+.1f}%")
for nm, S_, ba, bu in (("BI turun vs naik", bi, "turun", "naik"), ("Fed turun vs naik", fe, "turun", "naik"), ("BI turun+rupiah kuat vs BI naik+rupiah lemah", gb, "ya", "tidak")):
    for tg in (True, False):
        for h in (("biasa", 60, 120) if tg else (60, 120)):
            o = []
            for lb, a, b in MS:
                I = [(j, v) for j, i in enumerate(K) if a <= T[i] < b and (z[i] or not tg) and (v := y(i, h)) is not None]
                def sel(g):
                    k = [(j, v) for j, v in I if S_[(j+g) % len(K)] == ba]; m = [(j, v) for j, v in I if S_[(j+g) % len(K)] == bu]
                    return (st.fmean(v for _, v in k)-st.fmean(v for _, v in m) if len(k) > 4 and len(m) > 4 else None), k, m
                d, k, m = sel(0); ac = [x for g in G if (x := sel(g)[0]) is not None]; p = lambda L: f"{100*st.fmean(v for _, v in L):+.1f} (n{len(L)}/{ep([j for j, _ in L])} episode)" if L else "-"
                o.append(f"{lb}: {p(k)} vs {p(m)}" + (f" kalahkan {100*sum(x < d for x in ac)/len(ac):.0f}%" if d is not None and ac else ""))
            print(f"{nm} [{'tegang' if tg else 'semua hari'}] -> {h}: " + " | ".join(o))
