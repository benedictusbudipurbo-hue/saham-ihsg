# PROTOKOL_bintang.txt. python uji_bintang.py luar <negara4,divluar> <merata,divmerata> | indo <cache/tgl> <lama> <div> | bei <harga bei> <div>
import glob, json, os, sys, time, statistics as st
from bisect import bisect_left, bisect_right
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tgl, tt, f, AKHIR
TH = int(os.environ.get("TAHAN", 120)); RAMAI = os.environ.get("RAMAI")
def saham(a):
    dv = a[0][4]; KK = a[1]; a = a[0]; m, b = baca(a[:4]); K = KK.get(m, []); ak = AKHIR.get(m, "9"); n = len(b); O = []; p = os.path.join(dv, ("s_" if a[0] == "luar" else "")+a[1]+".json")
    if n < 330 or len(K) < 330: return O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; bk = [0]*(n+1); L = [0]*(n+1); pd = {}; DT = []
    if os.path.exists(p):
        for t, u in json.load(open(p)):
            t = time.strftime("%Y-%m-%d", time.gmtime(t+25200)) if not isinstance(t, str) else t; j = bisect_left(T, t)
            if u and 0 < j < n and u <= .3*c[j-1]: pd[j] = pd.get(j, 0)+u; DT.append(t)
    DT.sort(); R = [1.0]*n
    for i in range(n):
        bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5); L[i+1] = L[i]+(w[i] > 0)
        if i: R[i] = R[i-1]*(c[i]+pd.get(i, 0))/c[i-1]
    pos = lambda t: bisect_right(T, t)-1
    for t in range(271, len(K)-TH-1, 20):
        i = pos(K[t]); y, z = K[t+1], K[t+1+TH]
        if i < 270 or T[i] < K[t-3] or z > ak or T[-1] < z and a[0] != "bei" or L[i+1]-L[i-59] < 45 or bk[i+1] != bk[i-269]: continue
        md = st.median(w[i-59:i+1]); j, e = pos(y), pos(z)
        if m == "ID" and md < 1e9 or bk[e+1] != bk[j+1]: continue
        lm = st.median(w[i-269:i-19]); th = f"{int(K[t][:4])-1}{K[t][4:]}"
        O.append((m, K[t], R[e]/R[j]-1, c[i]/max(c[i-249:i+1]), -st.pstdev(c[q]/c[q-1]-1 for q in range(i-248, i+1)), bisect_right(DT, K[t]) > bisect_right(DT, th), bool(lm) and f(w[i-19:i+1]) >= lm, md, min(c[j:e+1]) <= .7*c[j]))
    return O
