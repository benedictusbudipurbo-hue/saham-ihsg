# harga sebelum 2005-03 untuk uji_2000.py (PROTOKOL_2000.txt). python ambil_2000.py <folder>
import json, os, sys, urllib.parse, urllib.request as Q
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_negara import NG as N1
from uji_negara2 import NG as N2
from uji_luar import N4
B = {**{k: (v[1], v[2]) for k, v in N1.items() if k != "Filipina"}, **{k: (v[1], v[2]) for k, v in N2.items()}, "Tiongkok": (N4["Tiongkok s.d. 2010"][1], N4["Tiongkok s.d. 2010"][3]), "Mesir": (N4["Mesir"][1], N4["Mesir"][3])}
def satu(a):
    D, s = a; p = os.path.join(D, "s_"+s+".json")
    if os.path.exists(p): return 0
    try:
        r = json.load(Q.urlopen(Q.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?period1=0&period2=1109635200&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; b = [[(datetime(1970, 1, 1)+timedelta(seconds=t+25200)).strftime("%Y-%m-%d"), c, v or 0] for t, c, v in zip(r["timestamp"], q["close"], q["volume"]) if c]
    except Exception as e: return -1 if "40" in str(e) else -2
    if len(b) < 300: return -1
    json.dump(b, open(p, "w")); return 1
if __name__ == "__main__":
    D = sys.argv[1]; os.makedirs(D, exist_ok=True)
    with ThreadPoolExecutor(8) as ex:
        for nm, (sf, L) in B.items(): r = list(ex.map(satu, [(D, k+sf) for k in dict.fromkeys(L.split())])); print(nm, "diminta", len(r), "ada", sum(x >= 0 for x in r), "gagal jaringan", r.count(-2), flush=True)
