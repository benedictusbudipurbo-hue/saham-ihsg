# PROTOKOL_poles.txt. python uji_poles.py luar <negara4> <merata> | indo <cache> <lama> | bei <harga bei>
import glob, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, AKHIR
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 4 else 0
def saham(a):
    """bulan -> (naik 60 hari s.d. T-6, hasil T-5..T, hasil T..T+5)"""
    m, b = baca(a); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]; n = len(b); O = {}
    if n < 200: return m, a[1], O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; ad = [0]*(n+1); bk = [0]*(n+1)
    for i in range(n): ad[i+1] = ad[i]+(w[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5)
    for e in range(70, n-5):
        if T[e][:7] == T[e+1][:7]: continue
        i = e-6
        if ad[i+1]-ad[i-59] < 45 or bk[e+6] != bk[i-59] or T[e+5][:7] != T[e+1][:7] or T[i][:7] != T[e][:7]: continue
        if m == "ID" and st.median(w[i-59:i+1]) < 1e9: continue
        O[T[e][:7]] = (c[i]/c[i-60]-1, min(2, c[e]/c[e-5]-1), min(2, c[e+5]/c[e]-1))
    return m, a[1], O
def nilai(nm, G, ms):
    X = [defaultdict(dict) for _ in range(4)]; KJ = [[] for _ in range(4)]
    for m in ms:
        B = defaultdict(list); [B[t].append(v) for _, O in G[m] for t, v in O.items()]
        for t, w in B.items():
            if len(w) < 25: continue
            w.sort(); n = len(w)//5
            for q, (g, h) in enumerate(((w[-n:], 1), (w[-n:], 2), (w[:n], 1), (w[:n], 2))):
                u = f(x[h] for x in w); X[q][t][m] = 100*(f(x[h] for x in g)-u)
                if t[5:] in ("03", "06", "09", "12"): KJ[q] += [100*(x[h]-u) for x in g]
    for q, nk in enumerate(("P1 NAIK sebelum", "P2 NAIK sesudah", "P3 JATUH sebelum", "P4 JATUH sesudah")):
        K = [(t, f(v.values())) for t, v in sorted(X[q].items()) if t[5:] in ("03", "06", "09", "12")]; L = [f(v.values()) for t, v in X[q].items() if t[5:] not in ("03", "06", "09", "12")]
        if len(K) < 8: print(nm, nk, "kuartal terlalu sedikit", len(K)); continue
        y = [v for _, v in K]; h = len(y)//2; b = (f(y)-f(L))/(st.variance(y)/len(y)+st.variance(L)/len(L))**.5; pr = {m: f([v[m] for t, v in X[q].items() if t[5:] in ("03", "06", "09", "12") and m in v] or [0]) for m in ms}
        print(f"{nm} {nk:17s} kuartal {f(y):+.2f}% t {tt(y):+.1f} paruh {f(y[:h]):+.2f}/{f(y[h:]):+.2f} | bulan biasa {f(L):+.2f} t {tt(L):+.1f} beda t {b:+.1f} | bursa+ {sum(v > 0 for v in pr.values())}/{len(pr)} "+(" ".join(f"{m}{v:+.1f}" for m, v in pr.items()) if len(pr) > 1 else "")+" | "+" ".join(f"{int(z)}:{f(v for t, v in K if t[5:] == z):+.2f}" for z in ("03", "06", "09", "12"))+f" | tengah saham {st.median(KJ[q]):+.1f} n {len(y)}")
if __name__ == "__main__":
    md, *a = sys.argv[1:]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], x, "") for x in a for p in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], a[0], "") for p in glob.glob(os.path.join(a[0], "*.csv"))]
    G = defaultdict(list)
    with Pool(3) as p: [G[m].append((k, O)) for m, k, O in p.imap_unordered(saham, A, 8) if O]
    if md == "luar": nilai("semua", G, sorted(G)); nilai("long", G, [m for m in ("CA", "CM", "QA", "SR", "SS", "VN") if m in G])
    else: nilai(md, G, ["ID"])
