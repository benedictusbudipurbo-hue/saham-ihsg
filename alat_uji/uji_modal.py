# PROTOKOL_modal.txt. python uji_modal.py <cache> <folder harga bei>
import csv, glob, json, os, random, statistics as st, sys
from collections import deque
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_irisan import bar_bei
GS = (0, 5, 10, 15); NS = (1, 3, 5, 10, 20); MD = (5, 10, 25, 100)
def muat(a):
    """-> kode, {hari jual-beli: (indeks harga, bid, offer, tutup)}, {hari putus: dekat puncak} untuk saham likuid"""
    p, T, S = a; b = bar_bei(p); m = len(b)
    if m < 270: return None
    ix = {t: i for i, t in enumerate(T)}; hs = {T[i+1] for i in S}; pt = {T[i] for i in S}; c = [1.0]; nl = [x["nl"] for x in b]; dq = deque(); NE = {}
    for x, y in zip(b, b[1:]): r = y["c"]/x["c"]; c.append(c[-1]*(r if .6 < r < 1.6 else 1))
    for q in range(m):
        while dq and c[dq[-1]] <= c[q]: dq.pop()
        dq.append(q)
        if dq[0] <= q-250: dq.popleft()
        t = b[q]["t"]
        if t in pt and q >= 250 and b[q]["v"] and st.median(nl[q-59:q+1]) >= 1e9: NE[t] = c[q]/c[dq[0]]
    if not NE: return None
    BO = {r["date"]: (float(r["bid"] or 0), float(r["offer"] or 0), float(r["close"] or 0)) for r in csv.DictReader(open(p)) if r["date"] in hs}; H = {}; q = 0; lalu = None
    for t in sorted(hs):
        while q < m and b[q]["t"] <= t: lalu = c[q]; q += 1
        if lalu: H[t] = (lalu, *BO.get(t, (0, 0, 0)))
    return os.path.basename(p)[:-4], H, NE
def main_sim(a):
    """satu geseran: jalankan semua sel"""
    s, J, ih = a; o = []; rd = random.Random(300+s)
    for jn in ("puncak", "semua"):
        Q = [(None if d is None else frozenset(d if jn == "puncak" else b), [k for k in (d if jn == "puncak" else b) if k in sb] if d is not None else [], h) for d, b, h in J for sb in [set(b)]]
        for N in NS:
            for md in MD:
                for _ in range(250):
                    kas = md*1e6; pg = {}; pk = kas; dd = 0; ng = []
                    for D, CL, H in Q:
                        for k in pg: pg[k][0] *= H[k][0]/pg[k][1]; pg[k][1] = H[k][0]
                        nil = kas+sum(x[0] for x in pg.values()); pk = max(pk, nil); dd = min(dd, nil/pk-1)
                        for k in [k for k in pg if D is None or k not in D]: v = pg.pop(k)[0]; _, bd, _, cl = H[k]; kas += v*(bd/cl*(1-.0025) if bd and cl else .9)
                        if D is None: break
                        kos = N-len(pg); cal = [k for k in rd.sample(CL, min(len(CL), N+kos)) if k not in pg][:kos] if kos else []
                        for z, k in enumerate(cal):
                            ip, _, of, cl = H[k]; lot = int(kas/(kos-z)/(of*100*1.0015))
                            if lot: kas -= lot*100*of*1.0015; pg[k] = [lot*100*cl, ip]
                        t = kas+sum(x[0] for x in pg.values()); ng.append(kas/t)
                    o.append((jn, N, md, 100*(kas/(md*1e6)-1), 100*dd, 100*st.fmean(ng), 100*(kas/(md*1e6)-1) > ih))
    return o
if __name__ == "__main__":
    C, FB = sys.argv[1:3]; I = [(x["t"], x["c"]) for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; T = [t for t, _ in I]; ci = [c for _, c in I]; n = len(T)
    M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= "2021-02-20"] for s in GS}; S = sorted({i for L in M.values() for i in L})
    with Pool(3) as pl:
        R = {x[0]: x[1:] for x in pl.imap_unordered(muat, [(p, T, S) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))], chunksize=12) if x}; TG = []
        for s in GS:
            J = []; IH = [i for i in M[s] if sum(T[i] in v[1] for v in R.values()) >= 50]
            for i in IH:
                t, b = T[i], T[i+1]; U = sorted((k for k, v in R.items() if t in v[1] and b in v[0]), key=lambda k: (-R[k][1][t], k)); m = max(3, len(U)//5)
                J.append((set(U[:m]), {k for k in U if R[k][0][b][2] and R[k][0][b][3]}, {k: v[0][b] for k, v in R.items() if b in v[0]}))
            J = [(sorted(d), b, h) if i < len(J)-1 else (None, b, h) for i, (d, b, h) in enumerate(J)]; J = [(d, sorted(b), h) for d, b, h in J]; TG.append((s, J, 100*(ci[IH[-1]+1]/ci[IH[0]+1]-1)))
        print("IHSG", [f"{x[2]:+.0f}" for x in TG], "bulan", [len(x[1]) for x in TG], "besar daftar", [round(st.fmean(len(d) for d, _, _ in x[1] if d)) for x in TG], flush=True); O = [y for x in pl.imap_unordered(main_sim, TG) for y in x]
    for N in NS:
        for md in MD:
            a, k = ([x for x in O if x[:3] == (jn, N, md)] for jn in ("puncak", "semua")); mk = st.median(x[3] for x in k); q = sorted(x[3] for x in a); w = [100*st.fmean(x[6] for x in a), 100*st.fmean(x < 0 for x in q), 100*st.fmean(x > mk for x in q)]
            print(f"{N:2d} saham Rp{md:3d} jt: >IHSG {w[0]:3.0f}% rugi {w[1]:3.0f}% >median kendali {w[2]:3.0f}% | tengah {st.median(q):+5.0f} 10% terburuk {q[len(q)//10]:+4.0f} dd {st.median(x[4] for x in a):4.0f} kas {st.fmean(x[5] for x in a):3.0f}% | kendali >IHSG {100*st.fmean(x[6] for x in k):3.0f}% rugi {100*st.fmean(x[3] < 0 for x in k):3.0f}% tengah {mk:+4.0f}", "CUKUP" if w[0] >= 90 and w[1] <= 20 and w[2] >= 80 else "")
