# uji tekan PROTOKOL_sempitpuncak.txt. python uji_sempitpuncak_tekan.py indo <cache> <lama> | bei <harga bei>
import csv, uji_sempitpuncak as U
from uji_sempitpuncak import *
def muat2(a):
    s = muat(a)
    if not s: return None
    m, k, T, c, ad, bk, lk, _ = s; b = baca(a)[1][:len(T)]; v = [q[2] for q in b]; n = len(T); E = []; Q = deque(); pk = -99
    r = [0]+[c[i]/c[i-1]-1 for i in range(1, n)]
    for i in range(n):
        while Q and c[Q[-1]] < c[i]: Q.pop()
        Q.append(i)
        while Q[0] <= i-250: Q.popleft()
        if Q[0] == i:
            lama = pk; pk = i
            if i < 255 or i-lama <= 5 or v[i] <= 0 or ad[i+1]-ad[i-59] < 45 or bk[i+1] != bk[i-249] or (lk and not lk[i]): continue
            w = c[i-20:i]; s2 = st.pstdev(r[i-20:i]); s1 = st.pstdev(r[i-120:i]); vr = f(v[i-50:i])
            E.append((i, (i, max(w)/min(w), s2/s1 if s1 else 9, v[i]/vr if vr else 0, i-lama, st.median(c[q]*v[q] for q in range(i-59, i+1)), T[i], r[i])))
    return m, k, T, c, ad, bk, lk, E
def pilih(O, h, wd=1.1, ra=.7, vo=1.5, jd=10, lk=1e9, lebar=False, satu=False):
    A = {}; o = []
    for x in sorted((x for x in O if x[1] == h), key=lambda x: (x[9], x[0][0])):
        i, w, q, v, j, l, t, _ = x[0]; s = w <= wd and 0 < q <= ra
        if j <= jd or l < lk or (s if lebar else not s or v < vo): continue
        if x[9] in A and (satu or i-A[x[9]] <= 20): continue
        A[x[9]] = i; o.append(x)
    return o
def ring(nm, X):
    if len(X) < 20: print(nm, "sedikit", len(X)); return
    B = defaultdict(list); [B[o[2]].append(100*o[4]) for o in X]; d = [f(v) for v in B.values()]; r = sorted((100*o[4] for o in X), reverse=True); k = max(1, len(r)//20); Y = defaultdict(list); [Y[o[2][:4]].append(100*o[4]) for o in X]
    print(f"{nm:26s} bulan {f(d):+.2f} t {tt(d):+.1f} | kejadian {f(r):+.2f} t {tt(r):+.1f} tengah {st.median(r):+.2f} tanpa 5% terbaik {f(r[k:]):+.2f} | menang {100*f(o[5] for o in X):.0f} untung {100*f(o[6] for o in X):.0f} | tahun + {sum(f(v) > 0 for v in Y.values())}/{len(Y)} n {len(X)}"); return Y
if __name__ == "__main__":
    md, *a = sys.argv[1:]
    if md == "indo": A = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], a[0], "") for p in glob.glob(os.path.join(a[0], "*.csv"))]
    U.HZ = (5, 20)
    with Pool(3) as p: O = bursa(("ID", [s for s in p.imap_unordered(muat2, A, 8) if s]))
    for h in (5, 20):
        print(f"== {md} {h} hari"); Y = ring("V2", pilih(O, h)); ring("P (lebar)", pilih(O, h, lebar=True))
        for nm, kw in (("lebar 1,07", dict(wd=1.07)), ("lebar 1,15", dict(wd=1.15)), ("gejolak 0,6", dict(ra=.6)), ("gejolak 0,8", dict(ra=.8)), ("volume 1,2", dict(vo=1.2)), ("volume 2", dict(vo=2)), ("berhenti 5", dict(jd=5)), ("berhenti 20", dict(jd=20)), (">= Rp10 M", dict(lk=1e10)), ("satu per saham", dict(satu=True))): ring(nm, pilih(O, h, **kw))
        print("tahun:", " ".join(f"{y[2:]}:{f(v):+.1f}({len(v)})" for y, v in sorted(Y.items())))
    if md == "bei":
        for h in (5, 20):
            r = []; rk = []
            for x in pilih(O, h):
                R = list(csv.DictReader(open(os.path.join(a[0], x[9]+".csv")))); i = next(i for i, q in enumerate(R) if q["date"] == x[0][6])
                if i+1+h >= len(R): continue
                b, j = R[i+1], R[i+1+h]; of, bd, cb, cj = float(b["offer"] or 0), float(j["bid"] or 0), float(b["close"]), float(j["close"])
                if not of: rk.append("tak ada offer"); continue
                if not bd: rk.append("tak ada bid"); bd = cj*.9
                r.append(100*(x[4]+(1+x[4])*0+(cb/of*bd/cj-1)-.004))
            print(f"BIAYA NYATA {h} hari: kejadian {f(r):+.2f} t {tt(r):+.1f} tengah {st.median(r):+.2f} positif {100*sum(z > 0 for z in r)/len(r):.0f}% n {len(r)}", {z: rk.count(z) for z in set(rk)})
