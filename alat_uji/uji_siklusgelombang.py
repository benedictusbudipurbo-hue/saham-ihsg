# PROTOKOL_siklusgelombang.txt. python uji_siklusgelombang.py luar <harga>... | indo <cache> <lama> ; hasil ditulis ke <env KELUAR>.json
import glob, json, math, os, random, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, AKHIR
f = st.fmean
def ayun(p, th):
    P = []; ar = 0; hi = lo = 0; e = 0
    for i, x in enumerate(p):
        if ar == 0:
            if x > p[hi]: hi = i
            if x < p[lo]: lo = i
            if x >= p[lo]+th: P.append(lo); ar = 1; e = i
            elif x <= p[hi]-th: P.append(hi); ar = -1; e = i
        elif ar == 1:
            if x >= p[e]: e = i
            elif x <= p[e]-th: P.append(e); ar = -1; e = i
        elif x <= p[e]: e = i
        elif x >= p[e]+th: P.append(e); ar = 1; e = i
    return P
def ukur(r, th):
    p = [0.0]
    for x in r: p.append(p[-1]+x)
    P = ayun(p, th); q = [math.exp(p[i]) for i in P]; n = len(P); D = {}
    if n < 9: return None
    a = [];  e3 = []; e4 = []
    for i in range(n-5):
        s, w1, w2, w3, w4, w5 = q[i:i+6]
        if w1 < s: continue
        sah = w2 > s and w3 > w1 and w4 > w1 and w5 > w3 and not (w3-w2 < w1-s and w3-w2 < w5-w4); a.append(sah)
        if sah:
            e4.append(w3-w2 > w1-s and w3-w2 > w5-w4)
            if i+9 <= n: A, B, C, N = (q+[0])[i+6:i+10] if i+9 < n else (*q[i+6:i+9], 0); e3.append(C < A and B < w5 and N > w5) if i+9 < n else None
    k = [abs(q[i+2]-q[i+1])/abs(q[i+1]-q[i]) for i in range(n-2)]; k = [x for x in k if x < 1]
    D["E1"] = f(a) if a else None; D["E2"] = f(any(abs(x-z) <= .025 for z in (.382, .5, .618)) for x in k) if k else None; D["E3"] = f(e3) if e3 else None; D["E4"] = f(e4) if e4 else None
    pk = [P[i] for i in range(n) if i and q[i] > q[i-1]]; g = [y-x for x, y in zip(pk, pk[1:])]; D["S1"] = st.pstdev(g)/f(g) if len(g) >= 4 else None
    nk = [P[i+1]-P[i] for i in range(n-1) if q[i+1] > q[i]]; tr = [P[i+1]-P[i] for i in range(n-1) if q[i+1] < q[i]]; D["L"] = f(nk)/f(tr); D["G"] = (P[-1]-P[0])/(n-1)
    m = f(r); v = f((x-m)**2 for x in r)
    for h in (20, 60, 250): D[f"T{h}"] = f((p[i+h]-p[i]-h*m)**2 for i in range(0, len(p)-h, 2))/(h*v)
    return D
def saham(a):
    m, b = baca(a); b = [q for q in b if q[0] <= AKHIR.get(m, "9")]; c = [q[1] for q in b]
    for i in range(len(c)-1, 0, -1):
        if not .4 <= c[i]/c[i-1] <= 2.5: c = c[i:]; break
    if len(c) < 750: return None
    r = [math.log(y/x) for x, y in zip(c, c[1:])]
    if sum(x == 0 for x in r) > .4*len(r): return None
    th = max(.06, 5*st.pstdev(r)); A = ukur(r, th)
    if not A: return None
    R = random.Random(a[1]); mu = f(r); T = defaultdict(list)
    for _ in range(8):
        z = ukur([mu+(x-mu)*R.choice((1, -1)) for x in r], th)
        if z: [T[k].append(v) for k, v in z.items() if v is not None]
    return m, a[1], A, {k: f(v) for k, v in T.items()}
if __name__ == "__main__":
    md, *a = sys.argv[1:]
    if md == "luar": L = [(md, os.path.basename(p)[2:-5], x, "") for x in a for p in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    else: L = [(md, k, a[0], a[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in p})]
    with Pool(3) as p: X = [x for x in p.imap_unordered(saham, L, 6) if x]
    M = defaultdict(lambda: defaultdict(list))
    for m, _, A, T in X:
        for k, v in A.items():
            if v is not None and k in T: M[k][m].append((v, T[k]))
    O = {k: {m: (f(z[0] for z in w), f(z[1] for z in w), len(w)) for m, w in d.items() if len(w) >= 10} for k, d in M.items()}
    json.dump(O, open(os.environ["KELUAR"], "w"))
    for k, d in sorted(O.items()): print(k, " ".join(f"{m} {x:.3f}/{y:.3f}({n})" for m, (x, y, n) in sorted(d.items())))
