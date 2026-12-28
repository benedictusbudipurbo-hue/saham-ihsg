# PROTOKOL_pencaripasar.txt. python uji_pencaripasar.py <folder indeks> <jkse_rapi.json> naik|turun
import glob, json, os, random, statistics as st, sys
from bisect import bisect_left, insort
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uji_pencari as U
f = st.fmean; tt = U.tt; TB = 3**.5
CIRI = ("naik5", "naik20", "naik60", "naik120", "naik250", "puncak250", "puncak750", "terendah250", "umurpuncak", "gejolak20", "gejolak60", "gejolak20/250", "MA50", "MA50/200", "maks20", "min20", "harinaik60", "naik5th", "dunia20", "dunia250", "kurangdunia60", "kurangdunia250")
def nama(q): return ("Nov-Apr" if q == 44 else "Mei-Okt") if q >= 44 else CIRI[q//2]+(" TINGGI" if q % 2 == 0 else " rendah")
def ciri(b):
    """[(tgl, tutup)] -> {bulan: (18 ciri, hasil 60 hari / None)}"""
    n = len(b); c = [x[1] for x in b]; r = [0]+[c[i]/c[i-1]-1 for i in range(1, n)]; O = {}
    for e in range(1251, n):
        if e+1 < n and b[e][0][:7] == b[e+1][0][:7] or e+1 == n: continue
        i = e-1; x = c[i]; y = c[i-249:i+1]; pk = max(y); R = r[i-19:i+1]
        s20, s60, s250 = st.pstdev(R), st.pstdev(r[i-59:i+1]), st.pstdev(r[i-249:i+1]); m50, m200 = f(c[i-49:i+1]), f(c[i-199:i+1])
        O[b[e][0][:7]] = ([x/c[i-5]-1, x/c[i-20]-1, x/c[i-60]-1, x/c[i-120]-1, x/c[i-250]-1, x/pk, x/max(c[i-749:i+1]), x/min(y), y[::-1].index(pk), s20, s60, s20/s250 if s250 else 0, x/m50, m50/m200, max(R), min(R), sum(q > 0 for q in r[i-59:i+1]), x/c[i-1250]], c[e+60]/c[e]-1 if e+60 < n else None)
    return O
def susun(D):
    """D = {kode: {bulan: (18 ciri, hasil)}} -> {kode: {bulan: (himpunan syarat, hasil)}}"""
    W = defaultdict(dict)
    for k, O in D.items():
        if k == "IHSG": continue
        for t, (C, _) in O.items(): W[t][k] = (C[1], C[2], C[4])
    Q = {}
    for k, O in D.items():
        H = [[] for _ in range(22)]; Q[k] = {}
        for t in sorted(O):
            L = [v for z, v in W[t].items() if z != k]
            if len(L) < 5: continue
            C = O[t][0]; w = [f(v[j] for v in L) for j in range(3)]; C = C+[w[0], w[2], C[2]-w[1], C[4]-w[2]]; S = set()
            for j in range(22):
                h = H[j]
                if len(h) >= 60:
                    p = bisect_left(h, C[j])/len(h)
                    if p >= 2/3: S.add(2*j)
                    elif p < 1/3: S.add(2*j+1)
                insort(h, C[j])
            if len(H[0]) > 60: S.add(44 if t[5:] in ("10", "11", "12", "01", "02", "03") else 45); Q[k][t] = (S, O[t][1])     # beli akhir Okt..Mar = memegang Nov-Apr
    return Q
def panel(Q, ks, a, z, geser=0):
    """-> baris urut bulan: (bulan, awal, akhir), Z[46], Y selisih, M mentah, KD"""
    X = {k: {t: v for t, v in Q[k].items() if a <= t <= z and v[1] is not None} for k in ks}; X = {k: v for k, v in X.items() if len(v) >= 60}
    if geser:
        T = sorted({t for v in X.values() for t in v}); ix = {t: i for i, t in enumerate(T)}
        Y = {k: {t: v[t][1] for t in v} for k, v in X.items()}; X = {k: {t: (s, Y[k][T[(ix[t]+geser) % len(T)]]) for t, (s, _) in v.items() if T[(ix[t]+geser) % len(T)] in Y[k]} for k, v in X.items()}
    X = {k: v for k, v in X.items() if v}      # geseran bisa mengosongkan indeks yang pendek
    mu = {k: f(v[1] for v in X[k].values()) for k in X}; R = sorted((t, k) for k in X for t in X[k]); Z = [0]*46; Yy = []; M = []; KD = []; L = []
    for i, (t, k) in enumerate(R):
        s, h = X[k][t]; Yy.append(max(-.5, min(.5, h-mu[k]))); M.append(h); KD.append(k)
        for q in s: Z[q] |= 1 << i
        if L and L[-1][0] == t: L[-1][2] = i+1
        else: L.append([t, i, i+1])
    return dict(L=L, Z=Z, Y=Yy, M=M, KD=KD)
def rinci(P, x, ar):
    X = []; B = defaultdict(list); M = []
    for t, i, j in P["L"]:
        s = (x >> i) & ((1 << (j-i))-1)
        if not s: continue
        I = [i+q for q in range(j-i) if s >> q & 1]; X.append(100*ar*f(P["Y"][q] for q in I)); M.append(100*f(P["M"][q] for q in I)); [B[P["KD"][q]].append(ar*P["Y"][q]) for q in I]
    if len(X) < 12: return None
    h = len(X)//2; g = [f(v) > 0 for v in B.values() if len(v) >= 5]; return dict(rata=f(X), t=tt(X)/TB, p1=f(X[:h]), p2=f(X[h:]), bulan=len(X), neg=f(g) if g else 0, nneg=len(g), mentah=f(M), naik=100*f(P["M"][q] > 0 for t, i, j in P["L"] for q in range(i, j) if x >> q & 1))
def cari(P, ar):
    L = []; V = [int(1000*(ar*y+.5)) for y in P["Y"]]; S = [sum(1 << i for i, v in enumerate(V) if v >> b & 1) for b in range(10)]
    for a in U.aturan():
        x = U.topeng(P, a); n = x.bit_count()
        if n < 60 or sum((x & s).bit_count() << b for b, s in enumerate(S))/n/10-50 < .8: continue
        r = rinci(P, x, ar)
        if r and r["bulan"] >= 40 and r["rata"] >= 2 and r["t"] >= 3 and min(r["p1"], r["p2"]) > 0 and r["neg"] >= .7: L.append((r["t"], a, r, x))
    L.sort(key=lambda z: -z[0]); K = []
    for t, a, r, x in L:
        if all((x & y).bit_count() <= .5*(x | y).bit_count() for _, _, y in K): K.append((a, r, x))
        if len(K) == 20: break
    return len(L), K
def lolos(u, ar): return bool(u) and u["bulan"] >= 24 and u["rata"] >= 1 and u["t"] >= 2.5 and min(u["p1"], u["p2"]) > 0 and u["neg"] >= .7 and (ar > 0 or u["mentah"] <= 0)
def tulis(r): return f"{r['rata']:+.2f}% t {r['t']:+.1f} paruh {r['p1']:+.1f}/{r['p2']:+.1f} negara {100*r['neg']:.0f}% dari {r['nneg']} | hasil mentah {r['mentah']:+.1f} naik {r['naik']:.0f} dari 100 | bulan {r['bulan']}" if r else "kurang data"
def kerja(a):
    Q, G1, G2, ar, b = a; R = random.Random(b); P = panel(Q, G1, "1985", "2010-12", R.randint(24, 250) if b else 0); E = panel(Q, G2, "2011-01", "2027", R.randint(24, 150) if b else 0); n, K = cari(P, ar); return b, n, [(k, r, rinci(E, U.topeng(E, k), ar)) for k, r, _ in K], (f(P["M"]), f(E["M"]))
if __name__ == "__main__":
    A = {}
    for p in sorted(glob.glob(os.path.join(sys.argv[1], "*.json"))):
        k = os.path.basename(p)[:-5]; d = [x for x in json.load(open(p)) if x[1] and not (k == "_BVSP" and x[0] < "1995")]
        if len(d) >= 2500 and k != "_J203.JO": A[k] = d
    ks = sorted(A); A["IHSG"] = [x for x in json.load(open(sys.argv[2])) if x[1]]; ar = 1 if sys.argv[3] == "naik" else -1
    with Pool(3) as p: D = dict(zip(A, p.map(ciri, A.values(), 1)))
    Q = susun(D); G1, G2 = ks[::2], ks[1::2]
    with Pool(3) as p: R = p.map(kerja, [(Q, G1, G2, ar, b) for b in range(21)], 1)
    print("pencari", len(G1), G1); print("penguji", len(G2), G2); print(sys.argv[3].upper(), "geseran lolos pencari", sorted(x[1] for x in R[1:]), "| geseran yang meloloskan penguji", [sum(lolos(u, ar) for _, _, u in x[2]) for x in R[1:]])
    _, n, K, mu = R[0]; ok = [z for z in K if lolos(z[2], ar)]; print("NYATA lolos pencari", n, "daftar pendek", len(K), "lolos penguji", len(ok), f"| rata-rata biasa 60 hari {100*mu[0]:.1f} / {100*mu[1]:.1f}")
    for k, r, u in K: print(("LOLOS " if (k, r, u) in ok else "      ")+" + ".join(map(nama, k))); print("    cari", tulis(r)); print("    uji ", tulis(u))
    I = panel(Q, ["IHSG"], "1985", "2027")
    for k, r, u in sorted(ok, key=lambda z: -z[2]["t"])[:3]: print("IHSG", " + ".join(map(nama, k))); print("    ", tulis(rinci(I, U.topeng(I, k), ar)))
