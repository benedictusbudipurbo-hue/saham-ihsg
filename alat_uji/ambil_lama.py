# Ambil harga harian penuh + pemecahan saham dari Yahoo untuk PROTOKOL_buta.txt. python ambil_lama.py <folder tujuan>
import csv, json, os, sys, time, urllib.request as U
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
W = timezone(timedelta(hours=7)); D = sys.argv[1]; K = [r["kode"] for r in csv.DictReader(open("daftar_emiten.csv", encoding="utf-8"))]; t0 = time.time()
def satu(k):
    p = os.path.join(D, k+".json")
    if os.path.exists(p) or time.time()-t0 > 100: return 0
    for _ in range(2):
        try:
            r = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{k}.JK?period1=0&period2=1325376000&interval=1d&events=split", headers={"User-Agent": "Mozilla/5.0"}), timeout=15))["chart"]["result"][0]; break
        except Exception as e:
            if "400" in str(e) or "404" in str(e): r = None; break
            r = 0; time.sleep(1)
    if r == 0: return 0
    b = []
    if r and r.get("timestamp"):
        q = r["indicators"]["quote"][0]; b = [[datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"), o, h, l, c, v] for t, o, h, l, c, v in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"]) if c]
    json.dump({"b": b}, open(p, "w")); return len(b) > 0
with ThreadPoolExecutor(8) as ex: print("diambil", sum(ex.map(satu, K)), "berkas", len(os.listdir(D)), "dari", len(K), f"{time.time()-t0:.0f}s")
