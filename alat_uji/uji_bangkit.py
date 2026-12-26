# PROTOKOL_bangkit.txt. python uji_bangkit.py luar <negara4> <merata> | indo <cache/tgl> <lama> | bei <harga bei>
import glob, os, sys, statistics as st
from bisect import bisect_right
from collections import defaultdict, deque
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tt, f, AKHIR
HZ = (60, 120)
def saham(a):
    m, b = baca(a); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]; n = len(b); O = []; D = []
    if n < 330: return m, O, D
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; bk = [0]*(n+1); L = [0]*(n+1); lalu = -99; M250 = deque(); M1250 = deque(); m250 = deque(); ram = False
    for i in range(n): bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5); L[i+1] = L[i]+(w[i] > 0)
    for i in range(n):
        if i % 20 == 0 and i >= 60: ram = L[i]-L[i-60] >= 45 and (m != "ID" or st.median(w[i-60:i]) >= 1e9)
        if ram and i > 250 and w[i] > 0 and bk[i+1] == bk[i]: D.append((T[i], max(-.35, min(.35, c[i]/c[i-1]-1)), c[i] <= .5*c[M250[0]] if M250 else False))
        if i >= 750 and M250 and c[i] > c[M250[0]] and i-lalu >= 60 and L[i+1]-L[i-59] >= 45 and bk[i+1] == bk[i-249] and (m != "ID" or st.median(w[i-59:i+1]) >= 1e9):
            tp = c[M1250[0]]; rt = c[M250[0]]/c[m250[0]]; ok = bk[i+1] == bk[max(0, i-1250)]
            if ok:
                H = []
                for h in HZ:
                    j = i+1+h; H.append((c[j]/c[i+1]-1, T[i+1], T[j], min(c[i+1:j+1]) <= .8*c[i+1]) if j < n and bk[j+1] == bk[i+2] else None)
                O.append((T[i], c[i]/max(tp, c[i]), rt, H, a[1]))
        if M250 and c[i] > c[M250[0]]: lalu = i
        for Q, k, s in ((M250, 250, 1), (M1250, 1250, 1), (m250, 250, -1)):
            while Q and s*c[Q[-1]] <= s*c[i]: Q.pop()
            Q.append(i)
            while Q[0] <= i-k: Q.popleft()
    return m, O, D
if __name__ == "__main__":
    md, args = sys.argv[1], sys.argv[2:]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], s, "") for s in args for p in glob.glob(os.path.join(s, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, args[0], args[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(args[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(args[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], args[0], "") for p in glob.glob(os.path.join(args[0], "*.csv"))]
    K = defaultdict(list); X = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
    with Pool(3) as p:
        for m, O, D in p.imap_unordered(saham, A, chunksize=8):
            K[m] += O
            for t, r, s in D: x = X[m][t]; x[0] += r; x[1] += 1; x[2] += s
    IX = {}; JT = {}
    for m, d in X.items():
        v = 1; T = sorted(t for t, x in d.items() if x[1] >= 8); I = []
        for t in T: v *= 1+d[t][0]/d[t][1]; I.append(v)
        IX[m] = (T, I); JT[m] = [i for i, t in enumerate(T) if d[t][2] >= .3*d[t][1]]
    ps = lambda m, a, b: (lambda T, I: I[bisect_right(T, b)-1]/I[max(0, bisect_right(T, a)-1)]-1)(*IX[m])
    for h, hh in enumerate(HZ):
        E = []
        for m, O in K.items():
            if m not in IX or not IX[m][0]: continue
            for t, rs, rt, H, k in O:
                if not H[h]: continue
                r, a, b, s = H[h]; p = ps(m, a, b); i = bisect_right(IX[m][0], t)-1; j = JT[m]; q = bisect_right(j, i); E.append((m, t, rs, rt, max(-1, min(1, r))-max(-1, min(1, p)), r > 0, r > p, s, bool(q) and i-j[q-1] <= 250, r))
        def cetak(nm, A, B=None):
            G = defaultdict(lambda: [[], []]); [G[x[0], f"{x[1][:4]}-{(int(x[1][5:7])-1)//3}"][g].append(x[4]) for g, L in ((0, A), (1, B or [])) for x in L]
            Q = defaultdict(list); M = defaultdict(list)
            for (m, q), (u, v) in G.items():
                if u and (B is None or v): d = f(u)-(f(v) if B is not None else 0); Q[q].append(d); M[m].append((d, len(u)))
            y = [f(v) for _, v in sorted(Q.items())]
            if len(y) < 8: return print(f"  {nm}: kurang data ({len(A)})")
            s = 1 if f(y) > 0 else -1; MM = {m: f(d for d, _ in v) for m, v in M.items() if sum(n for _, n in v) >= 20}; gr = [[v for m, v in MM.items() if (m in ("HK", "KL", "SZ", "TW")) == g] for g in (0, 1)]; k = len(y)//2
            e = lambda L: f"untung {100*f(x[5] for x in L):.0f} menang {100*f(x[6] for x in L):.0f} -20% {100*f(x[7] for x in L):.0f} tengah {100*st.median(x[9] for x in L):+.0f} rata {100*f(x[4] for x in L):+.1f} n {len(L)}"
            print(f"  {nm:26s}{100*f(y):+.1f}% t {tt(y)/1.2:+.1f} paruh {100*f(y[:k]):+.1f}/{100*f(y[k:]):+.1f} bursa {sum(s*v > 0 for v in MM.values())}/{len(MM)} tanpa short {100*f(gr[0] or [0]):+.1f} merata {100*f(gr[1] or [0]):+.1f} | {e(A)}"+(f" || {e(B)}" if B else ""))
        g1 = [x for x in E if x[2] <= .6]; g2 = [x for x in E if x[2] >= .95]; g3 = [x for x in E if x[3] <= 1.35]; bk3 = [x for x in E if x[3] > 1.35]
        print(f"{hh} hari, {len(E)} kejadian"); cetak("(a) BANGKIT - pasar", g1); cetak("(b) BANGKIT - PUNCAK", g1, g2); cetak("    PUNCAK SEJATI - pasar", g2); cetak("(c) ALAS SETAHUN - pasar", g3); cetak("(d) ALAS - bukan alas", g3, bk3); cetak("    BANGKIT sesudah JATUH", [x for x in g1 if x[8]])
