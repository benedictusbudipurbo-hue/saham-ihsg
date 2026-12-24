# PROTOKOL_negara2.txt. python uji_negara2.py <folder data> [ambil]
import json, math, os, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_negara import ambil, semu
from uji_bedah import kerja
GS = (0, 5, 10, 15)
NG = {"Korea": ("^KS11", ".KS", "005930 000660 005380 000270 005490 051910 006400 035420 035720 012330 028260 105560 055550 086790 316140 032830 018260 015760 017670 030200 033780 003550 034730 096770 010950 011170 009150 066570 034220 011780 004020 010130 000810 005830 001450 009540 010140 042660 012450 047810 000720 006360 047040 069960 023530 004170 139480 090430 051900 002790 097950 271560 004370 000080 007070 000100 128940 006280 068270 207940 011200 003490 000120 086280 180640 021240 008770 034020 010120 267250 024110 029780 138930 139130 005940 006800 016360 039490 071050 078930 001040 000880 004800 298020 120110 003670 005300 036460 051600 052690 161390 073240 011070 011210 004990 002380 014680 010060 009830"),
      "Taiwan": ("^TWII", ".TW", "2330 2317 2454 2308 2303 2412 1301 1303 1326 6505 2002 2881 2882 2886 2891 2884 2885 2892 2880 2883 2887 2890 5880 2801 2834 1216 2912 1101 1102 2207 2105 2357 2382 2395 2353 2356 2324 2301 2409 3481 2344 2337 2408 3008 3034 2379 2327 2345 3045 4904 2603 2609 2615 2610 2618 9904 9910 1402 1476 1477 2474 2360 2385 2377 2376 3231 4938 3037 2313 2368 3044 6239 3711 1504 1513 1519 1605 1802 1590 2049 2542 5522 9945 2915 2903 9921 9914 1227 1229 2027 2014 2006 2106 1717 1722 1710 2352 2354 2347 2449"),
      "Hong Kong": ("^HSI", ".HK", "0001 0002 0003 0005 0006 0011 0012 0016 0017 0019 0023 0027 0066 0083 0101 0144 0151 0175 0241 0267 0268 0270 0285 0288 0291 0293 0316 0322 0330 0336 0345 0358 0386 0388 0390 0489 0522 0551 0656 0669 0688 0694 0700 0728 0753 0762 0763 0777 0823 0836 0857 0868 0881 0883 0902 0914 0939 0941 0960 0968 0981 0992 0998 1038 1044 1055 1066 1088 1093 1099 1109 1113 1177 1193 1199 1211 1288 1299 1336 1339 1398 1808 1898 1919 1928 1929 2007 2018 2020 2128 2238 2313 2318 2319 2328 2333 2382 2388 2600 2628 2688 2899 3323 3328 3968 3988"),
      "Turki": ("XU100.IS", ".IS", "AKBNK GARAN ISCTR YKBNK HALKB VAKBN SKBNK TSKB ALBRK KCHOL SAHOL SISE THYAO PGSUS TUPRS PETKM EREGL KRDMD ISDMR ARCLK VESTL VESBE FROTO TOASO TTRAK OTKAR DOAS BIMAS MGROS SOKM CCOLA AEFES ULKER TATGD ASELS TCELL TTKOM TAVHD ENKAI TKFEN EKGYO ISGYO TRGYO AKSEN AKENR ZOREN AYGAZ ODAS KOZAL KOZAA IPEKE CIMSA AKCNS OYAKC NUHCM BUCIM GUBRF SASA BAGFS HEKTS AKSA KORDS BRISA GOODY MAVI SELEC ECILC DEVA LOGO NETAS KARSN TMSN ALARK DOHOL GLYHO NTHOL AGHOL BERA EGEEN KARTN SARKY CEMTS JANTS ANSGR AKGRT TURSG"),
      "Brasil": ("^BVSP", ".SA", "PETR4 PETR3 VALE3 ITUB4 BBDC4 BBDC3 BBAS3 ABEV3 ITSA4 B3SA3 WEGE3 SUZB3 KLBN11 GGBR4 GOAU4 CSNA3 USIM5 BRAP4 CMIG4 CPLE6 ELET3 ELET6 EGIE3 TAEE11 CPFE3 ENGI11 EQTL3 SBSP3 CSMG3 SAPR11 LREN3 MGLU3 AMER3 CEAB3 HYPE3 RADL3 FLRY3 QUAL3 ODPV3 RENT3 MOVI3 CCRO3 ECOR3 RAIL3 EMBR3 AZUL4 GOLL4 JBSS3 BRFS3 MRFG3 BEEF3 MDIA3 SMTO3 SLCE3 CSAN3 UGPA3 VBBR3 PRIO3 BRKM5 UNIP6 CYRE3 MRVE3 EZTC3 GFSA3 EVEN3 JHSF3 DIRR3 TEND3 MULT3 IGTI11 ALOS3 BRML3 VIVT3 TIMS3 TOTS3 CIEL3 PSSA3 BBSE3 IRBR3 SULA11 BPAC11 SANB11 ABCB4 BRSR6 POMO4 TUPY3 RAPT4 LEVE3 DXCO3 GRND3 ALPA4 GUAR3 VULC3 COGN3 YDUQ3 LIGT3 TRPL4 ENEV3"),
      "Polandia": ("WIG20.WA", ".WA", "PKO PEO PKN PZU KGH LPP DNP ALE CDR CPS SPL MBK ING BHW MIL ALR BNP TPE PGE ENA JSW OPL ACP KTY CCC BDX EUR KRU GPW XTB ASB CAR DOM ATT 11B TEN LWB PXM STP WPL DVL ECH AMC APT ABS AGO ALM AST BFT BRS CIG CMR COG EAT ENT FMF FRO FTE GTC IPE KGN LTS MAB MCI MGT MRB NEU NWG PCR PEP PKP RBW RFK SNK SNT TIM TOR TRK VOX VRG WLT ZEP BMC LBW MOC OPN PHN PLW SEL STX UNI MSZ"),
      "Afrika Selatan": ("^J203.JO", ".JO", "NPN BHG AGL CFR ANG GFI SOL SBK FSR ABG NED CPI SLM OMU DSY MTN VOD SHP BID BVT WHL MRP TFG PIK SPP CLS APN TBS AVI RCL MNP SAP AMS IMP SSW NPH HAR DRD ARI EXX KIO GLN REM INL INP PSG QLT CML JSE SNT MTM GRT RDF NRP HYP RES VKE ATT FFB EMI SAC INV BAW IPL SPG MUR AEG WBO RBX PPC AFE OMN ACL TRU MSM MCG BLU DTC ADH COH NTC LHC HLM TKG REN KST SUI TSG OCE AFT NT1 CSB PAN MRF THA CMH GND SBP LEW")}
