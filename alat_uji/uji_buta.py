# PROTOKOL_buta.txt: pola terkunci di harga sebelum 2011. python uji_buta.py <folder lama> <jkse_lama.json>
import csv, glob, json, math, os, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
W = timezone(timedelta(hours=7)); fr = lambda c: 1 if c < 200 else 5 if c < 500 else 10 if c < 2000 else 25 if c < 5000 else 50; bt = lambda p: .35 if p <= 200 else .25 if p <= 5000 else .20
def satu(a):
    p, en, MF = a; d = json.load(open(p)); k = os.path.basename(p)[:-5]
    if not d["b"] or d["b"][0][0] > "2010-09": return [], {}, {}, 0
    b = []
    for t, o, h, l, c, v in d["b"]:
        f = math.prod(r for s, r in d.get("s", []) if s > t); c *= f; b.append((t, (o or 0)*f, max((h or 0)*f, c), min((l or 9e9)*f, c), c, (v or 0)/f, f))
    n = len(b); c = [x[4] for x in b]; g = [0]+[b[i][4]/(b[i-1][4]*b[i][6]/b[i-1][6])-1 for i in range(1, n)]; K = [1.0]; [K.append(K[-1]*(1+x)) for x in g[1:]]
    H = [K[i]*b[i][2]/c[i] for i in range(n)]; L = [K[i]*b[i][3]/c[i] for i in range(n)]; s = [0.0, 0.0]; [s.append(s[-1]+math.log(max(H[i], K[i-1])/min(L[i], K[i-1]))**2) for i in range(1, n)]
    def kunci(i):
        x = b[i]; q = x[4]/(1+g[i]); C = x[4]
        if not x[5] or abs(g[i]) >= .36 or "2008-09" <= x[0] < "2009-02": return 0
        if C >= x[2]*.9999 and g[i] > .09 and (C+fr(C))/q-1 > bt(q)+1e-9: return 1
        if C <= x[3]*1.0001 and g[i] < -.04 and q > 14 and (C-fr(C*.999))/q-1 < -bt(q)-1e-9: return -1
        return 0
    E = []; B = defaultdict(lambda: [0]*12); Z = {}; lk = -99; md = 0; zz = [0]*n; aneh = 0
    for i in range(1, n): zz[i] = kunci(i); aneh += abs(g[i]) > .36
    for i in range(61, n):
        t = b[i][0]
        if t > "2010-12-31": break
        if i % 5 == 1 or not md: md = st.median(x[5]*x[4] for x in b[i-59:i+1])
        if not b[i][5]: continue
        v20 = sum(x[5] for x in b[i-19:i+1])/20; S = .07 <= g[i] < .36 and b[i][5] >= 5*v20; lk0 = lk
        if S: lk = i
        if md < 1e9 or i+21 >= n or any(abs(x) > .36 for x in g[i+1:i+22]): continue
        y = K[i]; m = K[i+1]; o1 = K[i]*(b[i+1][1]*b[i][6]/b[i+1][6])/c[i] if b[i+1][1] > 0 and b[i+1][5] else 0; o1 = 0 if o1 and abs(o1/y-1) > .36 else o1
        r = (H[i+1] >= y*1.02, L[i+1] <= y*.98, L[i+1] <= y*.95, min(L[i+1:i+6]) <= y*.95, None if not o1 else min(L[i+1:i+11]) <= o1*.98, min(L[i+1:i+11]) <= y*.98, max(H[i+2:i+22]) >= m*1.08, max(H[i+2:i+22]) >= m*1.05)
        q = B[t[:7]]; q[8] += 1; q[9] += r[4] is not None
        for j in range(8): q[j] += bool(r[j])
        z = zz[i]; e = E.append
        if z > 0: e((t, k, "ara", r[0], 0))
        if z < 0:
            e((t, k, "arb", r[1], 1)); vv = sum(x[5] for x in b[i-20:i])/20
            if c[i] >= 124 and (b[i][5] <= .3*vv or zz[i-1] == zz[i-2] == -1): e((t, k, "arb_dalam", r[2], 2))
        if not z and g[i] < 0 and zz[i-1] == 1: e((t, k, "lepas", r[3], 3))
        if S:
            if r[4] is not None: e((t, k, "lonjakan", r[4], 4))
            e((t, k, "lonjakan dari tutup", r[5], 5))
        if .15 <= g[i] < .36 and not S and i-lk0 > 10 and r[4] is not None: e((t, k, "calon", r[4], 4))
        if K[i]/K[i-5]-1 <= -.15: e((t, k, "pantul", r[6], 6))
        if en and K[i]/K[i-60]-1 >= .5 and sum(x[5] for x in b[i-4:i+1])/5 >= 2*sum(x[5] for x in b[i-59:i+1])/60: e((t, k, "energi", r[7], 7))
        a5, a20, a60 = ((s[i+1]-s[i+1-w])/w for w in (5, 20, 60)); dd = math.sqrt(.6*a20+.4*a60)
        if dd > 0:
            sg = math.sqrt(.3*a5+.4*a20+.3*a60)*MF.get(t, 1); tk = 0 if dd < .03 else 1 if dd < .045 else 2 if dd < .07 else 3; q = Z.setdefault((t[:7], tk), [[] for _ in range(4)])
            for j, x in enumerate((math.log(H[i+1]/y), math.log(y/L[i+1]), math.log(max(H[i+1:i+6])/y), math.log(y/min(L[i+1:i+6])))): q[j].append(round(x/sg, 2))
    return E, dict(B), Z, aneh
