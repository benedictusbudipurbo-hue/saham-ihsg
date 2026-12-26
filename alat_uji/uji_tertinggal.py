# PROTOKOL_tertinggal.txt. python uji_tertinggal.py kurs <folder kurs> | nilai <folder indeks> <folder kurs> <jkse_lama> <cache/tgl>
import json, math, os, statistics as st, sys, time, urllib.request as Q
from collections import defaultdict
from datetime import datetime, timedelta, timezone
f = st.fmean; W = timezone(timedelta(hours=7))
MU = {"000001.SS": "CNY", "FTSEMIB.MI": "EUR", "GD.AT": "EUR", "PSEI.PS": "PHP", "WIG20.WA": "PLN", "XU100.IS": "TRY", "_AEX": "EUR", "_ATX": "EUR", "_AXJO": "AUD", "_BFX": "EUR", "_BSESN": "INR", "_BVSP": "BRL", "_CASE30": "EGP", "_FCHI": "EUR", "_FTSE": "GBP", "_GDAXI": "EUR", "_GNRI.QA": "QAR", "_GSPC": "USD", "_GSPTSE": "CAD", "_HSI": "HKD", "_IBEX": "EUR", "_J203.JO": "ZAR", "_KLSE": "MYR", "_KS11": "KRW", "_MERV": "ARS", "_MXX": "MXN", "_N225": "JPY", "_NZ50": "NZD", "_OMX": "SEK", "_SET.BK": "THB", "_SSMI": "CHF", "_STI": "SGD", "_TA125.TA": "ILS", "_TASI.SR": "SAR", "_TWII": "TWD", "_VNINDEX.VN": "VND"}
def bulan(b):
    B = defaultdict(list); [B[t[:7]].append(c) for t, c in b if c and c > 0]; return {m: st.median(v[-5:]) for m, v in B.items() if len(v) >= 5}
def nw(d, L):
    n = len(d); m = f(d); e = [x-m for x in d]; s = sum(x*x for x in e)/n+2*sum((1-k/(L+1))*sum(e[i]*e[i-k] for i in range(k, n))/n for k in range(1, min(L, n-1)+1)); return m/(s/n)**.5 if s > 0 else 0
