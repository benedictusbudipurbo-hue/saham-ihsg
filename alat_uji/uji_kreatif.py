# PROTOKOL_kreatif.txt. python uji_kreatif.py <folder prices BEI> <jkse_lama.json>
import csv, glob, json, math, os, random, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
MS = lambda t: 0 if t < "2022" else 1 if t < "2024" else 2; fr = lambda c: 1 if c < 200 else 2 if c < 500 else 5 if c < 2000 else 10 if c < 5000 else 25
PS = [x.split("-") for x in "ASII-UNTR ASII-AALI ASII-AUTO UNTR-ASII INDF-ICBP INDF-SIMP SIMP-LSIP EMTK-SCMA EMTK-BUKA BMTR-MNCN BHIT-BMTR MEDC-AMMN SRTG-ADRO SRTG-TBIG SRTG-MDKA SRTG-MPMX BRPT-TPIA BRPT-BREN BRPT-CUAN TPIA-CDIA CUAN-PTRO LPKR-SILO LPKR-LPCK MLPL-LPPF MLPL-MPPA PNLF-PNBN PNIN-PNLF ADRO-ADMR ADRO-AADI BUMI-BRMS MDKA-MBMA MDKA-EMAS PANI-CBDK RAJA-RATU DSSA-SMAR INKP-TKIM TLKM-MTEL BBRI-AGRO BBCA-BBCA WIKA-WEGE WIKA-WTON PTPP-PPRO WSKT-WSBP ADHI-ADCP KLBF-ENAK MAPI-MAPA MAPI-MAPB ERAA-ERAL JPFA-CPIN CTRA-CTRA SMGR-SMCB SMGR-SMBR BSDE-DUTI ANTM-NIKL INDY-PTRO ELSA-PGAS ACES-ACES TOWR-SUPR HRUM-NICL DOID-DOID GGRM-GGRM BNBR-VKTR BNBR-BUMI ENRG-BNBR BMRI-BRIS BBNI-BBNI GIAA-GMFI AKRA-AKRA".split() if x.split("-")[0] != x.split("-")[1]]
def satu(p):
    k = os.path.basename(p)[:-4]; b = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try: b.append((r["date"], *[float(r[q] or 0) for q in ("high", "low", "close", "previous", "volume", "value", "bid", "offer", "frequency")]))
        except ValueError: pass
    b = [x for x in b if x[0] <= "2026-12-21" and x[3] > 0 and x[4] > 0]; n = len(b)
    if n < 90: return k, {}, [], [], []
    K = [1.0]; [K.append(K[-1]*x[3]/x[4]) for x in b[1:]]; H = [K[i]*max(b[i][1], b[i][3])/b[i][3] for i in range(n)]; L = [K[i]*(min(b[i][2], b[i][3]) if b[i][2] > 0 else b[i][3])/b[i][3] for i in range(n)]
    s = [0.0, 0.0]; [s.append(s[-1]+math.log(max(H[i], K[i-1])/min(L[i], K[i-1]))**2) for i in range(1, n)]; E = []; D = []; R = []; md = 0
    for i in range(61, n-5):
        t, h, l, c, pr, v, nl, bd, of, fq = b[i]
        if i % 5 == 1 or not md: md = st.median(x[6] for x in b[i-60:i]); tk0 = st.median(x[6]/x[9] for x in b[i-60:i] if x[9]) if any(x[9] for x in b[i-60:i]) else 0
        if md < 1e9 or not v or not b[i+1][5]: continue
        y = K[i]; g = c/pr-1; a = (H[i+1]/y >= 1.02, L[i+1]/y <= .98, max(H[i+1:i+6])/y >= 1.05, min(L[i+1:i+6])/y <= .95, K[i+5]/y > 1.004, K[i+5]/y < .996)
        sg = math.sqrt(.3*(s[i+1]-s[i-4])/5+.4*(s[i+1]-s[i-19])/20+.3*(s[i+1]-s[i-59])/60); tk = 0 if sg < .03 else 1 if sg < .045 else 2 if sg < .07 else 3; D.append((t, tk, a))
        rg = math.log(max(H[i], K[i-1])/min(L[i], K[i-1])); R.append((MS(t), round(sg, 4), round(rg, 4), max(H[i+1]/y-1, 1-L[i+1]/y) >= .05, max(H[i+1]/y-1, 1-L[i+1]/y) < .03, max(max(H[i+1:i+6])/y-1, 1-min(L[i+1:i+6])/y) < .05, t, md))
        e = []; z = nl/fq/tk0 if fq and tk0 else 0
        for th in (3, 5):
            if z >= th: e.append(f"ukuran >={th}x, harga "+("diam" if abs(g) < .02 else "naik >=2%" if g > 0 else "turun <=-2%"))
        if 0 < z <= .4 and g >= .05: e.append("ukuran <=0,4x, harga naik >=5%")
        if bd > 0 and of > 0:
            f = round((of-bd)/fr(bd)); sf = "1 fraksi" if f <= 1 else ">=3 fraksi" if f >= 3 else None
            if sf: e.append(("tutup di harga jual, " if c == of else "tutup di harga beli, " if c == bd else "tutup di tengah, ")+sf)
        E += [(t, tk, q, k, a) for q in e]
    return k, {b[i][0]: (K[i], b[i][3]/b[i][4]-1, b[i][6]) for i in range(n)}, E, D, R
