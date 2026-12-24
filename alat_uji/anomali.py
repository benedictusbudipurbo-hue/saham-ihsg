"""Arti masa anomali, PROTOKOL_anomali.txt (dipakai uji_anomali_*.py)."""
import json, math, os
from uji_indeks import TJ
def kalender(cache):
    I = [x for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")]; T = [x["t"] for x in I]; c = [x["c"] for x in I]; ix = {t: i for i, t in enumerate(T)}; n = len(T); D = {"MSCI": [], "FTSE/S&P": [], "LQ45": []}
    from datetime import date
    for i in range(1, n-1):
        m, m1 = T[i][5:7], T[i+1][5:7]
        if m != m1 and m in ("02", "05", "08", "11") and T[i] < "2020": D["MSCI"].append(i)
        if m != T[i-1][5:7] and m in ("02", "08"): D["LQ45"].append(i)
        d, e = date.fromisoformat(T[i]), date.fromisoformat(T[i+1])
        if m in ("03", "06", "09", "12"):
            j3 = 15+(4-date(d.year, d.month, 15).weekday()) % 7
            if d.day <= j3 and (e.day > j3 or e.month != d.month): D["FTSE/S&P"].append(i)      # hari bursa terakhir s.d. Jumat ketiga
    D["MSCI"] += [ix[t] for t in TJ if t in ix]
    A1 = {j for L in D.values() for i in L for j in range(i-5, i+6)}; r = [0]+[math.log(c[i]/c[i-1]) for i in range(1, n)]; g = [None]*n
    for i in range(20, n): g[i] = math.sqrt(sum(x*x for x in r[i-19:i+1])/20)
    A2 = set()
    for i in range(270, n):
        L = sorted(x for x in g[max(20, i-750):i]); A2 |= {i} if g[i] >= L[int(.8*len(L))] or c[i] <= .85*max(c[i-249:i+1]) else set()
    return T, {k: {T[i] for i in L} for k, L in D.items()}, {T[i] for i in A1 if 0 <= i < n}, {T[i] for i in A2}
