# PROTOKOL_merah.txt. python uji_merah.py luar <negara4> <divluar> | indo <cache/tgl> <lama> <div> | bei <harga bei> <div>
import glob, json, os, sys, time, statistics as st
from bisect import bisect_right
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tgl, tt, f, AKHIR
HZ = int(os.environ.get("HZ", 120)); BTS = float(os.environ.get("BTS", 1e9)); JP = float(os.environ.get("JP", .5))
def saham(a):
    m, b = baca(a[0]); K = a[1].get(m, []); ak = AKHIR.get(m, "9"); n = len(b); O = []; bei = a[0][0] == "bei"; p = os.path.join(a[2], ("s_" if a[0][0] == "luar" else "")+a[0][1]+".json")
    if n < 330 or len(K) < 330: return O
    D = sorted(time.strftime("%Y-%m-%d", time.gmtime(t+25200)) for t, u in json.load(open(p)) if u) if os.path.exists(p) else []
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; L = [0]*(n+1); bk = [0]*(n+1); r = [0.0]*n; pos = lambda t: bisect_right(T, t)-1
    for i in range(n): r[i] = c[i]/c[i-1]-1 if i else 0; L[i+1] = L[i]+(w[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5)
    for t in range(271, len(K)-HZ-1, 20):
        i = pos(K[t])
        if i < 270 or T[i] < K[t-3] or L[i+1]-L[i-59] < 45 or bk[i+1] != bk[i-269] or K[t+1+HZ] > ak or m == "ID" and st.median(w[i-59:i+1]) < BTS: continue
        lm = st.median(w[i-269:i-19]); j, q = pos(K[t+1]), pos(K[t+1+HZ])
        if lm <= 0 or bk[q+1] != bk[j+1] or not (bei or T[-1] >= K[t+1+HZ]): continue
        z = None
        if t+251 < len(K) and K[t+251] <= ak and (bei or T[-1] >= K[t+251]): z = min(c[j:pos(K[t+251])+1]) <= .5*c[j]
        th = f"{int(K[t][:4])-1}{K[t][4:]}"; O.append([m, t, K[t], c[q]/c[j]-1, z, st.pstdev(r[i-249:i+1]), f(w[i-19:i+1])/lm <= .5 and abs(c[i]/c[i-20]-1) <= .05, c[i] <= JP*max(c[i-249:i+1]), None, not bisect_right(D, K[t])-bisect_right(D, th), a[0][1]])
    return O
if __name__ == "__main__":
    md, X = sys.argv[1:3]; DV = sys.argv[-1]
    if md == "indo": A = [(md, k, X, sys.argv[3]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(sys.argv[3], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(X, "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[2:-5] if md == "luar" else os.path.basename(p)[:-4], X, "") for p in glob.glob(os.path.join(X, "s_*.json" if md == "luar" else "*.csv")) if not os.path.basename(p).startswith("s__")]
    with Pool(3) as p:
        C = defaultdict(lambda: defaultdict(int)); [C[m].__setitem__(t, C[m][t]+1) for m, d in p.imap_unordered(tgl, A, chunksize=8) for t in d]
        KL = {m: sorted(t for t, q in d.items() if q >= (8 if md == "indo" else max(3, .15*max(d.values())))) for m, d in C.items()}; G = defaultdict(list)
        [G[x[0], x[1]].append(x) for r in p.imap_unordered(saham, [(a, KL, DV) for a in A], chunksize=8) for x in r]
    MS = {"indo": ("2012", "2019"), "luar": ("2016",), "bei": ("2023",)}[md]; hy = lambda t: t[:4]+("a" if t[5:7] < "07" else "b"); E = []
    for q, w in G.items():
        if len(w) < 20 or f(not x[9] for x in w) < .1: continue           # bursa/tanggal tanpa data dividen tidak dipakai
        b = sorted(x[5] for x in w)[2*len(w)//3]; r = f(x[3] for x in w)
        for x in w: x[8] = x[5] > b; E.append((x, x[3]-r, tuple(map(int, x[6:10]))))
    print({m: sum(x[0] == m for x, _, _ in E) for m in sorted({x[0] for x, _, _ in E})}, f"mengalahkan pasar {100*f(d > 0 for _, d, _ in E):.0f}%")
    def beda(nm, at, bw, tanda=""):
        Z = defaultdict(lambda: ([], [])); M = defaultdict(lambda: ([], []))
        for x, d, B in E:
            g = 0 if at(B) else 1 if bw(B) else None
            if g is not None: Z[hy(x[2])][g].append(d); M[x[0]][g].append(d)
        Z = {b: f(u)-f(v) for b, (u, v) in sorted(Z.items()) if min(len(u), len(v)) >= 5}
        if len(Z) < 4: return print(f"  {nm} kurang catatan")
        v = list(Z.values()); T = tt(v)/1.5**.5; sg = 1 if T > 0 else -1; Q = {m: f(u)-f(v) for m, (u, v) in M.items() if min(len(u), len(v)) >= 30}; mm = [[z for b, z in Z.items() if sum(b >= y for y in MS) == g] for g in range(len(MS)+1)]
        print(f" {tanda or ' '}{nm:32s} {100*f(v):+.1f} t {T:+.1f} ({len(v)}) | masa", " ".join(f"{100*f(u):+.1f}" if u else "-" for u in mm), f"| negatif {sum(z < 0 for z in v)}/{len(v)} | searah {sum(sg*z > 0 for z in Q.values())}/{len(Q)}", " ".join(f"{m} {100*z:+.1f}" for m, z in sorted(Q.items())))
    for nm, cek in (("0 bendera", lambda s: s == 0), ("1", lambda s: s == 1), ("2", lambda s: s == 2), ("3+", lambda s: s >= 3)):
        u = [(x, d) for x, d, B in E if cek(sum(B))]
        if u: z = [x[4] for x, _ in u if x[4] is not None]; print(f"  {nm:10s} {100*len(u)/len(E):3.0f}% catatan | rata {100*f(d for _, d in u):+.1f} tengah {100*st.median(d for _, d in u):+.1f} | mengalahkan pasar {100*f(d > 0 for _, d in u):.0f}% | rugi {100*f(x[3] < 0 for x, _ in u):.0f}% | sempat -50% setahun {100*f(z or [0]):.0f}%")
    beda(">=3 kurang 0 bendera", lambda B: sum(B) >= 3, lambda B: sum(B) == 0, "*"); beda(">=2 kurang 0 bendera", lambda B: sum(B) >= 2, lambda B: sum(B) == 0)
    for k, nm in enumerate(("B1 kering", "B2 jauh puncak", "B3 liar", "B4 tanpa dividen")): beda(nm+" sendiri", lambda B: B[k], lambda B: not B[k])
    for k, nm in enumerate(("B1", "B2", "B3", "B4")): beda(f"tanpa {nm}: >=2 kurang 0", lambda B: sum(B)-B[k] >= 2, lambda B: sum(B)-B[k] == 0)
    beda("yang liar: >=3 kurang 1 bendera", lambda B: B[2] and sum(B) >= 3, lambda B: B[2] and sum(B) == 1)
    for lb, sar in (("LIAR", 1), ("TIDAK LIAR", 0)):
        for g in (0, 1, 2, 3):
            u = [x[4] for x, d, B in E if B[2] == sar and sum(B)-B[2] == g and x[4] is not None]
            if len(u) >= 50: print(f"  risiko, {lb}, {g} bendera lain: sempat -50% setahun {100*f(u):.0f}% ({len(u)})")
    J = defaultdict(lambda: defaultdict(list)); [J[x[2][:4]][min(3, sum(B))].append(x[4]) for x, d, B in E if x[4] is not None]
    print("  per tahun sempat -50% (0 | 3+ bendera):", " ".join(f"{t} {100*f(v[0]):.0f}|{100*f(v[3]):.0f}" for t, v in sorted(J.items()) if len(v[0]) >= 10 and len(v[3]) >= 10))
    sh = defaultdict(list); [sh[x[0], x[1]].append(B[1]) for x, d, B in E]
    for lb, ck in (("PASAR JATUH (>=30% saham <=50% puncak)", lambda v: v >= .3), ("pasar lain", lambda v: v < .3)):
        W = [(x, d, B) for x, d, B in E if ck(f(sh[x[0], x[1]])) and x[4] is not None]
        if W: print(f"  {lb}: {len({(x[0], x[1]) for x, _, _ in W})} tanggal, tahun {sorted({x[2][:4] for x, _, _ in W})} |", " ".join(f"{g}: {100*f(u):.0f}% ({len(u)})" for g in range(4) if len(u := [x[4] for x, d, B in W if min(3, sum(B)) == g]) >= 20))
