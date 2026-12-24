# PROTOKOL_luar.txt. python uji_luar.py cari <folder> <keluar.json> | indo <cache> <lama> <jkse_lama> <bei> <keluar.json> | ambil <folder> | cari <folder> <keluar> long | nilai <a.json,b.json> <syarat bursa> <indo.json|->
import glob, json, math, os, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from itertools import accumulate
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_irisan import bar_bei
NM = ["naik6", "naik12_7", "musim", "maks20", "min20", "miring60", "hariNaik250", "gejolakBerubah", "sisiTurun", "umurPuncak", "jarakDasar", "lama4th", "volTren", "volNaik60", "lurus120", "dekat"]
# bursa dan masa tanpa short: (indeks, akhiran, batas akhir, kode)
N4 = {"Vietnam": ("-", ".VN", "2100", "VNM VIC VHM VRE HPG FPT SSI VCB BID CTG TCB MBB ACB STB VPB HDB TPB SHB EIB LPB VIB MSB OCB SSB GAS PLX POW PVD PVT PVS PVC PGV NT2 PPC REE GEX PC1 HDG KBC ITA NVL PDR DXG KDH NLG DIG CEO SCR HDC NBB QCG HAG HNG TTF MWG PNJ DGW FRT PET MSN SAB BHN KDC SBT VHC ANV IDI ASM FMC HVG DBC PAN GTN BAF HSG NKG SMC POM TLH VGS DPM DCM BFC LAS DGC CSV GVR PHR DPR TRC DRC CSM SRC HT1 BCC BTS CTD HBC VCG FCN CII LCG HHV C4G VCI HCM VND SHS MBS FTS BSI CTS AGR VIX ORS BVH BMI PVI MIG BIC GMD HAH VOS VSC TCL VTO VIP TMS SCS HVN VJC SKG DHG IMP TRA DMC DBD OPC TNH JVC BMP NTP AAA APH DNP RAL PAC GMC TCM TNG MSH STK VGT EVE GIL PTB SAV VCS VGC CTI KSB DHA NNC HCC BWE TDM SJD VSH CHP TBC SBA TMP KHP SHP S4A SJS TDH HQC FLC LDG TCH IJC BCG AST CMG ELC SAM ITD ST8 VPI SZC SZL D2D NTL TIP LHG IDC SIP BCM PHC HAX SVC TMT CTF VEA PLC PSH COM TCO SFI GSP PJT CLL STG DVP PDN SVI TCR LAF SSC NSC SEC LSS BBC VCF TAC SMB HAD ABT ACL AGF AAM TS4 CMX DQC SCD PNC ADS KMR HTL HMC DTL VPH HAS TLG CNG PGC PGD PGS COM NAF LIX VPK SFG"),
      "Tiongkok s.d. 2010": ("-", ".SS", "2010-02", " ".join(str(k) for k in range(600000, 600901, 3))),
      "Mesir": ("-", ".CA", "2026-11", "COMI HRHO ETEL EAST SWDY ORAS TMGH ABUK MFPC EKHO EKHOA AMOC SKPC ESRS IRON EGAL EFIC CCAP PHDC HELI MNHD OCDI EMFD EGTS ORHD UNIT ELKA ELSH DAPH MENA AMER PORT EFIH FWRY BTFH CICH PIOH ATLC EFID JUFO DOMT OLFI EDFM SUGR POUL ISMA IFAP MPCO AJWA AFMC UEFM SCFM WCDF CEFM MILS SAUD FAIT FAITA CIEB QNBA HDBK EXPA CANA UBEE ADIB EGBE SAIB BIOC PHAR MIPH NIPH AXPH ADCI OCPH CPCI RMDA ISPH CLHO MPCI SIPC ORWE KABO SPIN DSCW ARVA GTHE APSW ACGC UNIP PRCL ECAP LCSW CERA SCEM MCQE SVCE MBSC SUCE ARCC RACC MTIE GBCO ELEC ENGC GGCC NCCW ACRO ORTE RAYA RACC EGAS TAQA NDRL AALR ZMID ACAMD ASCM KZPC MOIL CIRA MHOT ROTO SDTI PHTV EGSA MPRC SNFC DEIN AMIA ICFC CSAG ALCN ETRS NHPS GDWA IDRE NCMP PACH EGCH FERC KIMA COSG ZEOT"),
      "Sri Lanka": ("-", "-N0000.CM", "2023-10", "JKH COMB HNB SAMP NDB DFCC SEYB NTB PABC UBC HASU LOLC DIAL SLTL CTC NEST CCS DIST MELS HAYL HHL SPEN AHPL CARS CARG LION BREW BUKI RICH EXPO LLUB LIOC TKYO CALT RCL LWL TILE PARQ ACL ACME KCAB ALUM CIC CHMX HAYC DIPD GLAS REXP GREG KZOO TJL TWOD AHUN KHL SHOT TRAN AMSL STAF RHL PALM EDEN LHCL ASIR NHL CHL DOCK CLND COLO CTLD CTHR HUNT HUNA GUAR AAIC UAL CINS JINS LFIN CFIN MFL PLC CDB SING VFIN SFIN CSEC FCT CFVF WATA KOTA BOPL BALA HAPU MASK MADU NAMU TPL AGAL HOPL KGAL MPRH KAHA LDEV LVEN BFL GRAN LMF CWM SUN HVA RENU ACAP ASPH SOY ODEL HDFC OSEA ONAL PHAR LGL LPL VPEL HPWR MHDL VLL SERV SHL MARA TAFL HEXP COOP AUTO DIMO UML LAMB SAMS JKL EAST MERC REEF BERU CPRT KFP TESS CIND"),
      "Arab Saudi": ("-", ".SR", "2017-03", "1010 1020 1030 1050 1060 1080 1120 1140 1150 1180 1201 1202 1210 1211 1212 1213 1214 1301 1302 1303 1304 1320 1330 1810 1820 2001 2002 2010 2020 2030 2040 2050 2060 2070 2080 2090 2100 2110 2120 2130 2140 2150 2160 2170 2180 2190 2200 2210 2220 2230 2240 2250 2260 2270 2280 2290 2300 2310 2320 2330 2340 2350 2360 2370 2380 3001 3002 3003 3004 3005 3010 3020 3030 3040 3050 3060 3080 3090 3091 4001 4002 4003 4004 4005 4006 4007 4008 4010 4020 4030 4031 4040 4050 4061 4070 4080 4090 4100 4110 4130 4140 4150 4160 4170 4180 4190 4200 4210 4220 4230 4240 4250 4260 4270 4280 4290 4300 4310 4320 5110 6001 6002 6004 6010 6020 6040 6050 6060 6070 6090 7010 7020 7030 7040 8010 8012 8020 8030 8040 8050 8060 8070 8080 8100 8120 8150 8160 8170 8180 8190 8200 8210 8230 8240 8250 8260 8270 8280 8300 8310 8311"),
      "Qatar": ("-", ".QA", "2023-07", "QNBK QIBK CBQK DHBK MARK QIIK ABQK DUBK IHGS QGTS QNNS IQCD QAMC MPHC QEWS QFLS ORDS VFQS BRES UDCD ERES MRDS QATI DOHI QGRI AKHI QISI QLMI BLDN ZHCD WDAM MERS MCCS QCFS QNCD QIMD QIGD GISS AHCS GWCS SIIS QGMD QOIS MCGS DBIS NLCS IGRD FALH MKDM BEMA MHAR")}
