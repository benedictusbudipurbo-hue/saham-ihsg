# PROTOKOL_peganglama.txt. python uji_peganglama.py luar <negara4> <merata> | indo <cache> <lama> | bei <harga bei>
import glob, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, AKHIR
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 4 and st.stdev(d) else 0
HH = (1, 3, 6, 12); SISI = float(os.environ.get("BIAYA", .005))
def bursa(a):
    """-> (bursa, {bulan: ({H: (kelebihan kotor, perputaran)}, {umur: kelebihan})})"""
    m, A = a; B = {}; C = defaultdict(int); ak = AKHIR.get(m, "9")
    for x in A:
        b = [q for q in baca(x)[1] if q[0] <= ak]
        if len(b) >= 330:
            B[x[1]] = b
            for q in b: C[q[0]] += q[2] > 0
    K = sorted(t for t, n in C.items() if n >= 10); nk = len(K); D = {}
    for x, b in B.items():
        T = [q[0] for q in b]; c = []; w = []; ad = [0]; bk = [0]; j = -1
        for i, t in enumerate(K):
            while j+1 < len(b) and T[j+1] <= t: j += 1
            c.append(b[j][1] if j >= 0 else None); v = b[j][1]*b[j][2] if j >= 0 and T[j] == t else 0; w.append(v); ad.append(ad[-1]+(v > 0))
            bk.append(bk[-1]+(i > 0 and c[i-1] is not None and not .4 <= c[i]/c[i-1] <= 2.5))
        D[x] = (c, w, ad, bk)
    E = [e for e in range(nk-1) if K[e][:7] != K[e+1][:7]]; angk = []; O = {}; lama = {h: {} for h in HH}
    for z, e in enumerate(E[:-1]):
        i = e-1; L = [] if i < 250 else [x for x, d in D.items() if d[0][i-249] is not None and d[2][i+1]-d[2][i-59] >= 45 and d[3][i+1] == d[3][i-248] and not (m == "ID" and st.median(d[1][i-59:i+1]) < 1e9)]
        if len(L) < 25: angk = []; lama = {h: {} for h in HH}; continue
        P = {x: D[x][0][i]/max(D[x][0][i-249:i+1]) for x in L}; angk.append(sorted(L, key=lambda x: -P[x])[:len(L)//5])
        e2 = E[z+1]
        def r(x): c, _, _, bk = D[x]; return 0.0 if bk[e2+1] != bk[e+1] else min(2, c[e2]/c[e]-1)
        u = f(r(x) for x in L)
        if len(angk) < max(HH): continue
        um = {k+1: 100*(f(r(x) for x in angk[-1-k])-u) for k in range(max(HH))}; g = {}
        for h in HH:
            W = defaultdict(float)
            for q in angk[-h:]:
                for x in q: W[x] += 1/h/len(q)
            tr = sum(abs(W.get(x, 0)-lama[h].get(x, 0)) for x in set(W) | set(lama[h])) if lama[h] else None; lama[h] = dict(W)
            g[h] = (100*(sum(b*r(x) for x, b in W.items())-u), tr)
        if g[1][1] is not None: O[K[e][:7]] = (g, um)
    return m, O
def lapor(nm, G, ms):
    bs = lambda v: v[0]-100*SISI*v[1]; bl = sorted({t for m in ms for t in G[m]}); X = {}
    for h in HH:
        kt = [f(G[m][t][0][h][0] for m in ms if t in G[m]) for t in bl]; by = [f(bs(G[m][t][0][h]) for m in ms if t in G[m]) for t in bl]; q = len(bl)//2
        pr = {m: f(bs(v[0][h]) for v in G[m].values()) for m in ms if G[m]}; X[h] = pr; pt = f(G[m][t][0][h][1] for m in ms for t in G[m])
        print(f"{nm:5s} pegang {h:2d} bln: kotor {f(kt):+.2f}%/bln t {tt(kt):+.1f} | ganti {100*pt:.0f}%/bln | BERSIH {f(by):+.2f} t {tt(by):+.1f} paruh {f(by[:q]):+.2f}/{f(by[q:]):+.2f} | bursa+ {sum(v > 0 for v in pr.values())}/{len(pr)} lebih baik dari 1 bln {sum(v > X[1][m] for m, v in pr.items())}/{len(pr)} | "+" ".join(f"{m}{v:+.2f}" for m, v in pr.items())+f" | bulan {len(bl)}")
    print(f"{nm:5s} menurut umur (bulan ke-): "+" ".join(f"{k}:{f(f(G[m][t][1][k] for m in ms if t in G[m]) for t in bl):+.2f}" for k in range(1, max(HH)+1)))
if __name__ == "__main__":
    md, *a = sys.argv[1:]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], x, "") for x in a for p in sorted(glob.glob(os.path.join(x, "s_*.json"))) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], a[0], "") for p in sorted(glob.glob(os.path.join(a[0], "*.csv")))]
    G = defaultdict(list); [G[x[1].rsplit(".", 1)[-1] if md == "luar" else "ID"].append(x) for x in A]
    with Pool(3) as p: H = dict(p.imap_unordered(bursa, sorted(G.items(), key=lambda z: -len(z[1]))))
    if md == "luar": lapor("semua", H, sorted(H)); lapor("long", H, [m for m in ("CA", "CM", "QA", "SR", "SS", "VN") if m in H])
    else: lapor(md, H, ["ID"])
