# PROTOKOL_pemimpin.txt. python uji_pemimpin.py luar <negara4,divluar> <merata,divmerata> | indo <cache/tgl> <lama> <div> | bei <harga bei> <div>
import glob, json, os, sys, time, statistics as st
from bisect import bisect_right
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tgl, tt, f, AKHIR
NM = ["C1 TAHAN", "C2 TENANG", "C3 DIVIDEN", "C4 BANGKIT DULU", "C5 BESAR"]; HZ = (60, 120, 250); BT = float(os.environ.get("BT", .3))
def saham(a):
    m, b = baca(a[0]); K = a[1].get(m, []); ak = AKHIR.get(m, "9"); n = len(b); O = []; bei = a[0][0] == "bei"; p = os.path.join(a[2], ("s_" if a[0][0] == "luar" else "")+a[0][1]+".json")
    if n < 330 or len(K) < 330: return O
    D = sorted(time.strftime("%Y-%m-%d", time.gmtime(t+25200)) for t, u in json.load(open(p)) if u) if os.path.exists(p) else []
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; L = [0]*(n+1); bk = [0]*(n+1); r = [0.0]*n; pos = lambda t: bisect_right(T, t)-1
    for i in range(n): r[i] = c[i]/c[i-1]-1 if i else 0; L[i+1] = L[i]+(w[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5)
    for t in range(271, len(K)-22, 20):
        i = pos(K[t])
        if i < 270 or T[i] < K[t-3] or L[i+1]-L[i-59] < 45 or bk[i+1] != bk[i-249]: continue
        md = st.median(w[i-59:i+1])
        if m == "ID" and md < 1e9: continue
        j = pos(K[t+1]); H = []; z = None
        for h in HZ:
            if t+1+h >= len(K) or K[t+1+h] > ak: H.append(None); continue
            q = pos(K[t+1+h]); ok = bk[q+1] == bk[j+1] and (bei or T[-1] >= K[t+1+h]); H.append(c[q]/c[j]-1 if ok else None)
            if h == 250 and ok: z = (max(c[j:q+1]) >= 1.5*c[j], min(c[j:q+1]) <= .5*c[j])
        th = f"{int(K[t][:4])-1}{K[t][4:]}"; O.append((m, t, K[t], H, (c[i]/max(c[i-249:i+1]), -st.pstdev(r[i-249:i+1]), bisect_right(D, K[t]) > bisect_right(D, th), c[i]/c[i-20], md), z, a[0][1]))
    return O
def muat(md, args):
    if md == "luar": S = [a.split(",") for a in args]; A = [((md, os.path.basename(p)[2:-5], x, ""), d) for x, d in S for p in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [((md, k, args[0], args[1]), args[2]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(args[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(args[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [((md, os.path.basename(p)[:-4], args[0], ""), args[1]) for p in glob.glob(os.path.join(args[0], "*.csv"))]
    with Pool(3) as p:
        C = defaultdict(lambda: defaultdict(int)); [C[m].__setitem__(t, C[m][t]+1) for m, d in p.imap_unordered(tgl, [a for a, _ in A], chunksize=8) for t in d]
        KL = {m: sorted(t for t, q in d.items() if q >= (8 if md == "indo" else max(3, .15*max(d.values())))) for m, d in C.items()}; G = defaultdict(list)
        [G[x[0], x[1]].append(x) for r in p.imap_unordered(saham, [(a, KL, d) for a, d in A], chunksize=8) for x in r]
    return {q: w for q, w in G.items() if len(w) >= 24}
def beda(w, k, h):
    """(atas kurang bawah, atas, bawah) atau None"""
    if k == 2: a, b = [x for x in w if x[4][2]], [x for x in w if not x[4][2]]
    else: s = sorted(w, key=lambda x: x[4][k]); n = len(s)//3; b, a = s[:n], s[-n:]
    y = lambda v: [x[3][h] for x in v if x[3][h] is not None]; u, v = y(a), y(b)
    return (f(u)-f(v), a, b) if min(len(u), len(v)) >= 6 else None
if __name__ == "__main__":
    md = sys.argv[1]; G = muat(md, sys.argv[2:]); J = {q for q, w in G.items() if f(x[4][0] <= .5 for x in w) >= BT}
    EP = {}; lalu = {}
    for m, t in sorted(J):
        if m not in lalu or t-lalu[m][0] > 120: lalu[m] = [t, G[m, t][0][2]]
        lalu[m][0] = t; EP[m, t] = (m, lalu[m][1][:7])
    print(f"tanggal pasar jatuh {len(J)}, episode {len(set(EP.values()))}:", " ".join(sorted({f'{m}{e}' for m, e in EP.values()})))
    for k, nm in enumerate(NM):
        for h in (1, 2) if md == "luar" else (0, 1, 2):
            E = defaultdict(list); A = []; B = []; R = {}
            for q in J:
                x = beda(G[q], k, h)
                if not x: continue
                E[EP[q]].append(x[0]); y = [z[3][h] for z in G[q] if z[3][h] is not None]; r = f(y); [T.extend((z[3][h] > r, z[5]) for z in g if z[3][h] is not None) for T, g in ((A, x[1]), (B, x[2]))]
            E = {e: f(v) for e, v in E.items()}
            if not E: continue
            Y = defaultdict(list); [Y[e[1][:4]].append(v) for e, v in E.items()]; y = [f(v) for _, v in sorted(Y.items())]; T = tt(y) if len(y) > 2 else 0; sg = 1 if f(y) > 0 else -1
            gr = [[v for e, v in E.items() if (e[0] in ("HK", "KL", "SZ", "TW")) == g] for g in (0, 1)]; lain = [z[0] for q in G if q not in J and (z := beda(G[q], k, h))]
            ek = lambda T, i: f(z[1][i] for z in T if z[1]) if any(z[1] for z in T) else 0
            print(f"{'*' if h == 1 else ' '}{nm:16s} {HZ[h]:3d}h {100*f(y):+6.1f}% t {T:+.1f} ({len(y)} tahun) | searah {sum(sg*v > 0 for v in E.values())}/{len(E)} episode | tanpa short {100*f(gr[0] or [0]):+.1f} merata {100*f(gr[1] or [0]):+.1f} | menang {100*f(z[0] for z in A):.0f} vs {100*f(z[0] for z in B):.0f}% | +50% {100*ek(A, 0):.0f}/{100*ek(B, 0):.0f} -50% {100*ek(A, 1):.0f}/{100*ek(B, 1):.0f} | pasar lain {100*f(lain):+.1f}" + ("" if md == "luar" else " | " + " ".join(f"{e[1]} {100*v:+.0f}" for e, v in sorted(E.items()))))
