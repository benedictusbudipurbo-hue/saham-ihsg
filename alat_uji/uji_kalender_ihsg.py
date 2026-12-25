# PROTOKOL_kalender_luar.txt. python uji_kalender_ihsg.py <jkse_lama> <cache/tgl>   : K3 dan K4 di IHSG
import json, math, os, statistics as st, sys
from datetime import datetime, timedelta, timezone
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_kalender_luar import tt, ukur
f = st.fmean; z = json.load(open(sys.argv[1]))["chart"]["result"][0]; W = timezone(timedelta(hours=7)); b = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): c for t, c in zip(z["timestamp"], z["indicators"]["quote"][0]["close"]) if c}
b.update({x["t"]: x["c"] for x in json.load(open(os.path.join(sys.argv[2], "IHSG_15th.json"))) if x.get("c")}); b = sorted(b.items()); R = [(y[0], math.log(y[1]/x[1])) for x, y in zip(b, b[1:]) if .7 < y[1]/x[1] < 1.4]; o, P = ukur(R); print(b[0][0], b[-1][0], len(b), "K1", P["K1"], "K2", P["K2"])
for k, s in (("K3", 100), ("K4", 100)):
    d = o[k]; ms = [f([x for y, x in d.items() if a <= y < e] or [0]) for a, e in (("1990", "2004"), ("2004", "2012"), ("2012", "2019"), ("2019", "2100"))]; v = list(d.values()); print(f"{k} IHSG {s*f(v):+.2f} t {tt(v):+.1f} masa {' '.join(f'{s*x:+.2f}' for x in ms)} | tahun + {sum(x > 0 for x in v)}/{len(v)}", "LOLOS (CALON)" if tt(v) >= 2 and sum(x > 0 for x in ms) >= 3 else "tidak lolos")
