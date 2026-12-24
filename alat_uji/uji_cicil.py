# PROTOKOL_cicil.txt. python uji_cicil.py ambil <cache> <lama> <jkse_lama> <keluaran.json>   lalu   python uji_cicil.py <keluaran.json>
import glob, json, math, os, statistics as st, sys
from datetime import datetime, timedelta, timezone
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
if __name__ == "__main__":
    if sys.argv[1] == "ambil":
        import uji_hemat as UH
        C, FL, J, OUT = sys.argv[2:6]; UH.VS = ("V0",); W = timezone(timedelta(hours=7)); q = json.load(open(J))["chart"]["result"][0]
        I = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): x for t, x in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if x}; I = {t: x for t, x in I.items() if t > "1998-07"}; ma = max(I); I.update({x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c") and x["t"] > ma}); B = []
        LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): B.append((k, l+y))
            else: B += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
        _, R = UH.negara(("Indonesia", B, I, True, "2004")); json.dump([o for o, _ in R["V0"]], open(OUT, "w")); print([len(o) for o, _ in R["V0"]]); sys.exit()
    D = json.load(open(sys.argv[1])); H = 24; bg = 1.04**(1/12); p10 = lambda q: sorted(q)[len(q)//10]
    for g, o in enumerate(D[:1]):
        z = [x[5] for x in o]; print("masa tegang terpisah (geseran 0, jeda >3 bulan digabung):", sum(1 for i in range(len(z)) if z[i] and not any(z[max(0, i-3):i])), "| bulan awal tegang", sum(z[:len(z)-H+1]), "dari", len(z)-H+1)
    for nm, j in (("P dekat puncak", 1), ("R rata-rata likuid", 2)):
        O = []
        for o in D:
            r = [math.exp(x[j]) for x in o]
            for a in range(len(r)-H+1):
                w = {}
                for n in (1, 3, 6, 12):
                    s, k, lo = 0.0, 1.0, 1.0
                    for m in range(H):
                        if m < n: b = k/(n-m); s += b; k -= b
                        s *= r[a+m]; k *= bg; lo = min(lo, s+k)
                    w[n] = (100*(s+k-1), 100*(lo-1))
                O.append((o[a][0], o[a][5], w))
        for lb, tg in (("TEGANG", True), ("biasa", False)):
            for ms, f in (("semua", lambda t: True), ("s.d. 2014", lambda t: t < "2015"), ("sejak 2015", lambda t: t >= "2015")):
                Q = [x for x in O if x[1] == tg and f(x[0])]
                if len(Q) < 20: print(nm, lb, ms, "hanya", len(Q)); continue
                print(f"{nm} | awal {lb} {ms} n={len(Q)}")
                for n in (1, 3, 6, 12): v = [x[2][n] for x in Q]; print(f"   {'sekaligus' if n == 1 else f'cicil {n:2d}'}: tengah {st.median(x[0] for x in v):+5.0f} 10% terburuk {p10([x[0] for x in v]):+4.0f} rugi {100*st.fmean(x[0] < 0 for x in v):3.0f}% nilai terendah {st.median(x[1] for x in v):4.0f} (10% terburuk {p10([x[1] for x in v]):4.0f})" + ("" if n == 1 else f" | menang atas sekaligus {100*st.fmean(x[2][n][0] > x[2][1][0] for x in Q):3.0f}%"))
