# PROTOKOL_januari.txt. python uji_januari.py luar <negara4> <merata> | indo <cache> <lama> | bei <harga bei>
import glob, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, AKHIR
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 4 else 0
KL = ("J", "S", "P", "JS")
def saham(a):
    """bulan akhir -> (naik 250, nilai, dekat puncak, hasil H10, hasil BLN)"""
    m, b = baca(a); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]; n = len(b); O = {}
    if n < 330: return m, a[1], O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; ad = [0]*(n+1); bk = [0]*(n+1)
    for i in range(n): ad[i+1] = ad[i]+(w[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5)
    e = [i for i in range(n-1) if T[i][:7] != T[i+1][:7]]
    for q in range(len(e)-1):
        i, z = e[q]-1, e[q+1]
        if i < 255 or ad[i+1]-ad[i-59] < 45 or z-e[q] < 11 or z-e[q] > 26 or bk[z+1] != bk[i-249]: continue
        nl = st.median(w[i-59:i+1])
        if m == "ID" and nl < 1e9: continue
        O[T[i][:7]] = (c[i]/c[i-250]-1, nl, c[i]/max(c[i-249:i+1]), min(3, c[i+11]/c[i+1]-1), min(3, c[z]/c[i+1]-1))
    return m, a[1], O
def nilai(nm, G, ms):
    D = {(k, h): defaultdict(dict) for k in KL for h in (3, 4)}; KJ = {(k, h): [] for k in KL for h in (3, 4)}
    for m in ms:
        B = defaultdict(list); [B[t].append((*v, s)) for s, O in G[m] for t, v in O.items()]
        for t, w in B.items():
            if len(w) < 25: continue
            n = len(w)//5; md = st.median(x[1] for x in w); g = dict(J=sorted(w)[:n], S=sorted(w, key=lambda x: x[1])[:n], P=sorted(w, key=lambda x: x[2])[-n:]); g["JS"] = [x for x in g["J"] if x[1] <= md]
            for k in KL:
                if len(g[k]) < 3: continue
                for h in (3, 4):
                    u = f(x[h] for x in w); D[k, h][t][m] = 100*(f(x[h] for x in g[k])-u)
                    if t[5:] == "12": KJ[k, h] += [(100*(x[h]-u), x[h] > st.median(y[h] for y in w), t) for x in g[k]]
    for h in (3, 4):
        for k in KL:
            X = D[k, h]; J = {t[:4]: f(v.values()) for t, v in sorted(X.items()) if t[5:] == "12"}; L = defaultdict(list); [L[t[:4]].append(f(v.values())) for t, v in X.items() if t[5:] != "12"]
            if len(J) < 5: print(nm, k, "tahun terlalu sedikit", len(J)); continue
            y = list(J.values()); d = [v-f(L[q]) for q, v in J.items() if L[q]]; pr = {m: f([v[m] for t, v in X.items() if t[5:] == "12" and m in v] or [0]) for m in ms}; al = [x for v in L.values() for x in v]; K = KJ[k, h]; u = sorted(x[0] for x in K); q5 = max(1, len(u)//20); hf = len(y)//2
            print(f"{nm:6s} {'H10' if h == 3 else 'BLN'} {k:2s} Januari {f(y):+.2f}% t {tt(y):+.1f} tahun+ {sum(v > 0 for v in y)}/{len(y)} paruh {f(y[:hf]):+.2f}/{f(y[hf:]):+.2f} | bulan lain {f(al):+.2f} beda t {tt(d):+.1f} | bursa+ {sum(v > 0 for v in pr.values())}/{len(pr)} "+(" ".join(f"{m}{v:+.1f}" for m, v in pr.items()) if len(pr) > 1 else " ".join(f"{int(q)+1-2000:02d}:{v:+.0f}" for q, v in J.items()))+f" | menang {100*f(x[1] for x in K):.0f} tengah {st.median(u):+.1f} tanpa 5% terbaik {f(u[:-q5]):+.2f} n {len(u)}")
if __name__ == "__main__":
    md, *a = sys.argv[1:]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], x, "") for x in a for p in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], a[0], "") for p in glob.glob(os.path.join(a[0], "*.csv"))]
    G = defaultdict(list)
    with Pool(3) as p: [G[m].append((k, O)) for m, k, O in p.imap_unordered(saham, A, 8) if O]
    if md == "luar": nilai("long", G, [m for m in ("CA", "CM", "QA", "SR", "SS", "VN") if m in G]); nilai("merata", G, [m for m in ("HK", "KL", "SZ", "TW") if m in G])
    else: nilai(md, G, ["ID"])
