# PROTOKOL_akumulasi.txt. python uji_akumulasi.py luar <negara4> | indo <cache/tgl> <lama> | bei <harga bei>   (env HANYA=1,3 ; RM=3 ; DM=.05 ; BTS)
import csv, glob, os, sys, statistics as st
from bisect import bisect_right
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tgl, tt, f, AKHIR
HZ = (20, 60, 120); RM = float(os.environ.get("RM", 3)); DM = float(os.environ.get("DM", .05)); BTS = float(os.environ.get("BTS", 1e9))
NM = {1: "K1 AKUMULASI", 2: "K2 ramai naik", 3: "K3 ramai turun", 4: "K4 kering"}
def saham(a):
    m, b = baca(a[0]); K = a[1].get(m, []); ak = AKHIR.get(m, "9"); n = len(b); O = []; bei = a[0][0] == "bei"
    if n < 330 or len(K) < 330: return O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; L = [0]*(n+1); bk = [0]*(n+1); pos = lambda t: bisect_right(T, t)-1
    for i in range(n): L[i+1] = L[i]+(w[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5)
    if bei: R = {r["date"]: [float(r[z] or 0) for z in ("foreign_buy", "foreign_sell", "volume", "value", "frequency")] for r in csv.DictReader(open(os.path.join(a[0][2], a[0][1]+".csv")))}; S = [R[q] for q in T]
    for t in range(271, len(K)-22, 20):
        i = pos(K[t])
        if i < 270 or T[i] < K[t-3] or L[i+1]-L[i-59] < 45 or bk[i+1] != bk[i-269] or m == "ID" and st.median(w[i-59:i+1]) < BTS: continue
        lm = st.median(w[i-269:i-19])
        if lm <= 0: continue
        j = pos(K[t+1]); H = []
        for h in HZ:
            if t+1+h >= len(K) or K[t+1+h] > ak: H.append(None); continue
            q = pos(K[t+1+h]); H.append(c[q]/c[j]-1 if (bei or T[-1] >= K[t+1+h]) and bk[q+1] == bk[j+1] else None)
        if H[0] is None: continue
        s20 = max(c[j:pos(K[t+61])+1])/c[j] >= 1.2 if H[1] is not None else None
        ds = None
        if H[1] is not None:
            z = [y/c[j] for y in c[j+1:pos(K[t+61])+1]]; nu = next((q for q, y in enumerate(z) if y >= 1.2), 999); nd = next((q for q, y in enumerate(z) if y <= .8), 999); ds = (nu < 999, nd < 999, nu < 999 or nd < 999, nu < nd, nd < nu)
        sd = st.pstdev(c[q]/c[q-1]-1 for q in range(i-59, i+1))
        O.append((m, t, K[t], H, f(w[i-19:i+1])/lm, sum(x > 1.5*lm for x in w[i-19:i+1]), c[i]/c[i-20]-1, s20, a[0][1], pec(S, i) if bei else None, ds, sd))
    return O
def pec(S, i):
    u, y = S[i-19:i+1], S[i-269:i-19]; vo = sum(z[2] for z in u); fr, f0 = sum(z[4] for z in u), sum(z[4] for z in y); y3 = sum(z[3] for z in y)
    return (sum(z[0]-z[1] for z in u)/vo if vo else 0, (sum(z[3] for z in u)/fr)/(y3/f0) if fr and f0 and y3 else 1)
def kelas(x):
    if x[4] >= RM and x[5] >= 10: return 1 if abs(x[6]) <= DM else 2 if x[6] > DM else 3
    return 4 if x[4] <= float(os.environ.get("KR", .5)) and abs(x[6]) <= DM else 0
if __name__ == "__main__":
    md, X = sys.argv[1:3]
    if md == "indo": A = [(md, k, X, sys.argv[3]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(sys.argv[3], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(X, "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[2:-5] if md == "luar" else os.path.basename(p)[:-4], X, "") for p in glob.glob(os.path.join(X, "s_*.json" if md == "luar" else "*.csv")) if not os.path.basename(p).startswith("s__")]
    with Pool(3) as p:
        C = defaultdict(lambda: defaultdict(int)); [C[m].__setitem__(t, C[m][t]+1) for m, d in p.imap_unordered(tgl, A, chunksize=8) for t in d]
        KL = {m: sorted(t for t, q in d.items() if q >= (8 if md == "indo" else max(3, .15*max(d.values())))) for m, d in C.items()}
        G = defaultdict(list); [G[x[0], x[1]].append(x) for r in p.imap_unordered(saham, [(a, KL) for a in A], chunksize=8) for x in r]
    G = {q: w for q, w in G.items() if len(w) >= 20}; MS = {"indo": ("2012", "2019"), "luar": ("2016",), "bei": ("2023",)}[md]
    PC = {"K1a asing beli": lambda z: z[0] >= .05, "K1b asing jual": lambda z: z[0] <= -.05, "K1c transaksi membesar": lambda z: z[1] >= 1.5, "K1d transaksi mengecil": lambda z: z[1] <= .67}
    DF = [(k, NM[k], None) for k in map(int, os.environ.get("HANYA", "1,2,3,4").split(","))]+([(1, a, u) for a, u in PC.items()] if md == "bei" and os.environ.get("PECAH") else [])
    for k, nama, sar in DF:
        E = []
        for q, w in G.items():
            bi = [x for x in w if .67 <= x[4] <= 2]
            if len(bi) >= 5: E += [(x, sorted(bi, key=lambda y: abs(y[6]-x[6]))[:5], w) for x in w if kelas(x) == k and (not sar or sar(x[9]))]
        print(f"\n{nama}: {len(E)} kejadian", {m: sum(x[0][0] == m for x in E) for m in sorted({x[0][0] for x in E})})
        for h, vs in ((1, 1), (0, 1), (2, 1), (1, 2)):
            Z = defaultdict(list); M = defaultdict(list); d = []
            for x in E:
                if x[0][3][h] is None or not (y := [z[3][h] for z in x[vs] if z[3][h] is not None]): continue
                u = x[0][3][h]-f(y); Z[x[0][2][:4]+("a" if x[0][2][5:7] < "07" else "b")].append(u); M[x[0][0]].append(u); d.append(u)
            Z = {b: f(w) for b, w in sorted(Z.items()) if len(w) >= 5}
            if len(Z) < 4: print("  kurang kejadian", len(d)); continue
            T = tt(list(Z.values())); sg = 1 if T > 0 else -1; B = {m: f(w) for m, w in M.items() if len(w) >= 30}; mm = [[z for b, z in Z.items() if sum(b >= y for y in MS) == g] for g in range(len(MS)+1)]
            print(f"  {'*' if (h, vs) == (1, 1) else ' '}{HZ[h]:3d} hari kurang {'kembar' if vs == 1 else 'pasar '} {100*f(Z.values()):+.2f}% t {T:+.1f} ({len(Z)}) | tengah {100*st.median(d):+.1f} menang {100*f(x > 0 for x in d):.0f}% | masa", " ".join(f"{100*f(w):+.1f}" if w else "-" for w in mm), f"| searah {sum(sg*z > 0 for z in B.values())}/{len(B)}", " ".join(f"{m} {100*z:+.1f}" for m, z in sorted(B.items())))
        if os.environ.get("DUA"):
            print("   DUA SISI 60 hari         +20%  -20%  salah satu  +dulu  -dulu")
            vk = lambda x: sorted((y for y in x[2] if .67 <= y[4] <= 2 and y[10]), key=lambda y: abs(y[11]-x[0][11]))[:5]; W = [x for x in E if x[0][10]]
            for nm, Q in (("kejadian", [x[0] for x in W]), ("kembar gerak", [y for x in W for y in x[1] if y[10]]), ("kembar gejolak", [y for x in W for y in vk(x)])): print(f"   {nm:22s}", "".join(f"{100*f(y[10][r] for y in Q):7.0f}" for r in range(5)), f"| gejolak {100*f(y[11] for y in Q):.1f}%")
        u = [(x[0], x[1]) for x in E if x[0][7] is not None]
        if u: print(f"   60 hari: rugi {100*f(x[3][1] < 0 for x, _ in u):.0f}% (kembar {100*f(z[3][1] < 0 for _, y in u for z in y if z[3][1] is not None):.0f}) | sempat naik >=20% {100*f(x[7] for x, _ in u):.0f}% (kembar {100*f(z[7] for _, y in u for z in y if z[7] is not None):.0f})")