if __name__ == "__main__":
    md, args = sys.argv[1], sys.argv[2:]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], s.split(",")[0], "", s.split(",")[1]) for s in args for p in glob.glob(os.path.join(s.split(",")[0], "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, args[0], args[1], args[2]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(args[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(args[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], args[0], "", args[1]) for p in glob.glob(os.path.join(args[0], "*.csv"))]
    G = defaultdict(list)
    with Pool(3) as p:
        C = defaultdict(lambda: defaultdict(int)); [C[m].__setitem__(t, C[m][t]+1) for m, d in p.imap_unordered(tgl, [a[:4] for a in A], chunksize=8) for t in d]
        KL = {m: sorted(t for t, q in d.items() if q >= (8 if md == "indo" else max(3, .15*max(d.values())))) for m, d in C.items()}
        [G[x[0], x[1]].append(x) for r in p.imap_unordered(saham, [(a, KL) for a in A], chunksize=8) for x in r]
    TANPA = os.environ.get("TANPA", ""); UJ = [defaultdict(list) for _ in range(3)]; US = [defaultdict(list) for _ in range(3)]
    S = {g: [] for g in range(5)}; HS = {k: defaultdict(list) for k in ("4", "b1", "naik3")}; PM = {k: defaultdict(list) for k in HS}; REL = {g: defaultdict(list) for g in (1, 2, 3, 4)}
    for (m, t), w in G.items():
        if RAMAI: s = st.median(x[7] for x in w); w = [x for x in w if x[7] >= s]
        if len(w) < 30: continue
        n = len(w)//3; a1 = sorted(x[3] for x in w)[-n]; a2 = sorted(x[4] for x in w)[-n]; u = f(x[2] for x in w); B = defaultdict(list); b1 = []
        for x in w:
            g = (x[3] >= a1 and "1" not in TANPA)+(x[4] >= a2 and "2" not in TANPA)+(x[5] and "3" not in TANPA)+(x[6] and "4" not in TANPA)+len(TANPA)*(g0 := 0); q4 = g == 4-len(TANPA); q0 = g <= 1-min(1, len(TANPA)); [((U[t[:4]]).append((q4, v))) for U, v in zip(UJ, (x[2] > 0, x[2] > u, x[8])) if q4 or q0]; B[max(1, g)].append(x[2]); S[g].append((x[2] > 0, x[2] > u, x[8], x[2])); x[3] >= a1 and b1.append(x[2])
        for g, v in B.items():
            if len(v) >= 3: REL[g][t[:4]].append(f(v)-u)
        if min(len(B[4]), len(B[1])) >= 3: d = f(B[4])-f(B[1]); HS["4"][t[:4]].append(d); PM["4"][m].append(d); d = f(B[4])-f(b1); HS["b1"][t[:4]].append(d); PM["b1"][m].append(d)
    for k, nm in (("4", "4 bintang - (0-1)"), ("b1", "4 bintang - dekat puncak saja")):
        y = [f(v) for _, v in sorted(HS[k].items())]; h = len(y)//2
        if len(y) < 4: print(nm, "kurang data"); continue
        gr = [[f(v) for m, v in PM[k].items() if (m in ("HK", "KL", "SZ", "TW")) == g] for g in (0, 1)]
        print(f"{nm:30s} {100*f(y):+.1f}% t {tt(y)/1.2:+.1f} tahun + {sum(v > 0 for v in y)}/{len(y)} paruh {100*f(y[:h]):+.1f}/{100*f(y[h:]):+.1f} | tanpa short {100*f(gr[0] or [0]):+.1f} merata {100*f(gr[1] or [0]):+.1f} | "+" ".join(f"{m} {100*f(v):+.0f}({len(v)})" for m, v in sorted(PM[k].items()))+("" if md == "luar" else " | "+" ".join(f"{q} {100*f(v):+.0f}" for q, v in sorted(HS[k].items()))))
    print("  lawan rata-rata bursa: "+" | ".join(f"{'0-1' if g == 1 else g}: {100*f(f(v) for v in REL[g].values()):+.1f}%" for g in REL if REL[g]))
    print("  "+" | ".join(f"{g} bintang n {len(s)} untung {100*f(x[0] for x in s):.0f}% menang {100*f(x[1] for x in s):.0f}% sempat -30% {100*f(x[2] for x in s):.0f}% tengah {100*st.median(x[3] for x in s):+.0f}" for g, s in S.items() if s))
    o = []
    for U, nm in zip(UJ, ("untung", "menang", "sempat -30%")):
        y = [(f(a), f(b)) for _, v in sorted(U.items()) if min(len(a := [z for q, z in v if q]), len(b := [z for q, z in v if not q])) >= 20]
        if len(y) > 3: d = [a-b for a, b in y]; sg = 1 if f(d) > 0 else -1; o.append(f"{nm} {100*f(a for a, _ in y):.0f} lawan {100*f(b for _, b in y):.0f}% beda {100*f(d):+.0f} t {tt(d)/1.2:+.1f} searah {sum(sg*z > 0 for z in d)}/{len(d)}")
    print("  UKURAN KEDUA per tahun: "+" | ".join(o))
    for lb, ck in (("PASAR JATUH", lambda v: v >= .3), ("pasar lain", lambda v: v < .3)):
        Q = defaultdict(list); nt = set()
        for (m, t), w in G.items():
            if len(w) < 30 or not ck(f(x[3] <= .5 for x in w)): continue
            nt.add((m, t[:4])); n = len(w)//3; a1 = sorted(x[3] for x in w)[-n]; a2 = sorted(x[4] for x in w)[-n]; u = f(x[2] for x in w)
            [Q[max(1, (x[3] >= a1)+(x[4] >= a2)+x[5]+x[6])].append((x[2] > 0, x[2] > u, x[8])) for x in w]
        print(f"  {lb} ({len(nt)} bursa-tahun): "+" | ".join(f"{'0-1' if g == 1 else g}: {'/'.join(f'{100*f(x[i] for x in v):.0f}' for i in range(3))} (n {len(v)})" for g, v in sorted(Q.items())))