if __name__ == "__main__":
    D = sys.argv[1]; os.makedirs(D, exist_ok=True)
    if len(sys.argv) > 2:
        U = [(D, s) for ind, sf, L in NG.values() for s in (ind, *(k+sf for k in dict.fromkeys(L.split())))]
        with ThreadPoolExecutor(8) as ex: r = list(ex.map(ambil, U))
        print("diminta", len(U), "baru", r.count(1), "ada", r.count(0), "gagal", r.count(-1)); sys.exit()
    f = st.fmean; tt = lambda d: f(d)/st.stdev(d)*len(d)**.5; E = [{} for _ in GS]; Q2 = [{} for _ in GS]; dipakai = []; p1 = p2 = 0
    with Pool(3) as pl:
        for nm, (ind, sf, L) in NG.items():
            pi = os.path.join(D, "s_"+ind.replace("^", "_")+".json"); I = sorted(x[0] for x in json.load(open(pi))) if os.path.exists(pi) else []; sm = len(I) < 3000
            if sm: I = sorted(semu(D, sf, L))
            T = I; n = len(T); M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7]] for s in GS}; S = sorted({i for v in M.values() for i in v}); X = []
            for k in dict.fromkeys(L.split()):
                p = os.path.join(D, "s_"+k+sf+".json")
                if os.path.exists(p): X.append((k, [(x[0], x[1], x[2]*1e12) for x in json.load(open(p))], T, S))
            R = sorted((x for x in pl.imap_unordered(kerja, X, chunksize=8) if x), key=lambda x: x[0]); a, b, mu, tu, ne = [], [], [], [], []; T1 = []; uk = []; pr = [[], []]
            for g, s in enumerate(GS):
                usia = {}; d = []
                pg = set()
                for i, j in zip(M[s], M[s][1:]):
                    t = T[i]; q = [(k, F[t][0], P[T[j+1]]/P[T[i+1]]-1) for k, F, P in R if t in F and T[i+1] in P]
                    if len(q) < 15: usia = {}; continue
                    m = f(x[2] for x in q); o = sorted(q, key=lambda x: (-x[1], x[0]))[:max(3, len(q)//5)]; S1 = {x[0] for x in o}; usia = {k: usia.get(k, 0)+1 for k in S1}; e = f(x[2] for x in o)-m; d.append(e); uk.append(len(q)); pr[t >= "2016"].append(e); ne.append(e-.006*len(S1-pg)/len(S1)); pg = S1; E[g].setdefault(t[:7], {})[nm] = e
                    y, w = [x[2]-m for x in o if usia[x[0]] <= 3], [x[2]-m for x in o if usia[x[0]] > 3]; mu += y; tu += w
                    if y and w: Q2[g].setdefault(t[:7], {})[nm] = f(y)-f(w)
                T1.append(d)
            if not uk: print("==", nm, "tidak ada data"); continue
            pk = st.median(uk) >= 25; ij = f(mu)-f(tu)
            if pk: dipakai.append(nm); p1 += f(map(f, T1)) > 0; p2 += ij > 0
            print(f"== {nm}: saham {len(R)}, median/bulan {st.median(uk):.0f}, bulan {len(T1[0])}, indeks {'pengganti' if sm else 'asli'} {'' if pk else 'TIDAK DIPAKAI'}\n   D1 kotor {100*f(map(f, T1)):+.2f}%/bulan t {f(map(tt, T1)):+.1f} | s.d. 2015 {100*f(pr[0]):+.2f} sejak 2016 {100*f(pr[1]):+.2f} | bersih {100*f(ne):+.2f}\n   D2 bulan 1-3 {100*f(mu):+.2f} n={len(mu)} lawan 4+ {100*f(tu):+.2f} n={len(tu)} selisih {100*ij:+.2f}")
    N = len(dipakai); sy = 5 if N == 7 else math.ceil(.7*N)
    for lb, Z, p in (("D1", E, p1), ("D2", Q2, p2)):
        v = [[f(y[k] for k in y if k in dipakai) for _, y in sorted(z.items()) if any(k in dipakai for k in y)] for z in Z]; print(f"{lb} GABUNGAN {100*f(map(f, v)):+.2f}%/bulan t", [f"{tt(x):+.1f}" for x in v], f"rata {f(map(tt, v)):+.1f} | positif {p} dari {N} negara (syarat {sy})")
