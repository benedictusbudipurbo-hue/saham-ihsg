# PROTOKOL_sahambaru.txt. python uji_sahambaru.py <harga bei>
import csv, glob, os, statistics as st, sys
from collections import Counter, defaultdict
from multiprocessing import Pool
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5 if len(d) > 2 and st.stdev(d) else 0
def saham(p):
    T, C, N, V, F = [], [], [], [], []; g = 1.0; pc = None
    for r in csv.DictReader(open(p)):
        c = float(r["close"] or 0); s = float(r["listed_shares"] or 0)
        if not c or not s: continue
        pv = float(r["previous"] or 0); fa = pc/pv if pc and pv and abs(pv/pc-1) > .001 else 1; g *= fa; pc = c
        T.append(r["date"]); C.append(c*g); N.append(s); V.append(float(r["value"] or 0)); F.append(fa)
    n = len(T); O = []; J = [1.0]*n                   # J = loncatan jumlah saham yang BUKAN pemecahan
    for i in range(1, n):
        q = N[i]/N[i-1]
        if abs(q-1) < .001: continue
        J[i] = 1.0 if any(abs(F[j]-1) > .02 and abs(q/F[j]-1) < .05 for j in range(max(0, i-15), min(n, i+16))) else q
    for i in range(250, n):
        if i+1 < n and T[i][:7] == T[i+1][:7]: continue
        m = st.median(V[i-59:i+1])
        if m < 1e9: continue
        gr = 1.0; ak = None
        for j in range(i-249, i+1):
            gr *= J[j]
            if J[j] >= 1.05: ak = i-j
        if not .2 <= gr <= 20: continue
        k = next((j for j in range(i+1, min(n, i+30)) if j+1 >= n or T[j][:7] != T[j+1][:7]), None)
        if k is None or T[k][:7] == T[i][:7]: continue
        jt = min(C[i+1:i+121])/C[i] <= .7 if i+120 < n else None
        O.append((T[i][:7], os.path.basename(p)[:-4], gr-1, C[k]/C[i]-1, C[i]/C[i-249]-1, ak, jt))
    return O
if __name__ == "__main__":
    with Pool(3) as p: E = [x for r in p.imap_unordered(saham, glob.glob(os.path.join(sys.argv[1], "*.csv")), chunksize=12) for x in r]
    B = defaultdict(list); [B[x[0]].append(x) for x in E if x[0] >= "2021"]; B = {m: v for m, v in B.items() if len(v) >= 50}
    print(len(B), "bulan", min(B), "-", max(B), "; saham per bulan", round(f(len(v) for v in B.values())))
    for nm, sg, cek in (("S1 bertambah >= 5%", -1, lambda x: x[2] >= .05), ("S2 bertambah >= 25%", -1, lambda x: x[2] >= .25), ("S3 berkurang >= 1%", 1, lambda x: x[2] <= -.01), ("  S1, 1-3 bulan", 0, lambda x: x[2] >= .05 and x[5] is not None and x[5] < 63), ("  S1, 4-12 bulan", 0, lambda x: x[2] >= .05 and x[5] is not None and x[5] >= 63), ("  tidak berubah", 0, lambda x: abs(x[2]) < .01)):
        D, K, n, U = [], [], [], Counter(); JT = [[], []]
        for m in sorted(B):
            v = B[m]; G = [x for x in v if cek(x)]
            for x in v:
                if x[6] is not None: JT[not cek(x)].append(x[6])
            if len(G) < 5: continue
            u = f(x[3] for x in v); D.append((m, f(x[3] for x in G)-u)); n.append(len(G)); s = sorted(x[4] for x in v); a, b = s[len(s)//3], s[2*len(s)//3]; tk = lambda x: (x[4] > a)+(x[4] > b); L = defaultdict(list); [L[tk(x)].append(x[3]) for x in v if not cek(x)]; K.append(f(x[3]-f(L[tk(x)]) for x in G if L[tk(x)]))
            for x in G: U[x[1]] += x[3]-u
        if len(D) < 24: print(nm, "tidak cukup:", len(D), "bulan"); continue
        d = [q for _, q in D]; h = [f(q for m, q in D if (m < "2024") == z) for z in (True, False)]; ok = sg*tt(d) >= 2.4 and all(sg*q > 0 for q in h) and sg*tt(K) >= 2
        print(f"{nm:22s} {len(d)} bln, {f(n):.0f} saham ({len(U)} nama) | {100*f(d):+.2f}%/bln t {tt(d):+.1f} | paruh {100*h[0]:+.2f}/{100*h[1]:+.2f} | gerak lalu mirip {100*f(K):+.2f} t {tt(K):+.1f} | jatuh >=30%: {100*f(JT[0]):.0f}% lawan {100*f(JT[1]):.0f}%", ("-> LOLOS" if ok else "-> tidak lolos") if sg else "")
    if len(sys.argv) > 2:      # pemeriksaan lanjutan
        import random
        A = {}; [A.setdefault(x[1], x) for x in sorted(E, key=lambda x: -x[2]) if x[2] >= .25]; print("\n(a) pertumbuhan terbesar:", " ".join(f"{k} {x[0]} +{100*x[2]:.0f}%" for k, x in list(A.items())[:45]))
        VG = {}
        for p in glob.glob(os.path.join(sys.argv[1], "*.csv")):
            R = [(r["date"], float(r["close"] or 0)/float(r["previous"])-1) for r in csv.DictReader(open(p)) if float(r["previous"] or 0) and float(r["close"] or 0)]
            for i in range(60, len(R)):
                if i+1 == len(R) or R[i][0][:7] != R[i+1][0][:7]: VG[os.path.basename(p)[:-4], R[i][0][:7]] = st.pstdev(q for _, q in R[i-59:i+1])
        for nm, bt in (("S1", .05), ("S2", .25)):
            Z = defaultdict(list); H = [[], []]; P = [[], []]
            for m, v in B.items():
                v = [x for x in v if x[6] is not None and (x[1], m) in VG]
                if len(v) < 50: continue
                s = sorted(VG[x[1], m] for x in v); b = [s[len(s)*q//5] for q in range(1, 5)]; tk = lambda x: sum(VG[x[1], m] >= q for q in b); L = defaultdict(list); [L[tk(x)].append(x[6]) for x in v if x[2] < .05]
                for x in v:
                    if x[2] >= bt and L[tk(x)]: e = f(L[tk(x)]); Z[x[1]].append(x[6]-e); H[m >= "2024"].append(x[6]-e); P[0].append(x[6]); P[1].append(e)
            d = [f(q) for q in Z.values()]; print(f"(b) {nm}: jatuh >=30% {100*f(P[0]):.0f}% lawan {100*f(P[1]):.0f}% pada gejolak mirip | per nama ({len(d)}) {100*f(d):+.1f} poin t {tt(d):+.1f} | paruh {100*f(H[0]):+.0f}/{100*f(H[1]):+.0f}")
