# Harga 60 menit Yahoo untuk saham likuid. python ambil_jam.py <cache> <tujuan>
import glob, json, os, statistics as st, sys, time, urllib.request as U
from concurrent.futures import ThreadPoolExecutor
t0 = time.time(); K = []
for p in glob.glob(os.path.join(sys.argv[1], "*_15th.json")):
    k = os.path.basename(p)[:-10]
    if k == "IHSG": continue
    b = json.load(open(p))[-250:]; m = st.median((x.get("v") or 0)*(x.get("c") or 0) for x in b) if b else 0
    if m >= 2e9: K.append((m, k))
K = [k for _, k in sorted(K, reverse=True)][:260]
def satu(k):
    q = os.path.join(sys.argv[2], k+".json")
    if os.path.exists(q) or time.time()-t0 > 95: return
    try: r = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{k}.JK?range=729d&interval=60m", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]
    except Exception: return
    z = r["indicators"]["quote"][0]; json.dump([[t, o, h, l, c, v] for t, o, h, l, c, v in zip(r["timestamp"], z["open"], z["high"], z["low"], z["close"], z["volume"]) if c], open(q, "w"))
with ThreadPoolExecutor(6) as ex: list(ex.map(satu, K))
print("berkas jam", len(os.listdir(sys.argv[2])), "dari", len(K), f"{time.time()-t0:.0f}s")