def maju(m, k): y, b = int(m[:4]), int(m[5:7])-1+k; return f"{y+b//12}-{b%12+1:02d}"
def uji(P, k, lama, pegang, sisi, balik=False, buang=None):
    """-> [(bulan, [(bursa, selisih)])]"""
    o = []; N = [n for n in P if n != buang]
    for m in sorted({m for n in N for m in P[n]}):
        a, z = maju(m, -lama), maju(m, pegang); q = [(n, P[n][m]-P[n][a]) for n in N if m in P[n] and a in P[n]]
        if len(q) < 15: continue
        h = {n: P[n][z]-P[n][m] for n, _ in q if z in P[n]}
        if len(h) < 15: continue
        mu = f(math.exp(x)-1 for x in h.values()); q.sort(key=lambda x: (x[1], x[0]) if sisi == "buruk" else (-x[1], x[0])); L = [n for n, _ in q[:max(3, len(q)//5)] if n in h]
        if balik: L = [n for n in L if all(maju(m, -i) in P[n] for i in range(10)) and P[n][m] > f(P[n][maju(m, -i)] for i in range(10))]
        if L: o.append((m, [(n, math.exp(h[n])-1-mu, math.exp(h[n])-1) for n in L]))
    return o
if __name__ == "__main__":
    if sys.argv[1] == "kurs":
        D = sys.argv[2]; os.makedirs(D, exist_ok=True)
        for c in sorted(set(MU.values()) | {"IDR"}):
            p = os.path.join(D, c+".json")
            if c == "USD" or os.path.exists(p): continue
            for _ in range(3):
                try: r = json.load(Q.urlopen(Q.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{c}=X?period1=946684800&period2=1798300000&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; json.dump([[datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"), x] for t, x in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if x], open(p, "w")); break
                except Exception as e: print(c, e); time.sleep(1.5)
        print({x: (json.load(open(os.path.join(D, x)))[0][0]) for x in os.listdir(D)})
    else:
        DI, DK, J, C = sys.argv[2:6]; K = {p[:-5]: bulan(json.load(open(os.path.join(DK, p)))) for p in os.listdir(DK)}; P = {}
        z = json.load(open(J))["chart"]["result"][0]; I = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): c for t, c in zip(z["timestamp"], z["indicators"]["quote"][0]["close"]) if c}; I.update({x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")})
        def usd(b, c): B = bulan(b); return {m: math.log(v/(1 if c == "USD" else K[c][m])) for m, v in B.items() if m >= "2003" and (c == "USD" or m in K[c])}
        for n, c in MU.items():
            p = os.path.join(DI, n+".json"); P[n] = usd(json.load(open(p)), c) if os.path.exists(p) else {}
        P = {n: v for n, v in P.items() if len(v) >= 60}; print("bursa", len(P), " ".join(f"{n.strip('_').split('.')[0]}({min(v)}..{max(v)})" for n, v in P.items()))
        lon = [(n, m) for n, v in P.items() for m in v if maju(m, -1) in v and abs(v[m]-v[maju(m, -1)]) > .5]; print("lompatan > 50% sebulan (periksa):", lon)
        for nm, a in (("B1", (36, 12, "buruk")), ("B2", (60, 36, "buruk")), ("B3", (12, 12, "baik")), ("B4", (36, 12, "buruk", True))):
            o = uji(P, nm, *a); d = [f(x[1] for x in q) for _, q in o]; X = [x for _, q in o for x in q]; h = len(d)//2; t = nw(d, a[1]); mg = 100*sum(x[1] > 0 for x in X)/len(X); L1 = [f(f(x[1] for x in q) for _, q in uji(P, nm, *a, **{"buang": n})) for n in P]
            print(f"{nm} {100*f(d):+.1f}% per {a[1]} bln t {t:+.1f} paruh {100*f(d[:h]):+.1f}/{100*f(d[h:]):+.1f} mengalahkan rata-rata {mg:.0f}% untung (dolar) {100*sum(x[2] > 0 for x in X)/len(X):.0f}% | bulan {len(d)} {o[0][0]}..{o[-1][0]} | tanpa satu bursa {100*min(L1):+.1f}..{100*max(L1):+.1f}", "LOLOS" if t >= 2.5 and f(d[:h]) > 0 and f(d[h:]) > 0 and mg >= 55 and min(L1) > 0 else "tidak lolos")
        P2 = dict(P); P2["IHSG"] = usd(sorted(I.items()), "IDR"); m = max(P2["IHSG"]); print("\nIHSG terakhir", m)
        for lama in (12, 36, 60):
            for mm in (m, maju(m, -1)):
                q = sorted((P2[n][mm]-P2[n][maju(mm, -lama)], n) for n in P2 if mm in P2[n] and maju(mm, -lama) in P2[n])
                if len(q) >= 15: r = [n for _, n in q].index("IHSG")+1; print(f" {lama} bln s.d. {mm}: IHSG {100*(math.exp(dict((n, v) for v, n in q)['IHSG'])-1):+.0f}% (dolar), urutan {r} dari {len(q)} dari terburuk; tengah {100*(math.exp(st.median(v for v, _ in q))-1):+.0f}%"); break
        for lama, pg in ((36, 12), (60, 36)):
            o = [(b, x) for b, q in uji(P2, "", lama, pg, "buruk") for x in q if x[0] == "IHSG"]; print(f" IHSG pernah 20% terburuk {lama} bln: {len(o)} bulan {sorted({b[:4] for b, _ in o})}; {pg} bln kemudian selisih rata-rata {100*f([x[1] for _, x in o] or [0]):+.0f}%, untung dolar {sum(x[2] > 0 for _, x in o)}/{len(o)}")
