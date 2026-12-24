# PROTOKOL_akurasi2.txt. python alat_uji/uji_akurasi2.py cache/<tgl> -> uji_akurasi2.json
import bisect, csv, glob, json, math, os, statistics as st, sys
from multiprocessing import Pool
from operator import mul
AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, AKAR)
HS = (1, 5, 20)
C13 = ["r1", "r5", "r20", "r60", "mom12", "dd52", "vol60", "posisi", "volx", "ma50", "ma200", "nilai", "harga"]
C25 = C13+["r2", "sr5", "sr20", "maks20", "volr", "diam", "beta", "celah", "dp20", "dd20", "trx", "kemenc"]
def bar(p):
    try: return [x for x in json.load(open(p)) if x.get("c") and x.get("h") and x.get("l")]
    except Exception: return []
def satu(a):
    p, tgl, IH = a; b = bar(p); n = len(b)
    if n < 300: return []
    k = os.path.basename(p)[:-10]; c = [x["c"] for x in b]; nl = [(x.get("v") or 0)*x["c"] for x in b]; g = [0]+[c[i]/c[i-1]-1 for i in range(1, n)]; m = [IH.get(x["t"], 0) for x in b]; out = []
    for i in range(260, n-1):
        t = b[i]["t"]; v = b[i].get("v") or 0
        if t not in tgl or not v or abs(g[i]) >= .35: continue
        med = st.median(nl[i-59:i+1])
        if med < 1e9: continue
        G = g[i-59:i+1]; sg = st.pstdev(G)
        if not sg: continue
        h, l = b[i]["h"], b[i]["l"]; v20 = sum((x.get("v") or 0) for x in b[i-19:i+1])/20; mu = st.fmean(G)
        g2, m2 = g[i-119:i+1], m[i-119:i+1]; mm = st.fmean(m2); gg = st.fmean(g2); vm = sum((q-mm)**2 for q in m2); o = b[i].get("o") or c[i-1]
        f = [g[i], c[i]/c[i-5]-1, c[i]/c[i-20]-1, c[i]/c[i-60]-1, c[i-20]/c[i-250]-1, c[i]/max(c[i-249:i+1]), sg, (c[i]-l)/(h-l) if h > l else .5, v/v20 if v20 else 1,
             c[i]/(sum(c[i-49:i+1])/50), c[i]/(sum(c[i-199:i+1])/200), med, c[i],
             c[i]/c[i-2]-1, 0, 0, max(G[-20:]), st.pstdev(G[-10:])/sg, sum(q == 0 for q in G), sum((x-gg)*(y-mm) for x, y in zip(g2, m2))/vm if vm else 0, o/c[i-1]-1,
             c[i]/max(c[i-19:i+1]), c[i]/min(c[i-19:i+1]), st.fmean(nl[i-4:i+1])/(st.fmean(nl[i-59:i+1]) or 1), sum((q-mu)**3 for q in G)/60/sg**3]
        out.append((t, k, f, [c[i+q]/c[i]-1 if i+q < n else None for q in HS]))
    return out
def rank(xs):
    n = len(xs); o = sorted(range(n), key=xs.__getitem__); r = [0.0]*n; i = 0
    while i < n:
        j = i
        while j+1 < n and xs[o[j+1]] == xs[o[i]]: j += 1
        for q in range(i, j+1): r[o[q]] = (i+j)/2/(n-1)-.5
        i = j+1
    return r
def hari(a):
    """satu tanggal -> kolom peringkat 55 ciri, hasil, XtX, XtY per jangka"""
    t, xs, pasar, sek = a; F = [x[2] for x in xs]
    for u, z in ((1, 14), (2, 15)):
        S = {}
        for x in xs: S.setdefault(sek.get(x[1], "?"), []).append(x[2][u])
        S = {q: st.fmean(w) for q, w in S.items()}
        for x in xs: x[2][z] = x[2][u]-S[sek.get(x[1], "?")]
    K = [rank([f[j] for f in F]) for j in range(25)]
    K += [[q*q-1/12 for q in k] for k in K[:25]]+[[q*pasar for q in K[C25.index(z)]] for z in ("r5", "r20", "mom12", "vol60", "beta")]
    XX = [[sum(map(mul, K[i], K[j])) for j in range(i, 55)] for i in range(55)]; Y = []; XY = []
    for h in range(3):
        y = [x[3][h] for x in xs]; ok = [q for q, w in enumerate(y) if w is not None]
        r = [0.0]*len(y)
        if len(ok) >= 30:
            for q, w in zip(ok, rank([y[q] for q in ok])): r[q] = w
        Y.append(y); XY.append([sum(map(mul, k, r)) for k in K])
    return t, len(xs), K, Y, XX, XY
def solusi(A, y):
    n = len(y); M = [A[i][:]+[y[i]] for i in range(n)]
    for i in range(n):
        p = max(range(i, n), key=lambda q: abs(M[q][i])); M[i], M[p] = M[p], M[i]; d = M[i][i]; M[i] = [q/d for q in M[i]]
        for q in range(n):
            if q != i and M[q][i]: f = M[q][i]; M[q] = [u-f*v for u, v in zip(M[q], M[i])]
    return [M[i][n] for i in range(n)]
def kor(a, b):
    s = math.sqrt(sum(map(mul, a, a))*sum(map(mul, b, b))); return sum(map(mul, a, b))/s if s else 0.0
