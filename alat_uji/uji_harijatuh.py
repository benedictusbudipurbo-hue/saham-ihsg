# PROTOKOL_harijatuh.txt. python uji_harijatuh.py luar <negara4> <merata> | indo <cache/tgl> <lama> | bei <harga bei>   (env AMBANG=0.02)
import glob, os, sys, statistics as st
from bisect import bisect_right
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tt, f, AKHIR
PD = bool(os.environ.get("MASUK")); MS = int(os.environ.get("MASUK", "1")); HZ = (1, 2, 3, 5) if PD else (5, 20, 60); AB = float(os.environ.get("AMBANG", ".02"))
def bursa(a):
    m, A = a; ak = AKHIR.get(m, "9"); S = []; X = defaultdict(lambda: [0, 0])
    for z in A:
        _, b = baca(z); b = [q for q in b if q[0] <= ak]; n = len(b)
        if n < 330: continue
        c = [q[1] for q in b]; v = [q[2] for q in b]; r = [0]+[c[i]/c[i-1]-1 for i in range(1, n)]; bk = [0]*(n+1); L = [0]*(n+1); e = [False]*n; md = [0]*n
        for i in range(n): bk[i+1] = bk[i]+(i > 0 and not -.6 <= r[i] <= 1.5); L[i+1] = L[i]+(v[i] > 0)
        ok = False; mv = 0
        for i in range(250, n):
            if i % 10 == 0: ok = L[i]-L[i-60] >= 45 and (m != "ID" or st.median(c[q]*v[q] for q in range(i-60, i)) >= 1e9); mv = st.median(v[i-60:i]) if ok else 0
            e[i] = ok and v[i] > 0 and bk[i+1] == bk[i-249]; md[i] = mv
            if e[i]: x = X[b[i][0]]; x[0] += max(-.35, min(.35, r[i])); x[1] += 1
        S.append(([q[0] for q in b], c, v, r, bk, e, md))
    K = sorted(t for t, x in X.items() if x[1] >= 15); PM = {t: X[t][0]/X[t][1] for t in K}; I = [1.0]
    for t in K: I.append(I[-1]*(1+PM[t]))
    I = I[1:]; nK = len(K); no = {t: i for i, t in enumerate(K)}
    hari = {i for i in range(260, nK-1) if PM[K[i]] <= -AB}; bul = set(range(260, nK-1, 20)) if not PD else set(); D = defaultdict(list)
    if os.environ.get('BIASA'): hari = {i for i in range(260, nK-1, 10) if abs(PM[K[i]]) < .01}; bul = set()
    for T, c, v, r, bk, e, md in S:
        n = len(T); pm = [PM.get(t) for t in T]
        for i in range(250, n-1):
            if not e[i] or T[i] not in no: continue
            k = no[T[i]]; h, b = k in hari, k in bul
            if not (h or b): continue
            u = r[i-59:i+1]; g = st.pstdev(u); th = None
            if b:
                w = [(pm[q], r[q]) for q in range(i-249, i+1) if pm[q] is not None]; mx = f(x for x, _ in w); my = f(y for _, y in w); vv = sum((x-mx)**2 for x, _ in w); be = sum((x-mx)*(y-my) for x, y in w)/vv if vv else 0; z = [y-be*x for x, y in w if x <= -.01]
                if len(z) >= 10: th = f(z)
            H = []; i1 = bisect_right(T, K[k+MS])-1
            for hh in HZ:
                if k+MS+hh >= nK: H.append(None); continue
                j = bisect_right(T, K[k+MS+hh])-1; H.append(max(-1, min(1, c[j]/c[i1]-1)) if T[-1] >= K[k+MS+hh] and bk[j+1] == bk[i1+1] else None)
            D[k].append((g, r[i], v[i] >= 2*md[i] > 0, th, H))
    E = []; pas = [(K[i], [I[i+MS+h]/I[i+MS]-1 if i+MS+h < nK else None for h in HZ]) for i in sorted(hari)]
    for k, L in D.items():
        if len(L) < 15: continue
        L.sort(key=lambda x: x[0]); n = len(L); G = {}
        if k in hari: G["a"] = [x[1] >= .01 for x in L]; bt = sorted(x[1] for x in L)[n//5-1]; G["b"] = [x[1] <= bt for x in L]; G["c"] = [x[1] >= .01 and x[2] for x in L]
        if k in bul:
            q = sorted(x[3] for x in L if x[3] is not None)
            if len(q) >= 15: bt2 = q[-(len(q)//5)]; G["d"] = [x[3] is not None and x[3] >= bt2 for x in L]
        for nm, F in G.items():
            for hi in range(len(HZ)):
                O = []
                for s in range(3):
                    idx = range(n*s//3, n*(s+1)//3); y = [L[i][4][hi] for i in idx if not F[i] and L[i][4][hi] is not None]
                    if len(y) >= 3: my, me = f(y), st.median(y); O += [(L[i][4][hi]-my, L[i][4][hi] > 0, L[i][4][hi] > me, L[i][4][hi]) for i in idx if F[i] and L[i][4][hi] is not None]
                if O: E.append((nm, hi, m, K[k], f(o[0] for o in O), sum(o[1] for o in O), sum(o[2] for o in O), len(O), f(o[3] for o in O)))
    return m, E, pas
if __name__ == "__main__":
    md, args = sys.argv[1], sys.argv[2:]; B = defaultdict(list)
    if md == "luar":
        for s in args:
            for p in glob.glob(os.path.join(s, "s_*.json")):
                k = os.path.basename(p)[2:-5]
                if not k.startswith("_"): B[k.rsplit(".", 1)[-1]].append((md, k, s, ""))
    elif md == "indo": B["ID"] = [(md, k, args[0], args[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(args[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(args[0], "*_15th.json")) if "IHSG" not in p})]
    else: B["ID"] = [(md, os.path.basename(p)[:-4], args[0], "") for p in glob.glob(os.path.join(args[0], "*.csv"))]
    E = []; PS = defaultdict(list)
    with Pool(3 if md == "luar" else 1) as p:
        for m, e, q in p.imap_unordered(bursa, sorted(B.items(), key=lambda x: -len(x[1])), chunksize=1): E += e; PS[m] = q
    for i, h in enumerate(HZ): L = [x[1][i] for q in PS.values() for x in q if x[1][i] is not None]; print(f"pasar {h} hari sesudah hari anjlok: rata {100*f(L):+.1f}% naik {100*f(x > 0 for x in L):.0f}% n {len(L)}")
    NM = dict(a="HIJAU", b="TERJATUH", c="HIJAU RAMAI", d="TAHAN BANTING")
    for nm in "abcd"[:3 if PD else 4]:
        for hi, hh in enumerate(HZ):
            G = defaultdict(list); W = [0, 0, 0]; U = defaultdict(list)
            for x in E:
                if x[0] == nm and x[1] == hi: G[x[2], f"{x[3][:4]}-{(int(x[3][5:7])-1)//3}"].append(x[4]); U[x[2]].append(x[8]); W = [W[0]+x[5], W[1]+x[6], W[2]+x[7]]
            Q = defaultdict(list); M = defaultdict(list)
            for (m, q), v in G.items(): Q[q].append(f(v)); M[m].append(f(v))
            y = [f(v) for _, v in sorted(Q.items())]
            if len(y) < 8: print(NM[nm], hh, "kurang data", len(y)); continue
            s = 1 if f(y) > 0 else -1; MM = {m: f(v) for m, v in M.items()}; gr = [[v for m, v in MM.items() if (m in ("HK", "KL", "SZ", "TW")) == g] for g in (0, 1)]; k = len(y)//2; ut = (hh in (5, 20)) if nm == "b" else hh > 5
            print(f"{'*' if ut else ' '}{NM[nm]:14s}{hh:3d} hr {100*f(y):+.2f}% t {tt(y)/1.2:+.1f} paruh {100*f(y[:k]):+.2f}/{100*f(y[k:]):+.2f} bursa {sum(s*v > 0 for v in MM.values())}/{len(MM)} tanpa short {100*f(gr[0] or [0]):+.2f} merata {100*f(gr[1] or [0]):+.2f} untung {100*W[0]/W[2]:.0f} menang {100*W[1]/W[2]:.0f} mutlak {100*f(f(v) for v in U.values()):+.2f} n {W[2]} triwulan {len(y)}")
