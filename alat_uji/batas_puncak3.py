# batas gagal daftar tertinggi 3 tahun. python batas_puncak3.py <cache/tgl> <lama> <bei>
import glob, json, os, random, statistics as st, sys
from collections import Counter
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_puncak3 import dua
f = st.fmean
if __name__ == "__main__":
    C, FL, FB = sys.argv[1:4]; X = []; LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}
    for k in sorted(set(LM) | set(BR)):
        y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
        if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): X.append((k, l+y))
        else: X += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
    with Pool(3) as pl: a = sorted(dua(pl, X, 1e9, "2004")["A"])
    v = [x[1] for x in a]; n = len(v); rd = random.Random(41); print("kejadian", n, "rata", round(100*f(v), 2), "simpangan", round(100*st.stdev(v), 1), "per tahun", dict(sorted(Counter(x[0][:4] for x in a).items())))
    for z in (20, 40, 80, 160):
        w = sorted(f(v[i:i+z]) for i in range(n-z+1)); print(f"{z} kejadian beruntun: 5% terburuk {100*w[int(.05*len(w))]:.1f}% tengah {100*st.median(w):.1f}% negatif {100*f(x < 0 for x in w):.0f}%")
    print("perlu untuk t=2:", round((2*st.stdev(v)/f(v))**2), "kejadian; bila keunggulan separuh:", round((4*st.stdev(v)/f(v))**2))
    # peluang keliru: pola benar (blok 10) dan tanpa keunggulan
    B = [(20, None), (40, None), (80, None)]; BT = {z: sorted(f(v[i:i+z]) for i in range(n-z+1))[int(.05*(n-z+1))] for z, _ in B}
    for nm, ge in (("pola benar", 0), ("tanpa keunggulan", f(v)), ("tertinggal 2%", f(v)+.02)):
        g = 0
        for _ in range(4000):
            s = []
            while len(s) < 80: i = rd.randrange(n-10); s += v[i:i+10]
            g += any(f(s[:z])-ge < BT[z] for z in BT)
        print(nm, "dinyatakan gagal", round(g/40), "%")