f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5
def ciri(a):
    """(kode, baris [(tgl, tutup, volume, nilai)] atau berkas, T, S, nilai minimum) -> kode, {tgl: ciri}, {tgl: harga}"""
    k, src, T, S, mn = a
    if isinstance(src, str): b = [(x["t"], x["c"], x["v"], x["nl"]) for x in bar_bei(src)] if src.endswith(".csv") else [(x[0], x[1], x[2], x[1]*x[2]) for x in json.load(open(src))]
    else: b = [(x[0], x[1], x[2], x[1]*x[2]) for x in src]
    m = len(b)
    if m < 270: return None
    r = [0.0]
    for x, y in zip(b, b[1:]): z = y[1]/x[1]; r.append(math.log(z) if .6 < z < 1.6 else 0.0)
    L = list(accumulate(r)); ps = lambda g: [0.0]+list(accumulate(g)); q1, q2, q3 = ps(r), ps([x*x for x in r]), ps([x**3 for x in r]); qt = ps([x*x if x < 0 else 0 for x in r]); up = ps([1 if x > 0 else 0 for x in r]); vv = [x[2] for x in b]; qv = ps(vv); qu = ps([v if x > 0 else 0 for v, x in zip(vv, r)]); qL = ps(L); qL2 = ps([x*x for x in L]); qiL = ps([i*x for i, x in enumerate(L)])
    pt = {T[i] for i in S}; hs = sorted({T[i+1] for i in S if i+1 < len(T)}); F = {}; nl = [x[3] for x in b]
    for q in range(252, m):
        t = b[q][0]
        if t not in pt or not vv[q]: continue
        if mn and st.median(nl[q-59:q+1]) < mn: continue
        e = q+1; w = lambda Q, n: Q[e]-Q[e-n]; s20, s60, s120 = (w(q2, n)/n-(w(q1, n)/n)**2 for n in (20, 60, 120))
        if s60 <= 1e-10 or s120 <= 1e-10: continue
        mu = w(q1, 60)/60; sk = (w(q3, 60)/60-3*mu*w(q2, 60)/60+2*mu**3)/s60**1.5; J = L[q-249:e]; pk = max(J)
        ms = [L[q-252*y+21]-L[q-252*y] for y in range(1, 6) if q-252*y >= 0]
        n = 120; sx = sum(range(e-n, e)) if False else n*(2*e-n-1)/2; sxx = n*(n*n-1)/12; sy = w(qL, n); sxy = w(qiL, n)-sx*sy/n; syy = w(qL2, n)-sy*sy/n; R2 = sxy*sxy/(sxx*syy) if syy > 1e-12 else 0
        v250 = w(qv, 250)/250; v60 = w(qv, 60)
        F[t] = (L[q-21]-L[q-126], L[q-147]-L[q-252], f(ms) if len(ms) >= 3 else None, max(r[q-19:e]), min(r[q-19:e]), sk, w(up, 250)/250, (max(s20, 0)/s120)**.5, w(qt, 120)/w(q2, 120), J[::-1].index(pk), L[q]-min(J), L[q-250]-L[q-1000] if q >= 1000 else None, w(qv, 20)/20/v250 if v250 else None, w(qu, 60)/v60 if v60 else None, R2*(1 if sxy > 0 else -1), L[q]-pk)
    if not F: return None
    P = {}; q = 0; l = None
    for t in hs:
        while q < m and b[q][0] <= t: l = math.exp(L[q]); q += 1
        if l: P[t] = l
    return k, F, P
