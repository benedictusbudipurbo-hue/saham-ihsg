# PROTOKOL_untung.txt EA ED. python uji_untung.py <folder prices BEI> <stocks.csv>
import csv, glob, math, os, statistics as st, sys
from collections import defaultdict
from multiprocessing import Pool
MS = lambda t: 0 if t < "2022" else 1 if t < "2024" else 2; HR = (5, 10, 20); BY = .006
def satu(a):
    p, LS = a; k = os.path.basename(p)[:-4]; b = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("high", "low", "close", "previous", "volume", "value", "bid", "offer", "listed_shares")]))
        except ValueError: pass
    b = [x for x in b if x[0] <= "2026-12-21" and x[3] > 0 and x[4] > 0]; n = len(b)
    if n < 30: return [], [], [], None
    g = [x[3]/x[4]-1 for x in b]; K = [1.0]; [K.append(K[-1]*(1+x)) for x in g[1:]]; H = [K[i]*max(b[i][1], b[i][3])/b[i][3] for i in range(n)]; L = [K[i]*(min(b[i][2], b[i][3]) if b[i][2] > 0 else b[i][3])/b[i][3] for i in range(n)]; V = [K[i]*b[i][6]/b[i][5]/b[i][3] if b[i][5] else 0 for i in range(n)]
    s = [0.0, 0.0]; [s.append(s[-1]+math.log(max(H[i], K[i-1])/min(L[i], K[i-1]))**2) for i in range(1, n)]
    A = [x[5] > 0 and x[3] == x[1] and x[8] == 0 and x[7] > 0 and g[i] >= .095 for i, x in enumerate(b)]; Z = [x[5] > 0 and x[3] <= (x[2] or x[3]) and x[7] == 0 and x[8] > 0 and g[i] <= -.045 for i, x in enumerate(b)]; E = []; D = []; X = []; md = 0; lk = -99
    def f(i):
        if i+1 >= n or not V[i+1] or not .5 < V[i+1]/K[i] < 1.6: return None
        return tuple(K[i+1+w]/V[i+1]-1 if i+1+w < n else None for w in HR)
    if LS.get(k, "0") >= "2020-01-02" and b[0][0][:7] == LS[k][:7]:
        i = next((i for i in range(1, min(60, n)) if b[i][5] and A[i-1] and not A[i]), None)
        if i and f(i): E.append((b[i][0], k, "IPO lepas ARA", f(i)))
    for i in range(61, n-1):
        if i % 5 == 1 or not md: md = st.median(x[6] for x in b[i-60:i])
        if md < 1e9 or not b[i][5]: continue
        r = f(i); t = b[i][0]; sg = math.sqrt(.3*(s[i+1]-s[i-4])/5+.4*(s[i+1]-s[i-19])/20+.3*(s[i+1]-s[i-59])/60); q = K[i]*math.exp(-1.4*sg); j = i+1
        if L[j] < q*.998 and b[j][5]: X.append((t, k, "beli di batas bawah, jual tutup hari itu", K[j]/min(q, H[j])-1-BY)); X += [(t, k, "beli di batas bawah, jual 5 hari", K[j+5]/min(q, H[j])-1-BY)] if j+5 < n else []
        if not r: continue
        D.append((t, r)); v20 = sum(x[5] for x in b[i-19:i+1])/20; e = []; S = .07 <= g[i] and b[i][5] >= 5*v20; vw = b[i][6]/b[i][5]
        if S: e.append("lonjakan")
        if .15 <= g[i] and not S and i-lk > 10: e.append("naik >=15%, volume <5x")
        if S: lk = i
        if A[i]: e.append("terkunci ARA")
        if Z[i]: e.append("terkunci ARB")
        if Z[i] and b[i][3] >= 124 and (b[i][5] <= .3*sum(x[5] for x in b[i-20:i])/20 or Z[i-1] and Z[i-2]): e.append("ARB lanjutan")
        if A[i-1] and not A[i] and g[i] < 0: e.append("kemarin ARA, tutup turun")
        if .4 <= b[i][4]/b[i-1][3] <= .97 and b[i][9] < 1.9*max(1, b[i-1][9]): e.append("ex rights")
        rg = s[i+1]-s[i]
        if sg >= .09 and rg >= .04: e.append("radar gerak besar")
        if sg <= .02 and rg <= .0004: e.append("saham tenang")
        if b[i][3]/vw >= 1.06 and b[i][5] >= 3*sum(x[5] for x in b[i-20:i])/20 and not A[i]: e.append("tutup >=6% di atas rata harian")
        if K[i]/K[i-5] <= .85:
            e.append("jatuh >=15% dalam 5 hari")
            if j+20 < n: tp = V[j]*1.08; X.append((t, k, "pantul: jual +8% atau hari ke-20", (.08 if max(H[j+1:j+21]) > tp else K[j+20]/V[j]-1)-BY))
        E += [(t, k, q, r) for q in e]
    mati = None
    if b[-1][0] < "2026-06-20" and n > 60:
        u = max(0, n-240); mati = (b[-1][0], k, K[-1]/K[u]-1, b[-1][3], st.median(x[6] for x in b[u:]) >= 1e9)
    return E, D, X, mati
