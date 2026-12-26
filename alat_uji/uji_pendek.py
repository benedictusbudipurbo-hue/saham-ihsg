# PROTOKOL_pendek.txt. python uji_pendek.py luar <negara4> <merata> | indo <cache/tgl> <lama> | bei <harga bei>
import csv, glob, os, sys, statistics as st
from bisect import bisect_right
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, tt, f, AKHIR
HZ = (1, 3, 5, 10); NM = ("", "TARIK MUNDUR", "TURUN 3 HARI PUNCAK", "TARIK KERING", "LETUP DALAM TREN", "HARI BERBALIK", "TIGA HIJAU", "DIAM DI PUNCAK", "JATUH SENDIRIAN")
def saham(a):
    m, b = baca(a); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]; n = len(b); O = []; D = []; BO = {}
    if n < 330: return m, O, D
    if a[0] == "bei": BO = {r["date"]: (float(r["bid"] or 0)/float(r["close"]), float(r["offer"] or 0)/float(r["close"])) for r in csv.DictReader(open(os.path.join(a[2], a[1]+".csv"))) if float(r["close"] or 0)}
    T = [q[0] for q in b]; c = [q[1] for q in b]; v = [q[2] for q in b]; r = [0]+[c[i]/c[i-1]-1 for i in range(1, n)]; P = [0]*(n+1); L = [0]*(n+1); bk = [0]*(n+1)
    for i in range(n): P[i+1] = P[i]+c[i]; L[i+1] = L[i]+(v[i] > 0); bk[i+1] = bk[i]+(i > 0 and not -.6 <= r[i] <= 1.5)
    ok = False; mv = 0; lalu = defaultdict(lambda: -99); let = -99; tp = [0]*n
    for i in range(250, n):
        if i % 10 == 0: ok = L[i]-L[i-60] >= 45 and (m != "ID" or st.median(c[q]*v[q] for q in range(i-60, i)) >= 1e9); mv = st.median(v[i-60:i]) if ok else 0
        if not ok or not v[i] or bk[i+1] != bk[i-249] or mv <= 0: continue
        D.append((T[i], max(-.35, min(.35, r[i])))); x = c[i]; E = []
        m200 = (P[i+1]-P[i-199])/200; m50 = (P[i+1]-P[i-49])/50; u = max(r[i], 0)+max(r[i-1], 0); w = -min(r[i], 0)-min(r[i-1], 0)
        if x > m200 and w > 0 and u/(u+w) < .1: E.append(1)
        t3 = r[i] < 0 and r[i-1] < 0 and r[i-2] < 0; m5 = c[i-4:i+1]; sempit = max(m5) <= 1.02*min(m5)
        if t3 or sempit:
            h = max(c[i-249:i+1])
            if t3 and x >= .9*h: E.append(2)
            if sempit and x >= .95*h: E.append(7)
        if sum(v[i-2:i+1])/3 <= .6*mv: h = max(c[i-9:i+1]); h >= max(c[i-59:i+1]) and .9 <= x/h <= .97 and E.append(3)
        if .04 <= r[i] <= .15 and v[i] >= 1.5*mv:
            if x > m50 > m200 and i-let > 10: E.append(4)
            let = i
        if r[i-1] <= -.05 and r[i] >= .02 and v[i] > v[i-1]: E.append(5)
        if all(.01 <= r[q] <= .05 for q in (i, i-1, i-2)) and v[i] > v[i-1] > v[i-2]: E.append(6)
        if x <= .9*c[i-5]: E.append(8)
        for e in E:
            if i-lalu[e] < 5: continue
            if e != 8: lalu[e] = i
            H = []
            for s in (0, 1):
                for hh in HZ:
                    j = i+s+hh
                    if j >= n or bk[j+1] != bk[i+s+1]: H.append(None); continue
                    k = None
                    if BO: bi, of = BO[T[j]][0], BO[T[i+s]][1]; k = c[j]*(bi or .93)/(c[i+s]*of)-1.004 if of else None
                    H.append((max(-.7, min(1, c[j]/c[i+s]-1)), T[i+s], T[j], k))
            O.append((e, m, T[i], T[i-5], H, a[1]))
    return m, O, D
if __name__ == "__main__":
    md, args = sys.argv[1], sys.argv[2:]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], s, "") for s in args for p in glob.glob(os.path.join(s, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, args[0], args[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(args[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(args[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], args[0], "") for p in glob.glob(os.path.join(args[0], "*.csv"))]
    K = []; X = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    with Pool(3) as p:
        for m, O, D in p.imap_unordered(saham, A, chunksize=8):
            K += O
            for t, r in D: x = X[m][t]; x[0] += r; x[1] += 1
    IX = {}
    for m, d in X.items():
        T = sorted(t for t, x in d.items() if x[1] >= 15); w = 1; I = []
        for t in T: w *= 1+d[t][0]/d[t][1]; I.append(w)
        IX[m] = (T, I)
    def ps(m, a, b): T, I = IX[m]; i, j = bisect_right(T, a)-1, bisect_right(T, b)-1; return I[j]/I[i]-1 if 0 <= i < j else None
    akhir = {}; G = defaultdict(lambda: defaultdict(list)); K.sort(key=lambda x: (x[5], x[2]))
    for e, m, t, t5, H, k in K:
        if m not in IX or not IX[m][0]: continue
        if e == 8:
            z = ps(m, t5, t); no = bisect_right(IX[m][0], t)
            if z is None or z < -.01 or no-akhir.get(k, -99) < 5: continue
            akhir[k] = no
        for q, h in enumerate(H):
            if h: z = ps(m, h[1], h[2]); z is not None and G[e, q][m, f"{t[:4]}-{(int(t[5:7])-1)//3}"].append((h[0]-z, h[0], h[3]))
    for e in range(1, 9):
        for q in range(8):
            g = G[e, q]; Q = defaultdict(list); M = defaultdict(list); al = [x for v in g.values() for x in v]
            for (m, z), v in g.items(): Q[z].append(f(x[0] for x in v)); M[m] += v
            y = [f(v) for _, v in sorted(Q.items())]
            if len(y) < 8: continue
            MM = {m: f(x[0] for x in v) for m, v in M.items() if len(v) >= 20}; s = 1 if f(y) > 0 else -1; k = len(y)//2; gr = [[v for m, v in MM.items() if (m in ("HK", "KL", "SZ", "TW")) == z] for z in (0, 1)]; kt = [x[2] for x in al if x[2] is not None]
            print(f"{'*' if q in (1, 2) else ' '}{NM[e]:20s}{'besok ' if q > 3 else 'tutup '}{HZ[q%4]:2d} hr {100*f(y):+.2f}% t {tt(y)/1.2:+.1f} paruh {100*f(y[:k]):+.2f}/{100*f(y[k:]):+.2f} bursa {sum(s*v > 0 for v in MM.values())}/{len(MM)} pendek- {100*f(gr[0] or [0]):+.2f} merata {100*f(gr[1] or [0]):+.2f} | mutlak {100*f(f(x[1] for x in v) for v in M.values()):+.2f} tengah {100*st.median(x[1] for x in al):+.2f} untung {100*f(x[1] > 0 for x in al):.0f} >0,6 {100*f(x[1] > .006 for x in al):.0f}" + (f" KETAT {100*f(kt):+.2f} untung {100*f(x > 0 for x in kt):.0f}" if kt else "") + f" n {len(al)}")