def susun(R, T, M, GS, a0="", mn=15):
    o = []
    for s in GS:
        G = []
        for i, j in zip(M[s], M[s][1:]):
            if T[i] < a0: continue
            q = [(k, F[T[i]], P[T[j+1]]/P[T[i+1]]-1) for k, F, P in R if T[i] in F and T[i+1] in P and T[j+1] in P]
            if len(q) >= mn: G.append((T[i], q))
        o.append(G)
    return o
def pilih(q, j, sisi):
    z = sorted((x for x in q if x[1][j] is not None), key=lambda x: ((-x[1][j] if sisi == "atas" else x[1][j]), x[0]))
    return z[:max(3, len(z)//5)] if len(z) >= 15 else None
def selisih(G, j, sisi):
    o = {}; kn = []; to = []; pg = set()
    for t, q in G:
        z = pilih(q, j, sisi)
        if not z: continue
        y = [x[2] for x in q if x[1][j] is not None]; md = st.median(y); o[t[:7]] = f(x[2] for x in z)-f(y); kn += [x[2] > md for x in z]; S = {x[0] for x in z}; to.append(len(S-pg)/len(S)); pg = S
    return o, kn, to
def main():
    md = sys.argv[1]
    if md == "ambil":
        from uji_negara import ambil
        from concurrent.futures import ThreadPoolExecutor
        D = sys.argv[2]; os.makedirs(D, exist_ok=True)
        with ThreadPoolExecutor(8) as ex: r = list(ex.map(ambil, [(D, k+sf) for _, sf, _, L in N4.values() for k in dict.fromkeys(L.split())]))
        print("diminta", len(r), "baru", r.count(1), "ada", r.count(0), "gagal", r.count(-1))
    elif md == "cari":
        from uji_negara import NG as N1, semu
        from uji_negara2 import NG as N2
        D, OUT = sys.argv[2:4]; ada = set(os.listdir(D)); H = {}; GS = (0, 10)
        with Pool(int(os.environ.get("KERJA", 2))) as pl:
            for nm, (ind, sf, X, *bt) in ({k: (a, b, d, c) for k, (a, b, c, d) in N4.items()} if len(sys.argv) > 4 else {**N1, **N2}).items():
                X = [k for k in dict.fromkeys(X.split()) if "s_"+k+sf+".json" in ada]
                if not X: continue
                pi = "s_"+ind.replace("^", "_")+".json"; I = sorted(x[0] for x in json.load(open(os.path.join(D, pi)))) if pi in ada else []; T = I if len(I) >= 3000 else sorted(semu(D, sf, " ".join(X))); T = [t for t in T if not bt or t[:7] <= bt[0]]; n = len(T)
                M = {s: [i for i in range(253, n-2) if T[i-s][:7] != T[i-s-1][:7]] for s in GS}; S = sorted({i for v in M.values() for i in v})
                R = sorted((x for x in pl.imap_unordered(ciri, [(k, os.path.join(D, "s_"+k+sf+".json"), T, S, 0) for k in X], chunksize=8) if x), key=lambda x: x[0]); G = susun(R, T, M, GS)
                H[nm] = {f"{c}|{s}": [selisih(g, j, s)[0] for g in G] for j, c in enumerate(NM) for s in ("atas", "bawah")}; print(nm, len(R), "saham", [len(g) for g in G], flush=True)
        json.dump(H, open(OUT, "w"))
    elif md == "indo":
        C, FL, J, FB, OUT = sys.argv[2:7]; GS = (0, 5, 10, 15); W = timezone(timedelta(hours=7)); z = json.load(open(J))["chart"]["result"][0]
        T = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d") for t, x in zip(z["timestamp"], z["indicators"]["quote"][0]["close"]) if x}; T = {t for t in T if t > "1998-07"}; ma = max(T); T |= {x["t"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c") and x["t"] > ma}; T = sorted(T); B = []; n = len(T)
        LM = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(FL, "*.json"))}; BR = {os.path.basename(p)[:-10]: p for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p}
        for k in sorted(set(LM) | set(BR)):
            y = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(BR[k])) if x.get("c")] if k in BR else []; l = [(x[0], x[4], x[5] or 0) for x in json.load(open(LM[k]))["b"] if x[4]] if k in LM else []; l = [x for x in l if not y or x[0] < y[0][0]]
            if l and (not y or .4 < y[0][1]/l[-1][1] < 2.5): B.append((k, l+y))
            else: B += [(k+e, x) for e, x in (("_lama", l), ("", y)) if x]
        M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= "2004"] for s in GS}; S = sorted({i for v in M.values() for i in v}); D = {}
        with Pool(3) as pl:
            for nm, X, a0 in (("Y", B, ""), ("BEI", [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(FB, "*.csv")))], "2021-02-20")):
                R = sorted((x for x in pl.imap_unordered(ciri, [(k, b, T, S, 1e9) for k, b in X], chunksize=12) if x), key=lambda x: x[0]); D[nm] = susun(R, T, M, GS, a0, 20)
        json.dump(D, open(OUT, "w")); print({k: [len(x) for x in v] for k, v in D.items()})
    else:
        H = {}; [H.update(json.load(open(p))) for p in sys.argv[2].split(",")]; sy = int(sys.argv[3]); print("bursa:", len(H), ", ".join(H)); LL = []
        for key in next(iter(H.values())):
            tv, mv, p1, p2 = [], [], [], []
            for g in (0, 1):
                Z = defaultdict(list)
                for h in H.values(): [Z[t].append(x) for t, x in h[key][g].items()]
                d = [f(v) for _, v in sorted(Z.items())]; tv.append(tt(d)); mv.append(f(d)); p1.append(f(f(v) for t, v in Z.items() if t < "2016")); p2.append(f(f(v) for t, v in Z.items() if t >= "2016"))
            m, t = f(mv), f(tv); sg = 1 if m > 0 else -1; nb = sum(sg*f(f(h[key][g].values()) for g in (0, 1) if h[key][g]) > 0 for h in H.values() if any(h[key])); ok = abs(t) >= 3 and nb >= sy and sg*(f(p1) if p1 else sg) > 0 and sg*f(p2) > 0
            print(f"{key:22s} {100*m:+.2f}%/bln t {t:+.1f} arah sama {nb}/{len(H)} | s.d.2015 {100*(f(p1) if p1 else sg):+.2f} sejak2016 {100*f(p2):+.2f} {'LOLOS CARI' if ok and not key.startswith('dekat') else ''}")
            if ok and not key.startswith("dekat"): LL.append((key, sg))
        print("lolos cari:", LL)
        if len(sys.argv) < 5 or sys.argv[4] == "-": return
        D = json.load(open(sys.argv[4])); ms = lambda a, b, d: {t: x for t, x in d.items() if a <= t < b}
        def uji(lb, sg, fn):
            E = {nm: [fn(g) for g in D[nm]] for nm in D}; t = f(tt(list(e[0].values())) for e in E["Y"]); m = f(f(e[0].values()) for e in E["Y"]); masa = [f(f(ms(a, b, e[0]).values()) for e in E["Y"]) for a, b in (("2004", "2012"), ("2012", "2019"), ("2019", "2100"))]+[f(f(e[0].values()) for e in E["BEI"])]
            kn = f(f(e[1]) for e in E["Y"]); kb = f(f(e[1]) for e in E["BEI"]); to = f(f(e[2]) for e in E["Y"]); ok = sg*t >= 2 and sum(sg*x > 0 for x in masa) >= 3
            print(f"INDO {lb:22s} {100*m:+.2f}%/bln t {t:+.1f} | masa {' '.join(f'{100*x:+.2f}' for x in masa)} | mengalahkan saham tengah {100*kn:.0f}% (BEI {100*kb:.0f}%) | ganti {100*to:.0f}%/bln bersih {100*(m-2*.0067*to):+.2f} {'LOLOS' if ok else 'tidak'}")
        for key, sg in LL: c, s = key.split("|"); uji(key, sg, lambda g, j=NM.index(c), s=s: selisih(g, j, s))
        # gabungan: arah tiap ciri = tanda sisi atas dikali untung; ciri yang lolos di dua sisi dihitung sekali
        AR = {}
        for key, sg in LL: c, s = key.split("|"); AR.setdefault(c, sg if s == "atas" else -sg)
        def gab(g, sisi):
            o = []
            for t, q in g:
                pk = [[] for _ in q]
                for c, a in AR.items():
                    j = NM.index(c); U = sorted((i for i in range(len(q)) if q[i][1][j] is not None), key=lambda i: a*q[i][1][j])
                    for n, i in enumerate(U): pk[i].append(n/len(U))
                o.append((t, [(x[0], [f(p) if p else None], x[2]) for x, p in zip(q, pk)]))
            return selisih(o, 0, sisi)
        if AR: print("arah gabungan:", AR); uji("GABUNGAN atas", 1, lambda g: gab(g, "atas")); uji("GABUNGAN bawah", -1, lambda g: gab(g, "bawah"))
        uji("dekat puncak (acuan)", 1, lambda g: selisih(g, 15, "atas")); uji("jauh dr puncak (acuan)", -1, lambda g: selisih(g, 15, "bawah"))
if __name__ == "__main__": main()
