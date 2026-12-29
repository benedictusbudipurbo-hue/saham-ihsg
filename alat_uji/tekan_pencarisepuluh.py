# uji tekan N1 (puncak250 TINGGI + besartransaksi rendah + pasar NAIK, 120 hari), PROTOKOL_pencarisepuluh.txt
# python tekan_pencarisepuluh.py indo <cache> <lama> | bei <harga bei>
import csv, glob, os, statistics as st, sys
os.environ.update(HARI="120", BUANG="1"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import defaultdict
from multiprocessing import Pool
import uji_pencari as U
from uji_modalpemegang import baca, tgl
f = st.fmean; tt = U.tt; H = 120
def satu(a):
    m, O = U.saham(a); T = [q[0] for q in baca(a)[1]]; E = {}
    for i in range(256, len(T)-H-0):
        if i+1 < len(T) and T[i][:7] != T[i+1][:7] and i+H < len(T): E[T[i][:7]] = (T[i], T[i+H])
    Q = {}
    if a[0] == "bei": Q = {r["date"]: (float(r.get("bid") or 0), float(r.get("offer") or 0), float(r["close"] or 0)) for r in csv.DictReader(open(os.path.join(a[2], a[1]+".csv")))}
    return a[1], [(t, x, h, (Q.get(E[t][0]), Q.get(E[t][1])) if t in E else None) for t, x, h in O]
if __name__ == "__main__":
    jn, *a = sys.argv[1:]
    if jn == "indo": A = [(jn, k, a[0], a[1]) for k in sorted({os.path.basename(q)[:-5] for q in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(q)[:-10] for q in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in q})]
    else: A = [(jn, os.path.basename(q)[:-4], a[0], "") for q in sorted(glob.glob(os.path.join(a[0], "*.csv")))]
    B = defaultdict(list)
    with Pool(3) as p:
        for k, O in p.imap(satu, A, 8): [B[t].append((k, x, h, q)) for t, x, h, q in O]
    bl = sorted(B); v = 1; lv = {}
    for t in bl: v *= f(min(3, q[1][1]) for q in B[t]); lv[t] = v
    def pilih(min_tr=0, tanpa=(), ramai=False, cara="N1"):
        R = []; Y = {}
        for z, t in enumerate(bl):
            w = sorted(B[t], key=lambda q: q[1][19]); w = w[len(w)//3:]; n = len(w)
            if n < 25 or z < 10 or lv[t] < f(lv[s] for s in bl[z-9:z+1]): continue
            u = f(min(3, q[2]) for q in w); k = n//3; P = set(sorted(range(n), key=lambda q: (w[q][1][5], q))[n-k:]); s = P & set(range(k)) if cara == "N1" else set(sorted(range(n), key=lambda q: (w[q][1][5], q))[n-n//5:])
            s = [w[q] for q in s if w[q][1][19] >= min_tr and w[q][0] not in tanpa]
            if len(s) >= 3: g = [(t, q[0], 100*max(-1, min(1.5, q[2]-u)), 100*u, q[3], q[2]) for q in s]; R += g; Y[t] = f(x[2] for x in g)
        return R, Y
    def tl(nm, R, Y):
        y = [Y[t] for t in sorted(Y)]; g = sorted(x[2] for x in R); h = len(y)//2
        if len(y) < 5: print(f"{nm:26s} sedikit"); return
        print(f"{nm:26s} {f(y):+.2f}% t {tt(y)/6**.5:+.3f} paruh {f(y[:h]):+.1f}/{f(y[h:]):+.1f} | menang {100*f(x > 0 for x in g):.0f} tengah {st.median(g):+.1f} tanpa 5% terbaik {f(g[:-max(1, len(g)//20)]):+.2f} | n {len(R)} saham {len({x[1] for x in R})} bulan {len(y)}")
    R, Y = pilih(); tl("N1", R, Y); js = defaultdict(float); [js.__setitem__(x[1], js[x[1]]+x[2]) for x in R]
    tl("T1 tanpa 20 penyumbang", *pilih(tanpa=set(sorted(js, key=lambda k: -js[k])[:20]))); tl("T2 dekat puncak 20%", *pilih(cara="P")); tl("T5 >= Rp5 M", *pilih(5e9))
    for lo, hi in (("2000", "2012"), ("2012", "2016"), ("2016", "2021"), ("2021", "2030")): tl(f"T3 {lo}-{int(hi)-1}", [x for x in R if lo <= x[0] < hi], {t: y for t, y in Y.items() if lo <= t < hi})
    if jn == "bei":
        N = defaultdict(list); ko = 0; ada = 0
        for t, k, d, u, q, h in R:
            if not q or not q[0] or not q[1]: ko += 1; continue
            (b0, o0, c0), (b1, o1, c1) = q
            if not o0 or not c0 or not c1: ko += 1; continue
            ada += 1; N[t].append(100*max(-1, min(1.5, (1+h)*(c0/o0)*((b1 or c1*.9)/c1)-1-.004-u/100)))
        y = [f(N[t]) for t in sorted(N)]; print(f"T4 offer->bid, sesudah biaya: selisih {f(y):+.2f}% t {tt(y)/6**.5:+.2f} | terisi {ada} kosong {ko} | tengah {st.median(z for v in N.values() for z in v):+.1f}")
