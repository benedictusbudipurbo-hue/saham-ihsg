# PROTOKOL_negara.txt. python uji_negara.py <folder data> [ambil]
import bisect, json, math, os, random, statistics as st, sys, time, urllib.parse, urllib.request as Q
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_portofolio import tegang
NG = {"Thailand": ("^SET.BK", ".BK", "ADVANC AOT AP BA BAM BANPU BBL BCH BCP BCPG BDMS BEM BGRIM BH BJC BLA BTS CBG CENTEL CHG CK CKP COM7 CPALL CPF CPN CRC DELTA DOHOME EA EGCO ERW GFPT GLOBAL GPSC GULF GUNKUL HANA HMPRO ICHI INTUCH IRPC ITD IVL JAS JMART JMT KBANK KCE KKP KTB KTC LH M MAJOR MEGA MINT MTC ORI OSP PLANB PRM PSL PTG PTT PTTEP PTTGC QH RATCH RS SAPPE SAWAD SCC SCGP SIRI SPALI SPRC STA STEC STGT SUPER TASCO TCAP TFG THANI THCOM TIPH TISCO TKN TOP TPIPL TRUE TTA TTB TTW TU TVO VGI WHA WORK SAMART LPN PS SC AMATA ROJNA STPI UV DCC MCOT BEC TKS SVI"),
      "Filipina": ("PSEI.PS", ".PS", "AC ACEN AEV AGI ALI ANI AP APX AREIT AT BDO BEL BLOOM BPI CEB CHIB CIC CNPF COSCO CPG DD DITO DMC DNL EEI EMI EW FB FGEN FLI FNI FPH FRUIT GERI GLO GMA7 GTCAP HOUSE ICT IMI JFC JGS LC LPZ LTG MAC MAXS MBT MED MEG MER MONDE MPI MRSGI MWC MWIDE NIKL NOW PAL PCOR PGOLD PHI PIZZA PLUS PNB PSE PX RCB RLC RRHI SCC SECB SEVN SGP SHNG SM SMC SMPH SPC SSI STI TEL TFHI UBP URC VLL VMC WEB WLCON ABS"),
      "Malaysia": ("^KLSE", ".KL", "1155 1295 1023 5347 5183 5225 6888 6947 4863 6012 3182 4715 1066 5819 1015 2445 1961 4197 5285 2291 4065 4677 6742 6033 5681 5398 3816 7277 5210 5218 7113 5168 7106 7153 5099 1818 5296 7084 4707 3026 2836 3255 7052 3689 5014 6399 5026 2089 5012 5027 5135 5126 5138 2054 1899 5248 5246 5053 1171 1562 3301 1503 5148 8664 5288 8583 8206 5249 5211 5053 7160 0097 0166 0128 0138 6963 5000 7204 0151 5005 9334 5231 3336 5703 5263 9679 8869 4731 2852 3034 3417 5020 5139 5141 5143 5151 5088 5075 5079 3859 6139 1163 2488 5258 5185 5139 6084 6645 7033 7087 7089 7095"),
      "Singapura": ("^STI", ".SI", "D05 O39 U11 Z74 C6L S63 S68 BN4 C38U A17U M44U N2IU ME8U C09 U14 F34 G13 V03 H78 J36 D01 C07 Y92 S58 U96 BS6 9CI C52 T82U K71U J69U C2PU S59 E5H G07 CC3 T39 U06 U09 H02 H15 F17 G92 V7R OV8 AWX E28 558 BVA P8Z T14 AJBU BUOU CY6U H13 H22 I07 M01 N03 P15 P52 P40U Q0F S08 S41 B61 B58 C76 5CP 5DP 5E2 5G1 5JS 5WA A7RU AGS AIY AU8U BDA BEC CRPU EB5 ER0 F03 F9D HMN MZH NS8U OYY RE4 RW0U S61 S7P TQ5 TS0U U77 U13 A50 A30 A04 B16 NO4"),
      "India": ("^NSEI", ".NS", "RELIANCE TCS HDFCBANK INFY ICICIBANK HINDUNILVR ITC SBIN BHARTIARTL KOTAKBANK LT AXISBANK ASIANPAINT MARUTI SUNPHARMA TITAN ULTRACEMCO NESTLEIND BAJFINANCE BAJAJFINSV WIPRO HCLTECH ONGC NTPC POWERGRID TATASTEEL JSWSTEEL HINDALCO TECHM GRASIM ADANIENT ADANIPORTS CIPLA DRREDDY DIVISLAB BRITANNIA EICHERMOT HEROMOTOCO BPCL COALINDIA INDUSINDBK TATACONSUM APOLLOHOSP UPL SHREECEM DABUR GODREJCP MARICO PIDILITIND HAVELLS SIEMENS ABB BOSCHLTD AMBUJACEM ACC GAIL IOC HINDPETRO VEDL NMDC SAIL PNB BANKBARODA CANBK UNIONBANK IDEA TATAPOWER DLF LUPIN AUROPHARMA BIOCON TORNTPHARM COLPAL BERGEPAINT MUTHOOTFIN CHOLAFIN MOTHERSON BHARATFORG ASHOKLEY TVSMOTOR MRF APOLLOTYRE EXIDEIND CUMMINSIND BHEL BEL CONCOR PETRONET IGL PAGEIND JUBLFOOD VOLTAS FEDERALBNK IDFCFIRSTB YESBANK RBLBANK LICHSGFIN MFSL ZEEL SUNTV PVRINOX NATIONALUM JINDALSTEL TATACHEM GMRAIRPORT IRCTC NAUKRI OFSS MPHASIS COFORGE PERSISTENT INDHOTEL")}