if __name__ == "__main__":
    r = json.load(open(sys.argv[2]))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; ih = [(datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"), c, h or c, l or c) for t, c, h, l in zip(r["timestamp"], q["close"], q["high"], q["low"]) if c]; s = [0.0, 0.0]
    for i in range(1, len(ih)): s.append(s[-1]+math.log(max(ih[i][2], ih[i-1][1])/min(ih[i][3], ih[i-1][1]))**2)
    MF = {ih[i][0]: (((s[i+1]-s[i-4])/5)/((s[i+1]-s[i-59])/60))**.125 for i in range(60, len(ih)) if s[i+1] > s[i-4]}; sk = {x["kode"]: x["sektor"] for x in csv.DictReader(open("daftar_emiten.csv", encoding="utf-8"))}
    with Pool(3) as pl: R = pl.map(satu, [(p, sk.get(os.path.basename(p)[:-5]) == "Energy", MF) for p in glob.glob(os.path.join(sys.argv[1], "*.json"))], chunksize=10)
    B = defaultdict(lambda: [0]*12); E = [e for x in R for e in x[0]]; Z = defaultdict(lambda: [[] for _ in range(4)])
    for _, b, z, _ in R:
        for m, v in b.items(): B[m] = [x+y for x, y in zip(B[m], v)]
        for m, v in z.items(): [Z[m][j].extend(v[j]) for j in range(4)]
    print("hari-saham likuid", sum(v[8] for v in B.values()), "| gerak >36%:", sum(x[3] for x in R), "| per tahun", {y: sum(v[8] for m, v in B.items() if m[:4] == y) for y in sorted({m[:4] for m in B})})
    for nm in ("ara", "arb", "arb_dalam", "lepas", "lonjakan", "lonjakan dari tutup", "calon", "pantul", "energi"):
        o = []
        for a, z in (("2000", "2011"), ("2000", "2006"), ("2006", "2009"), ("2009", "2011")):
            q = [e for e in E if e[2] == nm and a <= e[0] < z]
            if q: j = q[0][4]; o.append(f"n{len(q)} {100*sum(e[3] for e in q)/len(q):.0f}% (biasa {100*st.fmean(B[e[0][:7]][j]/max(1, B[e[0][:7]][9 if j == 4 else 8]) for e in q):.0f})")
            else: o.append("n0")
        gk = defaultdict(list); [gk[e[1]].append(e[3]) for e in E if e[2] == nm]; print(f"{nm:20s} SEMUA {o[0]} | 2000-05 {o[1]} | 2006-08 {o[2]} | 2009-10 {o[3]} | saham {len(gk)}, satu suara {100*st.fmean(st.fmean(v) for v in gk.values()):.0f}%" if gk else nm+" -")
    M = sorted({m for m, _ in Z}); T = defaultdict(lambda: [0, 0]); bl = defaultdict(lambda: [0, 0])
    for mi in range(12, len(M)):
        for tk in range(4):
            if (M[mi], tk) not in Z: continue
            for j in range(4):
                h = sorted(x for m in M[mi-12:mi] if (m, tk) in Z for x in Z[m, tk][j])
                if len(h) < 300: continue
                qq = h[math.ceil(.95*len(h))-1]; ok = sum(x <= qq for x in Z[M[mi], tk][j]); n = len(Z[M[mi], tk][j])
                for key in ((j, M[mi][:4]), (j, "SEMUA")): T[key][0] += ok; T[key][1] += n
                bl[j, M[mi]][0] += ok; bl[j, M[mi]][1] += n
    for j, nm in enumerate(("atas besok", "bawah besok", "atas 5h", "bawah 5h")): print("batas", nm, " ".join(f"{y}:{100*a/b:.1f}" for (jj, y), (a, b) in sorted(T.items()) if jj == j), "| terburuk", sorted((round(100*a/b), m) for (jj, m), (a, b) in bl.items() if jj == j and b >= 200)[:3])