def cetak(A, G):
    F = ("besok +2%", "besok -2%", "5h +5%", "5h -5%", "5h naik", "5h turun"); ll = 0
    for q, L in sorted(A.items()):
        M = [[e for e in L if MS(e[0]) == m] for m in range(3)]
        if min(map(len, M)) < 30: print("  ", q, "n", [len(m) for m in M], "sedikit"); continue
        o = []; ok = False
        for j, f in enumerate(F):
            p = [(100*sum(e[4][j] for e in m)/len(m), 100*st.fmean(G[e[0], e[1]][j+1]/G[e[0], e[1]][0] for e in m if G[e[0], e[1]][0])) for m in M]; lo = all(a >= (80 if j < 4 else 70) and a-u >= 10 for a, u in p); ok |= lo
            if lo or min(a-u for a, u in p) >= 5: o.append(("**" if lo else "")+f+" "+"/".join(f"{a:.0f}" for a, _ in p)+" ("+"/".join(f"{u:.0f}" for _, u in p)+")")
        ll += ok; print("LOLOS" if ok else "  ", q, "n", "/".join(str(len(m)) for m in M), "|", " | ".join(o) or "biasa saja")
    print("   lolos", ll, "dari", len(A))
if __name__ == "__main__":
    with Pool(3) as pl: X = pl.map(satu, glob.glob(os.path.join(sys.argv[1], "*.csv")), chunksize=12)
    G = defaultdict(lambda: [0]*7); A = defaultdict(list); HR = {x[0]: x[1] for x in X}
    for x in X:
        for t, tk, a in x[3]: g = G[t, tk]; g[0] += 1; [g.__setitem__(j+1, g[j+1]+a[j]) for j in range(6)]
        for e in x[2]: A[e[2]].append(e)
    print("CA CB"); cetak(A, G); DD = {x[0]: x for x in X}; print("CC induk-anak"); A = defaultdict(list); tkm = {}
    def sl(k):
        if k not in tkm: T = sorted(HR[k]); tkm[k] = (T, {t: i for i, t in enumerate(T)}, [HR[k][t][0] for t in T])
        return tkm[k]
    act = {x[0]: {d[0]: (d[1], d[2]) for d in x[3]} for x in X if any(x[0] in q for q in PS)}
    for u, w in PS:
        if u not in HR or w not in HR: continue
        for a, b, nm in ((u, w, "anak bergerak, induk diam -> induk"), (w, u, "induk bergerak, anak diam -> anak")):
            for t, (tk, r) in act.get(a, {}).items():
                y = HR[b].get(t)
                if not y or abs(HR[a][t][1]) >= .02: continue
                if y[1] >= .07: A[nm+" | naik >=7%"].append((t, tk, nm, a, r))
                if y[1] <= -.05: A[nm+" | turun <=-5%"].append((t, tk, nm, a, r))
    cetak(A, G)
    def balik(ps):
        o = [[0, 0] for _ in range(3)]
        for u, w in ps:
            if u not in HR or w not in HR: continue
            T = [t for t in sl(u)[0] if t in HR[w]]; q = [math.log(HR[u][t][0]/HR[w][t][0]) for t in T]; la = -99
            for i in range(120, len(T)-20):
                if i-la < 20: continue
                x = q[i-120:i]; m = st.fmean(x); d = st.pstdev(x)
                if d and abs(q[i]-m) >= 2*d: la = i; z = o[MS(T[i])]; z[0] += 1; z[1] += any(abs(v-m) <= abs(q[i]-m)/2 and (v-m)*(q[i]-m) >= 0 or (v-m)*(q[i]-m) < 0 for v in q[i+1:i+21])
        return " | ".join(f"n{a} {100*b/max(1, a):.0f}%" for a, b in o)
    random.seed(4); kk = [k for k in {k for q in PS for k in q} if k in HR]; print("   selisih kembali setengah jalan 20 hari:", balik(PS), "| pasangan acak:", balik([random.sample(kk, 2) for _ in range(len(PS)*2)]))
    print("CD radar"); R = [r for x in X for r in x[4]]
    for nm, j, th, besar in (("BESAR besok >=5%", 3, .90, True), ("TENANG besok <3%", 4, .95, False), ("TENANG 5 hari <5%", 5, .95, False)):
        dt = [r for r in R if r[0] < 2]; print("  ", nm, "dasar", [f"{100*st.fmean(r[j] for r in R if r[0] == m):.0f}" for m in range(3)]); best = None
        for v2 in ((0, .1, .15, .2, .25) if besar else (9, .03, .02, .015)):
            for v1 in ((.05, .06, .07, .08, .09, .1, .12, .14) if besar else (.03, .025, .022, .02, .018, .016, .014, .012)):
                f = (lambda r: r[1] >= v1 and r[2] >= v2) if besar else (lambda r: r[1] <= v1 and r[2] <= v2); q = [[r[j] for r in R if r[0] == m and f(r)] for m in range(3)]
                if min(map(len, q[:2])) >= 200 and min(st.fmean(x) for x in q[:2]) >= th and (best is None or len(q[0])+len(q[1]) > best[0]): best = (len(q[0])+len(q[1]), v1, v2, [f"{100*st.fmean(x):.1f} n{len(x)}" for x in q if x])
        print("     terpilih (gejolak, rentang hari ini):", best)
    r = json.load(open(sys.argv[2]))["chart"]["result"][0]; W = timezone(timedelta(hours=7)); d = [(datetime.fromtimestamp(t, W), c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]; c = [x[1] for x in d]; print("CE purnama")
    fase = lambda t: ((t-datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)).total_seconds()/86400 % 29.530588)
    for nm, x0 in (("purnama", 14.765), ("bulan baru", 0)):
        o = []
        for a, z in ((1990, 2008), (2008, 2027)):
            I = [i for i in range(len(c)-5) if a <= d[i][0].year < z]; e = [i for i in I if min(abs(fase(d[i][0])-x0), 29.53-abs(fase(d[i][0])-x0)) <= 1]; o.append(" ".join(f"{w}h n{len(e)} naik {100*sum(c[i+w] > c[i] for i in e)/len(e):.0f}% (biasa {100*sum(c[i+w] > c[i] for i in I)/len(I):.0f})" for w in (1, 5)))
        print("  ", nm, " | ".join(o))
