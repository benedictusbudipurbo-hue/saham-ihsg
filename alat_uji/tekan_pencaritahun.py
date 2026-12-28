# uji tekan Z1, PROTOKOL_pencaritahun.txt. python tekan_pencaritahun.py indo <div> <cache> <lama> | bei <div> <harga bei>
import glob, json, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uji_pencaritahun as T
f = st.fmean; tt = T.U.tt; TB = 12.5**.5
AT = {"Z1": ((9, 0), (11, 1)), "jarang dividen saja": ((9, 0),), "liar saja": ((11, 1),), "KEBALIKAN rajin+tenang": ((9, 1), (11, 0))}
if __name__ == "__main__":
    jn, dv, *a = sys.argv[1:]; div = lambda k: (json.load(open(os.path.join(dv, k+".json"))) or []) if os.path.exists(os.path.join(dv, k+".json")) else []
    A = [(jn, k, a[0], a[1]) for k in sorted({os.path.basename(q)[:-5] for q in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(q)[:-10] for q in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in q})] if jn == "indo" else [(jn, os.path.basename(q)[:-4], a[0], "") for q in sorted(glob.glob(os.path.join(a[0], "*.csv")))]
    M = defaultdict(list)
    with Pool(3) as p:
        for _, O in p.imap(T.saham, [(x, div(x[1])) for x in A], 8): [M[t].append((x, h)) for t, x, h in O]
    B = {t: sorted(w, key=lambda q: q[0][19])[len(w)//3:] for t, w in M.items()}; B = {t: w for t, w in B.items() if len(w) >= 25}
    def nilai(at, bagi=3, tanpa=(), lo="0", hi="9"):
        X = {}; R = []
        for t, w in B.items():
            if not lo <= t < hi: continue
            u = f(min(3, h) for _, h in w); w = [q for q in w if q[0][22] not in tanpa]; n = len(w); S = set(range(n)); k = int(n/bagi)
            for j, tg in at: o = sorted(range(n), key=lambda q: (w[q][0][j], q)); S &= set(o[n-k:] if tg else o[:k])
            if len(S) >= 3: g = [(w[q][0][22], 100*max(-1, min(1, u-w[q][1])), 100*w[q][1]) for q in S]; X[t] = f(x[1] for x in g); R += g
        y = [X[t] for t in sorted(X)]; return y, R
    al = [100*h for w in B.values() for _, h in w]; print(jn, "bulan", len(B), f"| semua saham: untung {100*f(h > 0 for h in al):.0f}, rugi >=30% {100*f(h <= -30 for h in al):.0f}, rugi >=50% {100*f(h <= -50 for h in al):.0f}, tengah {st.median(al):+.1f}, rata {f(al):+.1f}")
    def tl(nm, *a, **k):
        y, R = nilai(*a, **k)
        if len(y) < 5: print(f"  {nm:28s} sedikit"); return R
        h = [x[2] for x in R]; print(f"  {nm:28s} tertinggal {f(y):+.1f}% t {tt(y)/TB:+.1f} bulan {len(y)} n {len(R)} saham {len({x[0] for x in R})} | untung {100*f(x > 0 for x in h):.0f} rugi>=30 {100*f(x <= -30 for x in h):.0f} rugi>=50 {100*f(x <= -50 for x in h):.0f} tengah {st.median(h):+.1f}"); return R
    R = tl("Z1", AT["Z1"]); P = defaultdict(float)
    for k, x, _ in R: P[k] += x
    tl("tanpa 20 penyumbang", AT["Z1"], tanpa=set(sorted(P, key=lambda k: -P[k])[:20])); tl("seperlima", AT["Z1"], bagi=5); tl("separuh", AT["Z1"], bagi=2)
    for lo, hi in (("2000", "2012"), ("2012", "2016"), ("2016", "2021"), ("2021", "2030")): tl(f"{lo}-{int(hi)-1}", AT["Z1"], lo=lo, hi=hi)
    for nm in list(AT)[1:]: tl(nm, AT[nm])
