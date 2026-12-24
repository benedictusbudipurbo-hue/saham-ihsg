# PROTOKOL_rupiah.txt. python uji_rupiah.py <cache> <jkse_lama.json>
import bisect, json, os, random, statistics as st, sys
from datetime import datetime, timedelta, timezone
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_portofolio import tegang
C, J = sys.argv[1:3]; W = timezone(timedelta(hours=7)); r = json.load(open(J))["chart"]["result"][0]
D = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): x for t, x in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if x}
D.update({x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c") and x["t"] > max(D)})
T = sorted(D); c = [D[t] for t in T]; n = len(T); z = tegang(c); u = json.load(open(os.path.join(C, "MAKRO_usd.json"))); ut = [x[0] for x in u]
uv = [x[1] for x in u]; uv = [st.median(uv[max(0, i-1):i+2]) if abs(uv[i]/uv[i-1]-1) > .04 and i else uv[i] for i in range(len(uv))]   # data rusak sehari
a0 = bisect.bisect_left(T, "2010-05-01"); K = list(range(a0, n)); f = {i: uv[bisect.bisect_left(ut, T[i])-1] for i in range(bisect.bisect_left(T, "2010-01-08"), n)}
R = {w: [f[i]/f[i-w]-1 for i in K] for w in (20, 60)}
pul = [None]*n                                       # kembali biasa dalam 60 hari
mul = [i for i in range(270, n-9) if not any(z[i:i+10])]
for i in K:
    if z[i] and i+70 < n: q = bisect.bisect_right(mul, i); pul[i] = q < len(mul) and mul[q] <= i+60
MS = (("2010-17", "2010", "2018"), ("2018-26", "2018", "2027"), ("semua", "2010", "2027"))
def y(i, h): return (float(pul[i]) if pul[i] is not None else None) if h == "biasa" else (c[i+h]/c[i]-1 if i+h < n else None)
print("hari", len(K), T[K[0]], T[-1], "| hari tegang", sum(z[i] for i in K), "| kini: USD/IDR 20h", f"{100*R[20][-1]:+.1f}%", "60h", f"{100*R[60][-1]:+.1f}%", "tegang", z[-1])
rd = random.Random(7); GS = [rd.randrange(250, len(K)-250) for _ in range(500)]
for nm, tg in (("RA hari tegang", True), ("RB semua hari", False)):
    for w in (60, 20):
        for h in (("biasa", 20, 60, 120) if tg else (20, 60, 120)):
            o = []
            for lb, a, b in MS:
                I = [(j, v) for j, i in enumerate(K) if a <= T[i] < b and (z[i] or not tg) and (v := y(i, h)) is not None]
                def sel(g):
                    k = [v for j, v in I if R[w][(j+g) % len(K)] <= 0]; m = [v for j, v in I if R[w][(j+g) % len(K)] > 0]
                    return (st.fmean(k)-st.fmean(m), k, m) if len(k) > 9 and len(m) > 9 else (0, k, m)
                d, k, m = sel(0); ac = [sel(g)[0] for g in GS]
                o.append(f"{lb}: tak melemah {100*st.fmean(k) if k else 0:+.1f} (n{len(k)}) melemah {100*st.fmean(m) if m else 0:+.1f} (n{len(m)}) kalahkan {100*sum(x < d for x in ac)/500:.0f}%")
            print(f"{nm} jendela {w} -> {h}: " + " | ".join(o))
def kor(a, b): return st.correlation(a, b)
for lb, a, b in MS:
    I = [i for i in K[::20] if a <= T[i] < b and i+20 < n and i-20 in f]; ri = [c[i]/c[i-20]-1 for i in I]; ru = [f[i]/f[i-20]-1 for i in I]; ni = [c[i+20]/c[i]-1 for i in I]; nu = [f[i+20]/f[i]-1 for i in I]
    print("RC", lb, f"n{len(I)} sama waktu {kor(ri, ru):+.2f} | rupiah lalu->IHSG {kor(ru, ni):+.2f} | IHSG lalu->rupiah {kor(ri, nu):+.2f}")
ep = []; i = a0
while i < n:
    if z[i]:
        j = i; last = i
        while j < n and j-last <= 10:
            if z[j]: last = j
            j += 1
        if last-i >= 19: ep.append((i, last))
        i = j
    else: i += 1
for a, b in ep:
    lo = min(range(a, b+1), key=lambda k: c[k]); up = max(range(a, b+1), key=lambda k: f[k]); print("RD", T[a], "->", T[b], f"{b-a+1}h | dasar IHSG {T[lo]} | puncak USD/IDR {T[up]} ({lo-up:+d} hari: + = rupiah lebih dulu) | IHSG 60h sejak puncak USD", f"{100*(c[up+60]/c[up]-1):+.0f}%" if up+60 < n else "-", "| USD/IDR selama tegang", f"{100*(f[b]/f[a]-1):+.1f}%")
