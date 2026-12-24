# PROTOKOL_pilih5.txt. python uji_pilih5.py <cache> <folder harga bei>
import csv, glob, json, os, random, statistics as st, sys
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_irisan import bar_bei
from uji_modal import GS, muat
CR = ("S0", "S1", "S2", "S3"); UND = 1000
def dua(a):
    x = muat(a)
    if not x: return None
    b = bar_bei(a[0]); r = [None]; v = {}
    for p, q in zip(b, b[1:]): y = q["c"]/p["c"]; r.append(y-1 if .6 < y < 1.6 else 0)
    ix = {z["t"]: i for i, z in enumerate(b)}
    for t in x[2]: i = ix[t]; v[t] = st.pstdev(r[i-59:i+1])
    return *x, v
def sim(a):
    s, ms, J, ih, SK = a; o = []; rd = random.Random(310+s+len(ms))
    for cr in CR:
        for N in (5, 10):
            for _ in range(UND):
                kas = 1e7; pg = {}; pk = kas; dd = 0
                for D, CL, TN, H in J:
                    for k in pg: pg[k][0] *= H[k][0]/pg[k][1]; pg[k][1] = H[k][0]
                    nil = kas+sum(x[0] for x in pg.values()); pk = max(pk, nil); dd = min(dd, nil/pk-1)
                    for k in [k for k in pg if D is None or k not in D]: v = pg.pop(k)[0]; _, bd, _, cl = H[k]; kas += v*(bd/cl*(1-.0025) if bd and cl else .9)
                    if D is None: break
                    kos = N-len(pg)
                    if not kos: continue
                    L = TN if cr in ("S2", "S3") else CL; cal = [k for k in rd.sample(L, len(L)) if k not in pg]
                    if cr in ("S1", "S3"):
                        sd = {SK.get(k, "?") for k in pg}; dp, bl = [], []
                        for k in cal: z = SK.get(k, "?"); (bl if z in sd else dp).append(k); sd.add(z)
                        cal = dp+bl
                    cal = cal[:kos]
                    for z, k in enumerate(cal):
                        ip, _, of, cl = H[k]; lot = int(kas/(kos-z)/(of*100*1.0015))
                        if lot: kas -= lot*100*of*1.0015; pg[k] = [lot*100*cl, ip]
                o.append((cr, N, ms, s, 100*(kas/1e7-1), 100*dd, 100*(kas/1e7-1) > ih))
    return o
if __name__ == "__main__":
    C, FB = sys.argv[1:3]; I = [(x["t"], x["c"]) for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; T = [t for t, _ in I]; ci = [c for _, c in I]; n = len(T)
    B = list(csv.DictReader(open(os.path.join(A, "..", "daftar_emiten.csv"), encoding="utf-8-sig"))); kk = "kode" if "kode" in B[0] else list(B[0])[0]; SK = {r[kk]: r.get("sektor") or "?" for r in B}
    M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= "2021-02-20"] for s in GS}; S = sorted({i for L in M.values() for i in L})
    with Pool(3) as pl:
        R = {x[0]: x[1:] for x in pl.imap_unordered(dua, [(p, T, S) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))], chunksize=12) if x}; TG = []; ns = []
        for s in GS:
            IH = [i for i in M[s] if sum(T[i] in v[1] for v in R.values()) >= 50]
            for ms, U in (("penuh", IH), ("s.d. 2023", [i for i in IH if T[i] < "2024-01-20"]), ("2024-", [i for i in IH if T[i] >= "2024"])):
                J = []
                for i in U:
                    t, b = T[i], T[i+1]; X = sorted((k for k, v in R.items() if t in v[1] and b in v[0]), key=lambda k: (-R[k][1][t], k)); D = X[:max(3, len(X)//5)]; H = {k: v[0][b] for k, v in R.items() if b in v[0]}; CL = [k for k in D if H[k][2] and H[k][3]]; TN = sorted(CL, key=lambda k: (R[k][2][t], k))[:max(10, len(CL)//2)]; J.append((frozenset(D) if i != U[-1] else None, CL, TN, H)); ns.append((len({SK.get(k, "?") for k in D}), sum(SK.get(k, "?") == "?" for k in D)))
                TG.append((s, ms, J, 100*(ci[U[-1]+1]/ci[U[0]+1]-1), SK))
        print("sektor per daftar", round(st.fmean(x[0] for x in ns), 1), "tanpa sektor", round(st.fmean(x[1] for x in ns), 1), flush=True); O = [y for x in pl.imap_unordered(sim, TG) for y in x]
    p10 = lambda q: sorted(q)[len(q)//10]; E = {}
    for N in (5, 10):
        for cr in CR:
            a = [x for x in O if x[:3] == (cr, N, "penuh")]; E[cr, N] = (p10([x[4] for x in a]), st.median(x[5] for x in a), st.median(x[4] for x in a)); w = [p10([x[4] for x in O if x[:3] == (cr, N, m)]) for m in ("s.d. 2023", "2024-")]; g = [p10([x[4] for x in a if x[3] == s]) for s in GS]; E[cr, N] += (w, g); e, z = E[cr, N], E["S0", N]
            u = [e[0]-z[0] >= 5, e[1]-z[1] >= 3, e[2]-z[2] >= -15, all(p > q for p, q in zip(w, z[3])) and sum(p > q for p, q in zip(g, z[4])) >= 3]
            print(f"N={N:2d} {cr}: >IHSG {100*st.fmean(x[6] for x in a):3.0f}% rugi {100*st.fmean(x[4] < 0 for x in a):2.0f}% tengah {e[2]:+5.0f} 10% terburuk {e[0]:+4.0f} dd {e[1]:4.0f} | paruh {w[0]:+4.0f} {w[1]:+4.0f} | geseran", [f"{x:+.0f}" for x in g], "" if cr == "S0" else u)
