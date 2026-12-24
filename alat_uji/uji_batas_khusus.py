# PROTOKOL_untung.txt EC. python uji_batas_khusus.py <cache> <folder financials> <jkse_lama.json>
import bisect, csv, glob, json, os, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import batas_gerak as B, pembanding as P
if __name__ == "__main__":
    C, FN, J = sys.argv[1:4]; _, _, L = B.hitung(C, 60); V = {(t, k): v for t, k, v in L}; TK = defaultdict(list); [TK[k].append(t) for t, k in sorted(V)]; E = defaultdict(set)
    for k in TK:
        b = [x for x in json.load(open(os.path.join(C, k+"_15th.json"))) if x.get("c")]
        for i in range(max(21, len(b)-1500), len(b)):
            t = b[i]["t"]
            if (t, k) not in V: continue
            g = b[i]["c"]/b[i-1]["c"]-1; z = P.kunci(b, i)
            if .07 <= g < .36 and b[i]["v"] >= 5*sum(x.get("v") or 0 for x in b[i-19:i+1])/20: E["lonjakan"].add((t, k))
            if z: E["ARA" if z > 0 else "ARB"].add((t, k))
        p = os.path.join(FN, k+".csv")
        if os.path.exists(p):
            for r in csv.DictReader(open(p, encoding="utf-8")):
                d = r.get("published") or ""; i = bisect.bisect_left(TK[k], d) if d else 0
                if d and 0 < i: E["laporan terbit (tutup sebelum/hari terbit)"].add((TK[k][i-1], k)); E["laporan terbit (tutup sebelum/hari terbit)"].add((TK[k][i], k)) if i < len(TK[k]) and TK[k][i] == d else 0
    for r in csv.DictReader(open("rights.csv", encoding="utf-8")):
        if (r["tanggal_ex"], r["kode"]) in V: E["ex rights"].add((r["tanggal_ex"], r["kode"]))
    W = timezone(timedelta(hours=7)); r = json.load(open(J))["chart"]["result"][0]; ih = [(datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"), c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]; I = {ih[i][0]: ih[i][1]/ih[i-1][1]-1 for i in range(1, len(ih))}
    for x in V:
        g = I.get(x[0], 0)
        if g <= -.02: E["IHSG hari itu turun >=2%"].add(x)
        if g >= .02: E["IHSG hari itu naik >=2%"].add(x)
    E["semua"] = set(V)
    for nm, S in E.items():
        o = []
        for j, a in enumerate(("atas besok", "bawah besok", "atas 5h", "bawah 5h")): q = [V[x][j] for x in S if V[x][j] is not None]; o.append(f"{a} {100*sum(q)/max(1, len(q)):.1f}")
        print(f"{nm:42s} n{len(S)}", " | ".join(o))
