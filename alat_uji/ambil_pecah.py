# Daftar pemecahan saham seluruh masa untuk berkas ambil_lama.py. python ambil_pecah.py <folder>
import glob, json, os, sys, time, urllib.request as U
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
W = timezone(timedelta(hours=7)); t0 = time.time()
def satu(p):
    d = json.load(open(p))
    if "s" in d or not d["b"] or d["b"][0][0] > "2010-09" or time.time()-t0 > 60: return
    try: r = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{os.path.basename(p)[:-5]}.JK?period1=0&period2=1798000000&interval=3mo&events=split", headers={"User-Agent": "Mozilla/5.0"}), timeout=15))["chart"]["result"][0]
    except Exception: return
    d["s"] = sorted([datetime.fromtimestamp(x["date"], W).strftime("%Y-%m-%d"), x["numerator"]/x["denominator"]] for x in (r.get("events") or {}).get("splits", {}).values()); json.dump(d, open(p, "w"))
F = glob.glob(os.path.join(sys.argv[1], "*.json"))
with ThreadPoolExecutor(8) as ex: list(ex.map(satu, F))
D = [json.load(open(p)) for p in F]; U_ = [d for d in D if d["b"] and d["b"][0][0] <= "2010-09"]; print("saham lama", len(U_), "sudah ada daftar pecah", sum("s" in d for d in U_), "punya pemecahan", sum(bool(d.get("s")) for d in U_), f"{time.time()-t0:.0f}s"); print("mulai", sorted(d["b"][0][0][:4] for d in U_)[::40])