W = timezone(timedelta(hours=7)); GS = (0, 5, 10, 15)
def ambil(a):
    D, s = a; p = os.path.join(D, "s_"+s.replace("^", "_")+".json")
    if os.path.exists(p): return 0
    for _ in range(2):
        try: r = json.load(Q.urlopen(Q.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?period1=1072915200&period2=1798070400&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; break
        except Exception as e:
            r = None
            if "404" in str(e) or "400" in str(e): break
            time.sleep(1.5)
    if not r or not r.get("timestamp"): return -1
    q = r["indicators"]["quote"][0]; json.dump([[datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"), c, v or 0] for t, c, v in zip(r["timestamp"], q["close"], q["volume"]) if c], open(p, "w")); return 1
def semu(D, sf, L):
    """indeks pengganti: rata-rata imbal harian sama berat, hari dengan >=20 saham"""
    X = {}
    for k in dict.fromkeys(L.split()):
        p = os.path.join(D, "s_"+k+sf+".json")
        if os.path.exists(p):
            b = json.load(open(p)); [X.setdefault(y[0], []).append(y[1]/x[1]-1) for x, y in zip(b, b[1:]) if .6 < y[1]/x[1] < 1.6]
    g = 1.0; o = {}
    for t in sorted(X):
        if len(X[t]) >= 20: g *= 1+st.fmean(X[t]); o[t] = g
    return o
def negara(a):
    D, nm = a; ind, sf, L = NG[nm]; pi = os.path.join(D, "s_"+ind.replace("^", "_")+".json"); I = {x[0]: x[1] for x in json.load(open(pi))} if os.path.exists(pi) else semu(D, sf, L); T = sorted(I); ci = [I[t] for t in T]; n = len(T); z = tegang(ci); PR = {}; CR = {}; rd = random.Random(25)
    for k in dict.fromkeys(L.split()):
        p = os.path.join(D, "s_"+k+sf+".json")
        if not os.path.exists(p): continue
        b = json.load(open(p)); H = {x[0]: (x[1], x[2]) for x in b}
        if len(b) < 300: continue
        g = 1.0; lalu = None; P = [None]*n; hr = [0]*n; e = 0
        for i, t in enumerate(T):
            x = H.get(t)
            if x:
                if lalu: r = x[0]/lalu; g *= r if .6 < r < 1.6 else 1
                lalu = x[0]; e += 1; hr[i] = e if x[1] > 0 else 0
            P[i] = g if lalu else None
        PR[k] = P; CR[k] = hr
    o = {"negara": nm, "saham": len(PR), "geser": []}
    for s in GS:
        M = [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7] and T[i] >= "2005"]; B = []
        for i, b in zip(M, M[1:]):
            K = [k for k in PR if CR[k][i] >= 250]
            if len(K) < 20: continue
            r = {k: PR[k][b+1]/PR[k][i+1] for k in K}; m = st.fmean(r.values()); q = max(3, len(K)//5); near = {k: PR[k][i]/max(x for x in PR[k][i-249:i+1] if x) for k in K}; ma = {k: PR[k][i]/st.fmean(x for x in PR[k][i-199:i+1] if x) for k in K}
            u = sorted(K, key=lambda k: (-near[k], k)); v = sorted(K, key=lambda k: (-ma[k], k)); f = lambda S: math.log(st.fmean(r[k] for k in S)/m)
            B.append((T[i], bool(z[i]), f(u[:q]), f(v[:q]), f(u[-q:]), [f(rd.sample(K, q)) for _ in range(200)], math.log(m), math.log(ci[b+1]/ci[i+1]), len(K)))
        o["geser"].append(B)
    return o
if __name__ == "__main__":
    D = sys.argv[1]; os.makedirs(D, exist_ok=True)
    if len(sys.argv) > 2:
        S = [(D, x) for ind, sf, L in NG.values() for x in [ind]+[k+sf for k in dict.fromkeys(L.split())]]; t0 = time.time()
        with ThreadPoolExecutor(8) as ex: r = list(ex.map(ambil, S))
        print("baru", r.count(1), "tidak ada", r.count(-1), "lama", r.count(0), f"{time.time()-t0:.0f}s"); sys.exit()
    with Pool(3) as pl: R = pl.map(negara, [(D, x) for x in NG if x != "Filipina"], chunksize=1)
    tt = lambda d: st.fmean(d)/st.stdev(d)*len(d)**.5 if len(d) > 5 else 0; G = {2: [], 3: [], 4: []}
    for o in R:
        B = o["geser"]; print(f"== {o['negara']} saham {o['saham']} bulan {len(B[0])} mulai {B[0][0][0]} isi {B[0][0][8]}..{B[0][-1][8]} | tegang {100*st.fmean(x[1] for x in B[0]):.0f}%")
        for j, nm in ((2, "DEKAT PUNCAK"), (3, "MA200"), (4, "TERJAUH")):
            m = lambda c: st.fmean(st.fmean([x[j] for x in b if c(x)] or [0]) for b in B)*100; tot = sum(sum(x[j] for x in b) for b in B); ac = [sum(sum(x[5][u] for x in b) for b in B) for u in range(200)]; a1, a2 = m(lambda x: x[0] < "2016"), m(lambda x: x[0] >= "2016"); kl = 100*sum(a < tot for a in ac)/200
            ac1 = 100*st.fmean(sum(sum(x[5][u] for x in b) < sum(x[j] for x in b) for u in range(200))/200 for b in B)
            print(f"  {nm:12s} {m(lambda x: 1):+.2f}%/bulan t {st.fmean(tt([x[j] for x in b]) for b in B):+.1f} | 2005-15 {a1:+.2f} 2016-26 {a2:+.2f} | biasa {m(lambda x: not x[1]):+.2f} tegang {m(lambda x: x[1]):+.2f} | acak tiap geser rata {ac1:.0f}% | menang {100*st.fmean(x[j] > 0 for b in B for x in b):.0f}%", "MENDUKUNG" if a1 > 0 and a2 > 0 and ac1 >= 95 else "")
    for j, nm in ((2, "DEKAT PUNCAK"), (3, "MA200"), (4, "TERJAUH")):
        o = []
        for g in range(4):
            H = {}
            for r in R: [H.setdefault(x[0][:7], []).append((x[j], x[1])) for x in r["geser"][g]]
            o.append([st.fmean(y[0] for y in v) for _, v in sorted(H.items())])
        print(f"PB {nm}: {100*st.fmean(st.fmean(x) for x in o):+.2f}%/bulan t", [f"{tt(x):+.1f}" for x in o], f"rata {st.fmean(tt(x) for x in o):+.1f}, bulan {len(o[0])}")