def ukur(D, W, y):
    """satu tanggal -> ic, (tepat atas-biasa, bawah-biasa) utk 20% dan 10%, unggul rata-rata 20% atas"""
    ok = [q for q, w in enumerate(y) if w is not None]
    if len(ok) < 30: return None
    s = [0.0]*len(y)
    for w, k in zip(W, D):
        if w: s = [u+w*v for u, v in zip(s, k)]
    s = [s[q] for q in ok]; y = [y[q] for q in ok]; m = st.median(y); o = sorted(range(len(y)), key=s.__getitem__); n = len(y); pa = sum(q > m for q in y)/n; pb = sum(q < m for q in y)/n; r = [kor(rank(s), rank(y))]
    for q in (n//5, n//10):
        A, B = o[-q:], o[:q]; r += [sum(y[i] > m for i in A)/q, sum(y[i] < m for i in B)/q]
    return r+[pa, pb, st.fmean(y[i] for i in o[-(n//5):])-st.fmean(y)]
tt = lambda x: st.fmean(x)/(st.stdev(x)/math.sqrt(len(x)))
if __name__ == "__main__":
    C = sys.argv[1]; ih = [x for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; T = [x["t"] for x in ih]; I = [x["c"] for x in ih]; IH = {T[i]: I[i]/I[i-1]-1 for i in range(1, len(T))}
    tgl = T[260::5]; pasar = {T[i]: (1 if I[i] > I[i-20] else -1) for i in range(20, len(T))}; sek = {r["kode"]: r["sektor"] for r in csv.DictReader(open(os.path.join(AKAR, "daftar_emiten.csv"), encoding="utf-8"))}
    fs = [f for f in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in f]; per = {}; s_ = set(tgl)
    with Pool(3) as pl:
        for h in pl.imap_unordered(satu, [(f, s_, IH) for f in fs], chunksize=12):
            for x in h: per.setdefault(x[0], []).append(x)
        H = sorted(pl.imap_unordered(hari, [(t, sorted(xs, key=lambda x: x[1]), pasar[t], sek) for t, xs in per.items() if len(xs) >= 30], chunksize=8))
    W0 = json.load(open(os.path.join(AKAR, "bobot_skor.json"))); ix = {t: i for i, t in enumerate(T)}; out = {}; UK = {"M1": list(range(13)), "M2": list(range(25)), "M3": list(range(55))}; akhir = {}
    print("tanggal", len(H), "baris", sum(h[1] for h in H))
    for hi, h in enumerate(HS):
        R = {m: [] for m in ("M0", "M1", "M2", "M3")}; th = []; A = [[0.0]*55 for _ in range(55)]; B = [0.0]*55; N = 0; ptr = 0
        for Y in range(2019, 2028):
            lim = next((i for i, t in enumerate(T) if t >= f"{Y}-01-01"), len(T))
            while ptr < len(H) and ix[H[ptr][0]]+h < lim:
                _, n, _, _, XX, XY = H[ptr]; ptr += 1; N += n
                for i in range(55):
                    B[i] += XY[hi][i]
                    for j, v in enumerate(XX[i]): A[i][i+j] += v
            BW = {}
            for m, u in UK.items():
                M = [[A[min(i, j)][max(i, j)]+(.01*N if i == j else 0) for j in u] for i in u]; BW[m] = solusi(M, [B[i] for i in u])
            akhir[h] = BW
            for t, n, K, YY, _, _ in [q for q in H if q[0][:4] == str(Y)][::4 if h == 20 else 1]:
                r = {"M0": ukur(K, [W0[str(h)][c] for c in C13], YY[hi])}
                if r["M0"] is None: continue
                for m in UK: r[m] = ukur(K, BW[m], YY[hi])
                th.append(t[:4])
                for m in R: R[m].append(r[m])
        for m, v in R.items():
            z = list(map(st.fmean, zip(*v))); tp = [(q[1]+q[2])/2 for q in v]; t0 = [(q[1]+q[2])/2 for q in R["M0"]]
            menang = sum(st.fmean(a-b for a, b, y in zip(tp, t0, th) if y == Y) > 0 for Y in sorted(set(th))); d = [a[0]-b[0] for a, b in zip(v, R["M0"])]
            o = out[f"{m}|{h}"] = dict(tgl=len(v), ic=z[0], t=tt([q[0] for q in v]), a20=z[1], b20=z[2], a10=z[3], b10=z[4], pa=z[5], pb=z[6], unggul=z[7], t_beda=tt(d) if any(d) else 0, naik=st.fmean(tp)-st.fmean(t0), menang=menang)
            print(f"h={h:2d} {m} tgl {o['tgl']} IC {o['ic']:+.3f} t {o['t']:+.1f} | 20%: {100*o['a20']:.1f}/{100*o['b20']:.1f} | 10%: {100*o['a10']:.1f}/{100*o['b10']:.1f} | biasa {100*o['pa']:.1f}/{100*o['pb']:.1f} | unggul {100*o['unggul']:+.2f}% | vs M0: t {o['t_beda']:+.1f}, tepat {100*o['naik']:+.1f} poin, menang {menang}/8")
    json.dump({"hasil": out, "ciri": C25, "bobot": akhir}, open(os.path.join(AKAR, "uji_akurasi2.json"), "w"), indent=0)
