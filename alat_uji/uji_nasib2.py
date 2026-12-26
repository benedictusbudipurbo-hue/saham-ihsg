# PROTOKOL_nasib.txt, keterangan lanjutan (sesudah hasil). python uji_nasib2.py <cache/tgl> <lama> <div> <jkse_lama.json>
import glob, json, os, random, statistics as st, sys, time
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_nasib import f, saham
if __name__ == "__main__":
    C, FL, DV, JL = sys.argv[1:5]; K = sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(FL, "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in p})
    with Pool(3) as p: W = defaultdict(list); [W[x[0]].append((x[3], x[4])) for z, _ in p.map(saham, [(k, C, FL, DV) for k in K], chunksize=16) for x in z if x[1] == 5]
    r = json.load(open(JL))["chart"]["result"][0]; I = {time.strftime("%Y-%m-%d", time.gmtime(t+25200)): c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}
    I.update({x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")}); T = sorted(I); g = lambda y: I[next((t for t in T if t >= f"{y}-01-01"), T[-1])]
    print("IHSG Jan 2020 -> Des 2026:", f"{100*(I[T[-1]]/g(2020)-1):+.0f}%", T[0], T[-1])
    for y in sorted(W):
        if len(W[y]) >= 20: v = [x[0] for x in W[y]]; i = g(y+5)/g(y)*1.02**5; print(y, f"IHSG+div {100*(i-1):+.0f}% | saham mengalahkan IHSG {100*f(x > i for x in v):.0f}%, deposito {100*f(x > 1.04**5 for x in v):.0f}%, tengah {100*(st.median(v)-1):+.0f}%, rata {100*(f(v)-1):+.0f}%, pernah turun >=50% {100*f(x[1] <= -.5 for x in W[y]):.0f}%")
    for nm, Y in (("mulai 2005-10", range(2005, 2011)), ("mulai 2011-22", range(2011, 2023))):
        r = random.Random(76); Y = [y for y in Y if len(W[y]) >= 20]
        for m in (1, 3, 5, 10, 20): u = [f(x[0] for x in r.sample(W[y], m))*.987 for y in (r.choice(Y) for _ in range(5000))]; print(f"{nm} {m:2d} saham: menang deposito {100*f(x > 1.04**5 for x in u):.0f}% rugi {100*f(x < 1 for x in u):.0f}% rugi >=30% {100*f(x <= .7 for x in u):.0f}% tengah {100*(st.median(u)-1):+.0f}%")
