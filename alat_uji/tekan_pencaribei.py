# uji tekan PROTOKOL_pencaribei.txt. python tekan_pencaribei.py <harga bei>
import glob, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uji_pencaribei as B
f = st.fmean
AT = {"NAIK sempit+sepi+naik60": (((15, 0), (19, 0), (21, 1)), 1), "TURUN asing rendah+tutup lemah+naik60 rendah": (((4, 0), (11, 0), (21, 0)), -1)}
if __name__ == "__main__":
    M = defaultdict(list)
    with Pool(3) as p:
        for k, O in p.imap(B.saham, [(x, 20) for x in sorted(glob.glob(os.path.join(sys.argv[1], "*.csv")))], 8): [M[t].append((k, C, h, ny)) for t, C, h, ny in O]
    def nilai(at, ar, lo, hi, bagi=3, batas=0, tanpa=()):
        X = {}; P = defaultdict(float); J = 0
        for t, w in M.items():
            if not lo <= t <= hi or len(w) < 40: continue
            u = f(min(3, q[2]) for q in w); w = [q for q in w if q[1][19] >= batas and q[0] not in tanpa]; n = len(w); S = set(range(n))
            for j, tg in at: o = sorted(range(n), key=lambda q: (w[q][1][j], w[q][0])); k = int(n/bagi); S &= set(o[n-k:] if tg else o[:k])
            g = [(w[q][0], 100*(w[q][3]-u) if ar > 0 else 100*(u-w[q][2])) for q in S if ar < 0 or w[q][3] is not None]
            if len(g) >= 2: X[t] = f(max(-150, min(150, x)) for _, x in g); J += len(g)
            for k, x in g: P[k] += x
        y = [X[t] for t in sorted(X)]; return y, P, J
    for nm, (at, ar) in AT.items():
        print(nm, "(+ = sesuai arah;", "harga nyata)" if ar > 0 else "harga tengah)")
        def tl(q, *a, **k): y, P, J = nilai(at, ar, *a, **k); print(f"  {q:28s} {f(y):+.2f}% t {B.tt(y):+.1f} bulan {len(y)} n {J}"); return P
        tl("masa pencari", "2020-07", "2023-03"); P = tl("masa penguji", "2023-07", "2027"); top = set(sorted(P, key=lambda k: -P[k])[:10]); tl("tanpa 10 penyumbang", "2023-07", "2027", tanpa=top); tl(">= Rp5 M", "2023-07", "2027", batas=5e9*60); tl("seperlima", "2023-07", "2027", bagi=5); tl("separuh", "2023-07", "2027", bagi=2)
        for y in range(2020, 2027): tl(str(y), f"{y}-01", f"{y}-12")
        print("  penyumbang:", ", ".join(f"{k} {P[k]:+.0f}" for k in sorted(P, key=lambda k: -P[k])[:5]))
