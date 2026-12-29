# PROTOKOL_pencari.txt
# python uji_pencari.py panel <keluar.pkl> luar <folder...> | indo <cache> <lama> | bei <harga bei>
# python uji_pencari.py cari <panel luar.pkl> <aturan.json> [benih kocok]
# python uji_pencari.py uji <panel.pkl> <aturan.json> [n]
import glob, itertools, json, os, pickle, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, AKHIR
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 4 and st.stdev(d) else 0
CIRI = ("naik5", "naik20", "naik60", "naik120", "naik250x20", "puncak250", "puncak750", "terendah250", "umurpuncak", "gejolak20", "gejolak60", "gejolak250", "gejolak20/250", "maks20", "min20", "harinaik60", "menceng60", "transaksi20/250", "transaksi5/60", "besartransaksi", "MA50", "MA50/200")
CR = ("CA", "QA", "VN", "HK", "SZ"); UJ = ("CM", "SR", "SS", "KL", "TW"); BIT = 12; BUANG = os.environ.get("BUANG") == "1"; TURUN = os.environ.get("TURUN") == "1"; HARI = int(os.environ.get("HARI", 60)); TB = max(1, HARI/20)**.5; TU = 2.5 if HARI == 60 else 3.0     # putaran 130-131
TC, KBC, KBU, KASAR = 3, 4, 4, None      # t pencari, bursa positif pencari / penguji, saringan kasar (putaran 140 mengubahnya)
MINC, MINU = 2, 1       # syarat selisih pencari / penguji (putaran 136 mengubahnya)
def saham(a):
    """-> bursa, [(bulan, 22 ciri, hasil 60 hari)], {tanggal: tutup} jarang untuk pasar"""
    m, b = baca(a); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]; n = len(b); O = []
    if n < 330: return m, O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; r = [0.0]+[c[i]/c[i-1]-1 for i in range(1, n)]; ad = [0]*(n+1); bk = [0]*(n+1); C = [0.0]*(n+1); W = [0.0]*(n+1)
    for i in range(n): ad[i+1] = ad[i]+(w[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5); C[i+1] = C[i]+c[i]; W[i+1] = W[i]+w[i]
    ma = lambda i, k: (C[i+1]-C[i+1-k])/k; tr = lambda i, k: (W[i+1]-W[i+1-k])/k
    for e in range(256, n-HARI):
        if T[e][:7] == T[e+1][:7]: continue
        i = e-1
        if ad[i+1]-ad[i-59] < 45 or bk[e+HARI+1] != bk[i-249]: continue
        if m == "ID" and st.median(w[i-59:i+1]) < 1e9: continue
        y = c[i-249:i+1]; pk = max(y); x = c[i]; r20 = r[i-19:i+1]; r60 = r[i-59:i+1]; s20, s60, s250 = st.pstdev(r20), st.pstdev(r60), st.pstdev(r[i-248:i+1]); mr = f(r60)
        O.append((T[e][:7], (x/c[i-5], x/c[i-20], x/c[i-60], x/c[i-120], c[i-20]/c[i-250], x/pk, x/max(c[max(0, i-749):i+1]), x/min(y), y[::-1].index(pk), s20, s60, s250, s20/s250 if s250 else 0, max(r20), min(r20), sum(q > 0 for q in r60), sum((q-mr)**3 for q in r60)/60/s60**3 if s60 else 0, tr(i, 20)/tr(i, 250) if tr(i, 250) else 0, tr(i, 5)/tr(i, 60) if tr(i, 60) else 0, tr(i, 60), x/ma(i, 50), ma(i, 50)/ma(i, 200)), c[e+HARI]/c[e]-1))
    return m, O
def susun(G):
    """-> panel: baris urut bursa, bulan. L = [(bursa, bulan, awal, akhir)], tanda[46] = bilangan bit, hasil selisih, dekat puncak 20%"""
    L = []; Y = []; KD = []; Z = [[] for _ in range(46)]; DP = []; n0 = 0
    for m in sorted(G):
        B = defaultdict(list); [B[t].append((x, h)) for O in G[m] for t, x, h in O]; lv = {}; v = 1.0; bl = sorted(B)
        for t in bl:            # keadaan pasar: indeks rata-rata kenaikan 20 hari per bulan, dibanding rata-rata 10 bulan terakhir (= +-200 hari)
            v *= f(min(3, q[0][1]) for q in B[t]); lv[t] = v
        for z, t in enumerate(bl):
            w = B[t]
            if BUANG: w = sorted(w, key=lambda q: q[0][19])[len(w)//3:]      # putaran 128: tanpa sepertiga tersepi
            n = len(w)
            if n < 25 or z < 10: continue
            u = f(min(3, h) for _, h in w); Y += [max(-1, min(1.5, h-u)) for _, h in w]; KD += [q[0][22] if len(q[0]) > 22 else None for q in w]
            for j in range(22):
                o = sorted(range(n), key=lambda q: (w[q][0][j], q)); k = n//3; Z[2*j] += [n0+q for q in o[n-k:]]; Z[2*j+1] += [n0+q for q in o[:k]]
                if j == 5: DP += [n0+q for q in o[n-n//5:]]
            Z[44 if lv[t] >= f(lv[s] for s in bl[z-9:z+1]) else 45] += range(n0, n0+n); L.append((m, t, n0, n0+n)); n0 += n
    def bit(I):
        a = bytearray(n0//8+1)
        for q in I: a[q >> 3] |= 1 << (q & 7)
        return int.from_bytes(a, "little")
    return dict(L=L, Y=Y, Z=[bit(z) for z in Z], DP=bit(DP), n=n0, KD=KD)
def muat(p):
    P = pickle.load(open(p, "rb"))
    if TURUN: P["Y"] = [-max(-1, min(1, y)) for y in P["Y"]]; P["DP"] = P["Z"][11]     # putaran 129: tanda dibalik; pembanding = sepertiga terjauh dari puncak
    return P
nama = lambda q: ("pasar NAIK" if q == 44 else "pasar TURUN") if q >= 44 else CIRI[q//2]+(" TINGGI" if q % 2 == 0 else " rendah")
def aturan():
    for k in (1, 2, 3):
        for a in itertools.combinations(range(46), k):
            if len({q//2 for q in a}) == k: yield a
def topeng(P, a):
    x = P["Z"][a[0]]
    for q in a[1:]: x &= P["Z"][q]
    return x
def rinci(P, x, ms):
    """nilai lengkap satu himpunan saham pada bursa ms"""
    X = defaultdict(dict); D = defaultdict(dict); A = []
    for m, t, i, j in P["L"]:
        if m not in ms: continue
        s = (x >> i) & ((1 << (j-i))-1)
        if s.bit_count() < 3: continue
        g = [P["Y"][i+q] for q in range(j-i) if s >> q & 1]; d = (P["DP"] >> i) & ((1 << (j-i))-1); X[t][m] = 100*f(g); D[t][m] = 100*f(P["Y"][i+q] for q in range(j-i) if d >> q & 1); A += g
    if len(X) < (40 if ms == ("ID",) else 60): return None
    bl = sorted(X); y = [f(X[t].values()) for t in bl]; h = len(y)//2; d = [f(D[t].values()) for t in bl]; pr = {m: f(v[m] for v in X.values() if m in v) for m in ms if any(m in v for v in X.values())}
    A.sort(); return dict(rata=f(y), t=tt(y)/TB, p1=f(y[:h]), p2=f(y[h:]), pr=pr, dp=f(d), tdp=tt([a-b for a, b in zip(y, d)])/TB, n=len(A), bulan=len(bl), tengah=100*st.median(A), menang=100*f(q > 0 for q in A), tanpa5=100*f(A[:-max(1, len(A)//20)]))
def tulis(r): return f"{r['rata']:+.2f}% t {r['t']:+.1f} paruh {r['p1']:+.1f}/{r['p2']:+.1f} | dekat puncak {r['dp']:+.2f} beda t {r['tdp']:+.1f} | "+" ".join(f"{m}{v:+.1f}" for m, v in r["pr"].items())+f" | menang {r['menang']:.0f} tengah {r['tengah']:+.1f} tanpa 5% terbaik {r['tanpa5']:+.1f} n {r['n']} bulan {r['bulan']}"
def cari(P):
    rg = sum(((1 << j)-(1 << i)) for m, t, i, j in P["L"] if m in CR); q = [int(1000*(y+1)) for y in P["Y"]]; S = []
    for b in range(BIT):
        a = bytearray(P["n"]//8+1)
        for i, v in enumerate(q):
            if v >> b & 1: a[i >> 3] |= 1 << (i & 7)
        S.append(int.from_bytes(a, "little"))
    H = []; nA = 0
    for a in aturan():
        nA += 1; x = topeng(P, a) & rg; n = x.bit_count()
        if n < 400: continue
        mu = sum((x & s).bit_count() << b for b, s in enumerate(S))/n/10-100
        if mu > (KASAR if KASAR else .8 if HARI == 20 else 3 if HARI == 250 and TURUN else 1.2): H.append((mu, a))      # saringan kasar per saham; syarat sesungguhnya per bulan di bawah
    L = []
    for mu, a in H:
        r = rinci(P, topeng(P, a), CR)
        if r and r["rata"] >= MINC and r["t"] >= TC and min(r["p1"], r["p2"]) > 0 and sum(v > 0 for v in r["pr"].values()) >= KBC: L.append((r["t"], a, r))
    L.sort(key=lambda z: -z[0]); K = []
    for t, a, r in L:
        x = topeng(P, a) & rg
        if all((x & y).bit_count() <= .5*(x | y).bit_count() for _, _, y in K): K.append((a, r, x))
        if len(K) == 20: break
    return nA, len(H), len(L), K
def lolos(r): return bool(r) and r["t"] >= TU and r["rata"] >= MINU and min(r["p1"], r["p2"]) > 0 and sum(v > 0 for v in r["pr"].values()) >= KBU and r["rata"] > r["dp"]
def putar(a):
    p, benih = a; P = muat(p)
    if benih:
        R = random.Random(benih)
        for m, t, i, j in P["L"]: z = P["Y"][i:j]; R.shuffle(z); P["Y"][i:j] = z
    nA, nH, nL, K = cari(P); return benih, nA, nH, nL, [(k, r, rinci(P, topeng(P, k), UJ)) for k, r, _ in K]
if __name__ == "__main__":
    md, p, *a = sys.argv[1:]
    if md == "panel":
        jn, *a = a
        if jn == "luar": A = [(jn, os.path.basename(q)[2:-5], x, "") for x in a for q in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(q).startswith("s__")]
        elif jn == "indo": A = [(jn, k, a[0], a[1]) for k in sorted({os.path.basename(q)[:-5] for q in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(q)[:-10] for q in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in q})]
        else: A = [(jn, os.path.basename(q)[:-4], a[0], "") for q in sorted(glob.glob(os.path.join(a[0], "*.csv")))]
        G = defaultdict(list)
        with Pool(3) as q: [G[m].append(O) for m, O in q.imap(saham, A, 8) if O]
        P = susun(G); pickle.dump(P, open(p, "wb")); print("panel", P["n"], "baris", len(P["L"]), "bursa-bulan")
    elif md == "cari":
        with Pool(2) as q: H = q.map(putar, [(p, b) for b in range(4)], 1)
        for b, nA, nH, nL, K in H:
            ok = [z for z in K if lolos(z[2])]; print(f"{'NYATA' if not b else 'KOCOK '+str(b)}: aturan {nA}, saringan kasar {nH}, lolos pencari {nL}, daftar pendek {len(K)}, lolos penguji {len(ok)}")
            if b: continue
            for k, r, u in K: print(("LOLOS " if lolos(u) else "      ")+" + ".join(nama(q) for q in k)); print("   cari", tulis(r)); print("   uji ", tulis(u) if u else "kurang data")
            json.dump([k for k, r, u in sorted(ok, key=lambda z: -z[2]["t"])[:3]], open(a[0], "w"))
    else:
        P = muat(p)
        for k in json.load(open(a[0])): r = rinci(P, topeng(P, k), ("ID",)); print(" + ".join(nama(q) for q in k)); print("  ", tulis(r) if r else "kurang data")
