# PROTOKOL_dividen_ubah.txt. python ambil_dividen.py <keluar> <folder harga> [folder harga ...]  : dividen Yahoo untuk tiap s_KODE.json
import glob, json, os, sys, time, urllib.request as Q
from concurrent.futures import ThreadPoolExecutor
O, D = sys.argv[1], sys.argv[2:]; os.makedirs(O, exist_ok=True)
K = sorted({os.path.basename(p)[2:-5] for d in D for p in glob.glob(os.path.join(d, "s_*.json")) if not os.path.basename(p).startswith("s__")})
def f(k):
    p = os.path.join(O, "s_"+k+".json")
    if os.path.exists(p): return "ada"
    for _ in range(3):
        try:
            r = json.load(Q.urlopen(Q.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{k}?period1=946684800&period2=1798070400&interval=3mo&events=div", headers={"User-Agent": "Mozilla/5.0"}), timeout=20)); r = (r["chart"]["result"] or [{}])[0]
            json.dump(sorted([x["date"], x["amount"]] for x in ((r.get("events") or {}).get("dividends") or {}).values()), open(p, "w")); return "ok"
        except Exception as e:
            if "404" in str(e) or "400" in str(e): return "404"
            time.sleep(2)
    return "gagal"
with ThreadPoolExecutor(8) as ex: r = list(ex.map(f, K))
print(len(K), {x: r.count(x) for x in set(r)})
