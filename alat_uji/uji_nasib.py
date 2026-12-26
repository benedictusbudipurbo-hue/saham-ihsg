# PROTOKOL_nasib.txt. python uji_nasib.py <cache/tgl> <lama> <div> <harga bei>
import csv, glob, json, os, random, statistics as st, sys, time
from bisect import bisect_left, bisect_right
from collections import defaultdict
from multiprocessing import Pool
f = st.fmean; HR = (1, 3, 5, 10); TH = range(2005, 2026)
def gabung(k, C, FL):
    p, q = os.path.join(C, k+"_15th.json"), os.path.join(FL, k+".json"); y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(p)) if x.get("c")] if os.path.exists(p) else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(q))["b"] if x[4]] if os.path.exists(q) else []
    if y and l:
        d = dict((x[0], x[1]) for x in l); s = next((x[1]/d[x[0]] for x in y if x[0] in d), None)
        l = [(t, c*(s or 1), v/(s or 1)) for t, c, v in l if t < y[0][0]] if s else []
    return l+y
def saham(a):
    k, C, FL, DV = a; b = gabung(k, C, FL); n = len(b); O = []; I = None
    if n < 120: return O, I
    T = [x[0] for x in b]; c = [x[1] for x in b]; p = os.path.join(DV, k+".json"); D = [(time.strftime("%Y-%m-%d", time.gmtime(t+25200)), u) for t, u in json.load(open(p))] if os.path.exists(p) else []
    R = [1.0]*n; dd = defaultdict(float)
    for t, u in D:
        j = bisect_left(T, t)
        if 0 < j < n and 0 < u < c[j-1]*.6: dd[j] += u
    buruk = []
    for j in range(1, n):
        g = c[j]/c[j-1]; R[j] = R[j-1]*(c[j]+dd.get(j, 0))/c[j-1]
        if g > 5 or g < .1: buruk.append(j)
    ada = lambda i, j: any(i < q <= j for q in buruk)
    for y in TH:
        i = bisect_left(T, f"{y}-01-01")
        if i < 60 or i >= n or T[i][:7] != f"{y}-01" or st.median(b[q][1]*b[q][2] for q in range(i-60, i)) < 1e9: continue
        for h in HR:
            z = f"{y+h}-01-01"
            if z > "2027-01-01": continue
            j = bisect_right(T, z)-1
            if z == "2027-01-01": j = n-1
            if j > i and not ada(i, j): O.append((y, h, k, R[j]/R[i], min(c[i:j+1])/c[i]-1, T[j]))
    if T[0] >= "2011-06" and n > 70 and not ada(0, 60): I = (k, T[0], [(T[q][:7], R[q]) for q in range(60, n) if q == 60 or T[q][:7] != T[q-1][:7]], buruk[:1])
    return O, I
def bei(p):
    b = []; g = 1.0; pc = None; S = "2020-01"
    for r in csv.DictReader(open(p)):
        c, pv = float(r["close"] or 0), float(r["previous"] or 0)
        if not c: continue
        if pc and pv and abs(pv/pc-1) > .001: g *= pc/pv
        pc = c; b.append((r["date"], c*g, float(r["value"] or 0)))
    if not b or b[0][0] > "2020-01-10" or len(b) < 61 or st.median(x[2] for x in b[:60]) < 1e9: return None
    return os.path.basename(p)[:-4], b[-1][1]/b[0][1], b[-1][0], sum(x[2] for x in b[-20:])