if __name__ == "__main__":
    LS = {r["code"]: r["listing_date"] for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"))}
    with Pool(2) as pl: R = pl.map(satu, [(p, LS) for p in glob.glob(os.path.join(sys.argv[1], "*.csv"))], chunksize=15)
    B = defaultdict(lambda: [[0, 0.0] for _ in HR])
    for r in R:
        for t, v in r[1]:
            for z, y in zip(B[t], v):
                if y is not None: z[0] += 1; z[1] += y
    A = defaultdict(list); [A[e[2]].append(e) for r in R for e in r[0]]; print("EA rata-rata KOTOR dari harga rata-rata besok; [tengah]; biasa; t bulanan; %untung sesudah 0,6%")
    for nm, L in A.items():
        for j, w in enumerate(HR):
            if w == 10: continue
            o = []; rr = []; M = defaultdict(list)
            for m in range(3):
                q = [(e[3][j], B[e[0]][j][1]/B[e[0]][j][0], e[0]) for e in L if MS(e[0]) == m and e[3][j] is not None and B[e[0]][j][0]]
                if len(q) < 10: o.append(f"n{len(q)}"); rr.append(None); continue
                [M[t[:7]].append(a-c) for a, c, t in q]; rr.append(100*st.fmean(a for a, _, _ in q)); o.append(f"n{len(q)} {rr[-1]:+.1f} [{100*st.median(a for a, _, _ in q):+.1f}] biasa {100*st.fmean(c for _, c, _ in q):+.1f} untung {100*sum(a > BY for a, _, _ in q)/len(q):.0f}%")
            u = [st.fmean(v) for v in M.values()]; t = st.fmean(u)/(st.stdev(u)/len(u)**.5) if len(u) > 5 else 0; k_ = None not in rr; tag = "LAYAK BELI" if k_ and min(rr) > .6 and t >= 2 else "HINDARI" if k_ and max(rr) < -.6 and t <= -2 else ""
            print(f"  {tag:10s} {nm:30s} {w:2d}h", " | ".join(o), f"| t {t:+.1f}")
    X = defaultdict(list); [X[x[2]].append(x) for r in R for x in r[2]]; print("Khusus (sudah bersih biaya)")
    for nm, L in X.items(): print("  ", nm, " | ".join(f"n{len(q)} rata {100*st.fmean(q):+.2f}% tengah {100*st.median(q):+.1f}% untung {100*sum(x > 0 for x in q)/len(q):.0f}% terburuk5% {100*sorted(q)[len(q)//20]:.0f}%" for m in range(3) if (q := [x[3] for x in L if MS(x[0]) == m])))
    M = sorted(r[3] for r in R if r[3]); print("ED berhenti diperdagangkan", len(M), "| pernah likuid setahun terakhir", sum(m[4] for m in M), "| tengah setahun terakhir", f"{100*st.median(m[2] for m in M):+.0f}%", "| turun >50%", sum(m[2] < -.5 for m in M), "| tutup terakhir di Rp50 atau kurang", sum(m[3] <= 50 for m in M), [(m[1], m[0][:7], f"{100*m[2]:+.0f}%") for m in M if m[4]][:12])
