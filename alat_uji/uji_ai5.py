# PROTOKOL_ai5.txt. python alat_uji/uji_ai5.py cache/<tgl> -> uji_ai5.json
import bisect, glob, json, math, os, random, statistics as st, sys
from multiprocessing import Pool
AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, AKAR)
import skor_baru as SB
from latihan import fraksi
NM = {"mfi": "1 MFI adaptif", "mfit": "1 MFI batas 20/80", "sup": "2 Sentuh support", "sup75": "2 Support, peluang tertinggi", "st": "3 SuperTrend biasa", "knn": "3 SuperTrend + KNN", "db": "5 Double bottom", "db1": "5 Double bottom RR>=1"}
def kmeans(v):
    s = sorted(v); n = len(s); c = [s[n//6], s[n//2], s[5*n//6]]; ps = [0]
    for q in s: ps.append(ps[-1]+q)
    for _ in range(12):
        a, b = bisect.bisect(s, (c[0]+c[1])/2), bisect.bisect(s, (c[1]+c[2])/2)
        d = [ps[a]/a if a else c[0], (ps[b]-ps[a])/(b-a) if b > a else c[1], (ps[n]-ps[b])/(n-b) if n > b else c[2]]
        if d == c: break
        c = d
    return c
def satu(p):
    x = [q for q in SB.muat([p]) if q.get("o") and q["l"] > 0 and q["l"] <= min(q["o"], q["c"])*1.0001 and q["h"] >= max(q["o"], q["c"])*.9999]
    x = [q for q in x if q["t"] >= "2014-06-01"]; n = len(x)
    if n < 320: return None
    T = [q["t"] for q in x]; b = [(q["o"], q["h"], q["l"], q["c"]) for q in x]; C = [z[3] for z in b]; V = [q.get("v") or 0 for q in x]; v = [V[i]*C[i] for i in range(n)]
    g = [0]+[C[i]/C[i-1]-1 for i in range(1, n)]; lay = [False]*n; S = [0]*n; w = []; a = q2 = 0.0
    tp = [(z[1]+z[2]+z[3])/3 for z in b]; up = dn = 0.0; RSI = [50]*n; MFI = [50]*n; atr = b[0][1]-b[0][2]
    for i in range(n):
        bisect.insort(w, v[i]); a += g[i]; q2 += g[i]**2
        if i >= 60: w.pop(bisect.bisect_left(w, v[i-60])); a -= g[i-60]; q2 -= g[i-60]**2
        S[i] = math.sqrt(max(0, q2/min(60, i+1)-(a/min(60, i+1))**2))
        lay[i] = i > 260 and w[len(w)//2] >= 1e9 and v[i] > 0 and abs(g[i]) < .35 and S[i] > 0
        if i:
            d = C[i]-C[i-1]; up = (up*13+max(d, 0))/14; dn = (dn*13+max(-d, 0))/14; RSI[i] = 100*up/(up+dn) if up+dn else 50
        if i >= 14:
            P = N = 0
            for j in range(i-13, i+1):
                if tp[j] > tp[j-1]: P += tp[j]*V[j]
                elif tp[j] < tp[j-1]: N += tp[j]*V[j]
            MFI[i] = 100*P/(P+N) if P+N else 50
    ev = []
    # 1 MFI
    for nm in ("mfi", "mfit"):
        masuk = None; lo, hi = 20, 80
        for i in range(265, n-1):
            if nm == "mfi" and i % 5 == 0: c = kmeans(MFI[i-250:i]); lo, hi = c[0], c[2]
            if masuk is None:
                if lay[i] and MFI[i-1] <= lo < MFI[i]: masuk = i+1
            elif (MFI[i-1] >= hi > MFI[i]) or i-masuk >= 60: ev.append((T[masuk], masuk, nm, i+1-masuk, None)); masuk = None
    # 3 SuperTrend + KNN
    F = [None]*n
    for i in range(30, n): F[i] = ((RSI[i]-50)/12, (C[i]/(sum(C[i-19:i+1])/20)-1)/max(S[i], .004)/2.5, (C[i]/C[i-10]-1)/max(S[i], .004)/3.2, 2*(S[i]/max(st.fmean(S[max(0, i-250):i+1:10]), .004)-1))
    ub = lb = None; arah = -1; masuk = None
    for i in range(1, n):
        o, h, l, c = b[i]; atr = (atr*9+max(h-l, abs(h-C[i-1]), abs(l-C[i-1])))/10; m = (h+l)/2; u, d = m+2*atr, m-2*atr
        if ub is not None: u = u if u < ub or C[i-1] > ub else ub; d = d if d > lb or C[i-1] < lb else lb
        lama = arah
        if ub is not None: arah = 1 if c > ub else -1 if c < lb else arah
        ub, lb = u, d
        if arah == 1 and lama == -1 and lay[i] and i+1 < n:
            K = sorted((sum((F[i][z]-F[j][z])**2 for z in range(4)), C[j+10] > C[j]) for j in range(max(30, i-1000), i-10, 10))
            masuk = (i+1, len(K) >= 30 and sum(y for _, y in K[:10]) >= 6)
        elif arah == -1 and lama == 1 and masuk and i+1 < n:
            for nm in ("st",)+(("knn",) if masuk[1] else ()): ev.append((T[masuk[0]], masuk[0], nm, i+1-masuk[0], None))
            masuk = None
    # 2 support & 5 double bottom
    D = []; su = []; db = None
    for i in range(10, n-1):
        j = i-5
        if b[j][2] == min(z[2] for z in b[j-5:i+1]) and b[j][2] < b[j-1][2]:
            su.append([j, b[j][2], 0, -99])
            for j0, l0 in D[-4:]:
                if 10 <= j-j0 <= 60 and abs(l0-b[j][2]) <= S[j]*C[j]:
                    dasar = min(z[2] for z in b[j0:j+1]); leher = max(z[1] for z in b[j0:j+1])
                    if dasar >= min(l0, b[j][2]) and leher-dasar >= 3*S[j]*C[j]: db = (j, leher, dasar)
            D.append((j, b[j][2]))
        if db:
            if i-db[0] > 30 or C[i] < db[2]: db = None
            elif C[i] > db[1]:
                m = b[i+1][0]+fraksi(b[i+1][0]); r = (m-db[2]+fraksi(db[2]))/m; k = (2*db[1]-db[2]-m)/m
                if lay[i] and .01 <= r <= .4 and k > .01:
                    ev.append((T[i+1], i+1, "db", r, k))
                    if k >= r: ev.append((T[i+1], i+1, "db1", r, k))
                db = None
        su = [z for z in su if i-z[0] <= 250 and C[i] >= z[1]]; s = S[i]*C[i]
        for z in su:
            if lay[i] and i-z[0] >= 10 and i-z[3] >= 10 and b[i][2] <= z[1]+.5*s and i+20 < n:
                jr = (C[i]-z[1])/s; thn = all(C[k] >= z[1] for k in range(i+1, i+11))
                ev.append((T[i+1], i+1, "sup", jr, (RSI[i]/50-1, math.log((V[i]+1)/(sum(V[i-19:i+1])/20+1)), min(jr, 4), (i-z[0])/100, min(z[2], 4), (C[i]/C[i-20]-1)/S[i]/4.5, thn)))
                z[2] += 1; z[3] = i; break
    return os.path.basename(p)[:-10], T, b, lay, S, ev
def tahan(b, i, d):
    if i+d >= len(b): return None
    return b[i+d][0]/(b[i][0]+fraksi(b[i][0]))-1-.004 if b[i+d][0] else None
def jalan(b, i, r, k):
    m = b[i][0]+fraksi(b[i][0]); stop, tar = m*(1-r), m*(1+k); n = min(len(b), i+60)
    for j in range(i, n):
        o, h, l, c = b[j]
        if j > i and o <= stop: return (o-fraksi(o))/m-1-.004, 0
        if l <= stop: return (stop-fraksi(stop))/m-1-.004, 0
        if h >= tar: return tar/m-1-.004, 1
    return (None, 0) if n < i+60 else (b[n-1][3]/m-1-.004, 0)
def garis(X, a, j, jr):       # j = hari masuk; garis khayal sejarak jr gejolak di bawah tutup j-1
    b, S = X[a][1], X[a][3]; L = b[j-1][3]*(1-jr*S[j-1])
    return None if j+10 > len(b) else all(b[z][3] >= L for z in range(j, j+10))
def logit(X, Y):
    m = len(X[0]); w = [0]*(m+1)
    for _ in range(8):                                    # Newton
        G = [0]*(m+1); H = [[1e-6*(i == j) for j in range(m+1)] for i in range(m+1)]
        for x, y in zip(X, Y):
            x = (1,)+tuple(x); p = 1/(1+math.exp(-max(-30, min(30, sum(a*b for a, b in zip(w, x)))))); q = p*(1-p)
            for i in range(m+1):
                G[i] += (y-p)*x[i]
                for j in range(m+1): H[i][j] += q*x[i]*x[j]
        A = [H[i]+[G[i]] for i in range(m+1)]
        for i in range(m+1):
            k = max(range(i, m+1), key=lambda r: abs(A[r][i])); A[i], A[k] = A[k], A[i]
            for r in range(m+1):
                if r != i: f = A[r][i]/A[i][i]; A[r] = [u-f*v for u, v in zip(A[r], A[i])]
        w = [w[i]+A[i][-1]/A[i][i] for i in range(m+1)]
    return w
if __name__ == "__main__":
    fs = [f for f in glob.glob(os.path.join(sys.argv[1], "*_15th.json")) if "IHSG" not in f]
    with Pool(max(2, os.cpu_count()-1)) as pl: X = {r[0]: r[1:] for r in pl.map(satu, fs, chunksize=8) if r}
    ada = {}
    for k, (T, b, lay, S, _) in X.items():
        for i in range(len(T)-1):
            if lay[i]: ada.setdefault(T[i+1], []).append((k, i+1))
    A = [e for k in X for e in X[k][4] if e[2] == "sup" and "2015" <= e[0] < "2019"]; W = logit([e[4][:6] for e in A], [e[4][6] for e in A])
    pel = lambda f: 1/(1+math.exp(-sum(a*b for a, b in zip(W, (1,)+tuple(f[:6])))))
    batas = sorted(pel(e[4]) for e in A)[int(.8*len(A))]; acak = random.Random(7); G = {}; kal = {}
    for k in sorted(X):
        T, b, lay, S, ev = X[k]
        for t, i, z, r, q in ev:
            if t < "2015": continue
            ms = "latih" if t < "2019" else "uji"; c = [w for w in ada[t] if w[0] != k]; c = acak.sample(c, min(10, len(c))); m = None; mc = []
            if z == "sup":
                y = tahan(b, i, 20); cc = [tahan(X[a][1], j, 20) for a, j in c]; m = q[6]; mc = [u for u in (garis(X, a, j, r) for a, j in c) if u is not None]
            elif z[:2] == "db": y, m = jalan(b, i, r, q); cc = [jalan(X[a][1], j, r, q) for a, j in c]; mc = [u[1] for u in cc if u[0] is not None]; cc = [u[0] for u in cc]
            else: y = tahan(b, i, r); cc = [tahan(X[a][1], j, r) for a, j in c]
            cc = [u for u in cc if u is not None]
            if y is None or not cc: continue
            rec = (t, y, st.fmean(cc), m if m is not None else y > 0, st.fmean(mc) if mc else st.fmean(u > 0 for u in cc), r); G.setdefault((z, ms), []).append(rec)
            if z == "sup":
                P = pel(q); kal.setdefault((ms, min(int(P*10), 9)), []).append((P, m, rec[4]))
                if P >= batas: G.setdefault(("sup75", ms), []).append(rec)
    out = {"kalibrasi": {}}
    for z in NM:
        for ms in ("latih", "uji"):
            v = G.get((z, ms))
            if not v: continue
            H = {}
            for t, y, c, *_ in v: H.setdefault(t, []).append(y-c)
            d = st.fmean(y-c for _, y, c, *_ in v); se = math.sqrt(sum(sum(q-d for q in h)**2 for h in H.values()))/len(v)
            o = out[NM[z]+"|"+ms] = dict(n=len(v), bersih=st.fmean(q[1] for q in v), acak=st.fmean(q[2] for q in v), kena=st.fmean(q[3] for q in v), kena_acak=st.fmean(q[4] for q in v), t=d/se, tengah=st.median(q[5] for q in v))
            print(f"{NM[z]:30s}{ms:6s} n{o['n']:6d} | bersih {100*o['bersih']:+.2f}% acak {100*o['acak']:+.2f}% selisih {100*d:+.2f} t {o['t']:+.1f} | untung/bertahan/target {100*o['kena']:.0f}% vs {100*o['kena_acak']:.0f}% | r {o['tengah']:.2f}")
    print("batas 20% teratas", round(batas, 3), "bobot", [round(q, 2) for q in W])
    for (ms, k), v in sorted(kal.items()):
        o = out["kalibrasi"][f"{ms}|{k}"] = dict(n=len(v), kata=st.fmean(q[0] for q in v), nyata=st.fmean(q[1] for q in v), khayal=st.fmean(q[2] for q in v)); print("kalibrasi", ms, k, o["n"], *(f"{100*o[u]:.0f}%" for u in ("kata", "nyata", "khayal")))
    json.dump(out, open(os.path.join(AKAR, "uji_ai5.json"), "w"), indent=0)