if __name__ == "__main__":
    C, FL, DV, FB = sys.argv[1:5]; K = sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(FL, "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p})
    with Pool(3) as p: Z = p.map(saham, [(k, C, FL, DV) for k in K], chunksize=16); B = [x for x in p.imap_unordered(bei, glob.glob(os.path.join(FB, "*.csv")), chunksize=16) if x]
    E = [x for z, _ in Z for x in z]; W = defaultdict(list); [W[x[0], x[1]].append(x) for x in E]
    print("lama pegang | porsi saham mengalahkan deposito 4% (rata antar tahun mulai) | rugi | rugi >=50% | nilai tengah/th | rata-rata/th | tanpa 10% terbaik | tahun mulai dgn <50% menang | tanpa 10% terbaik kalah")
    for h in HR:
        Y = [y for y in TH if len(W[y, h]) >= 20]; d = 1.04**h; q = []
        for y in Y: v = sorted(x[3] for x in W[y, h]); q.append((f(x > d for x in v), f(x < 1 for x in v), f(x <= .5 for x in v), st.median(v), f(v), f(v[:-max(1, len(v)//10)]), len(v)))
        m = lambda j: f(x[j] for x in q); print(f"{h:2d} th ({len(Y)} tahun mulai, {f(x[6] for x in q):.0f} saham) | {100*m(0):.0f}% | {100*m(1):.0f}% | {100*m(2):.0f}% | {100*(st.median(x[3] for x in q)**(1/h)-1):+.1f}% | {100*(m(4)**(1/h)-1):+.1f}% | {100*(m(5)**(1/h)-1):+.1f}% | {sum(x[0] < .5 for x in q)}/{len(q)} | {sum(x[5] < d for x in q)}/{len(q)}")
        if h == 5: print("   per tahun mulai (menang/ n):", " ".join(f"{y}:{100*x[0]:.0f}%/{x[6]}" for y, x in zip(Y, q)))
    d = 1.04**6.98; v = sorted(x[1] for x in B); br = [x for x in B if x[2] < "2026-12-01"]; v0 = sorted(0 if x[2] < "2026-12-01" else x[1] for x in B)
    for nm, u in (("harga terakhir", v), ("hilang = nol", v0)): print(f"BEI resmi Jan 2020-Des 2026 (tanpa dividen, {len(u)} saham, {len(br)} sudah tidak ada; {nm}): menang deposito {100*f(x > d for x in u):.0f}%, rugi {100*f(x < 1 for x in u):.0f}%, rugi >=50% {100*f(x <= .5 for x in u):.0f}%, tengah {100*(st.median(u)-1):+.0f}%, rata {100*(f(u)-1):+.0f}%, tanpa 10% terbaik {100*(f(u[:-len(u)//10])-1):+.0f}%")
    print("dengan batas dividen +3%/th: menang", f"{100*f(x*1.03**6.98 > d for x in v):.0f}%")
    rnd = random.Random(76); Y = [y for y in TH if len(W[y, 5]) >= 20]; print("N3 jumlah saham acak, 5 tahun, sesudah biaya:")
    for m in (1, 3, 5, 10, 20, 50):
        u = [f(x[3] for x in rnd.sample(W[y, 5], min(m, len(W[y, 5]))))*.987 for y in (rnd.choice(Y) for _ in range(5000))]; print(f"  {m:2d}: menang deposito {100*f(x > 1.04**5 for x in u):.0f}% rugi {100*f(x < 1 for x in u):.0f}% rugi >=30% {100*f(x <= .7 for x in u):.0f}% tengah {100*(st.median(u)-1):+.0f}%")
    I = [i for _, i in Z if i and not i[3]]; A = {k: dict(i[2]) for k, (z, i) in zip(K, Z) if i}; L = defaultdict(dict)
    print("N4 IPO: calon", len(I)); LM = [(k, C, FL) for k in K]; G = {}
    for k in K:
        b = gabung(k, C, FL); u = {}
        for j in range(1, len(b)):
            if b[j][0][:7] != b[j-1][0][:7]: u[b[j][0][:7]] = (b[j][1], b[0][0], st.median(x[1]*x[2] for x in b[max(0, j-60):j]))
        G[k] = u
    H = [[], []]
    for k, t0, r, _ in I:
        a = r[0][0]; z = f"{int(a[:4])+3}{a[4:]}"; e = dict(r).get(z)
        if not "2012" <= a < "2024" or e is None or G[k].get(z) is None: continue
        O = [G[q][z][0]/G[q][a][0] for q in G if q != k and a in G[q] and z in G[q] and G[q][a][1] < f"{int(a[:4])-3}" and G[q][a][2] >= 1e9]
        if len(O) >= 30: p0 = next((G[k][m][0] for m in sorted(G[k]) if m >= a), None); H[a >= "2018"].append((G[k][z][0]/p0 > st.median(O), G[k][z][0]/p0, st.median(O)))
    for nm, h in zip(("2012-17", "2018-23"), H): print(f"  {nm}: {len(h)} IPO, mengalahkan nilai tengah saham lama {100*f(x[0] for x in h):.0f}%, tengah 3 th {100*(st.median(x[1] for x in h)-1):+.0f}% lawan {100*(st.median(x[2] for x in h)-1):+.0f}%")
