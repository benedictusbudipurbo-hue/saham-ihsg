# PROTOKOL_niche4.txt Y. python uji_aturan_pemerintah.py cache/<tgl>
import bisect, csv, json, os, statistics as st, sys
from collections import defaultdict
C = sys.argv[1]; A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = {}
def muat(k):
    if k not in D:
        try: b = [(x["t"], x["c"]) for x in json.load(open(os.path.join(C, k+"_15th.json"))) if x.get("c")]
        except Exception: b = []
        D[k] = ([x[0] for x in b], [x[1] for x in b])
    return D[k]
J = ((0, 0), (1, 5), (1, 20), (1, 60)); T, I = muat("IHSG"); R = []
def gerak(k, t, a, z):
    X, c = muat(k); i = bisect.bisect_left(T, t)
    if i+z >= len(T) or not X: return None
    f = lambda q: bisect.bisect_right(X, q)-1; u, v = f(T[i+a-1]), f(T[i+z])
    return c[v]/c[u]-1 if u >= 0 and X[u] >= T[max(0, i-15)] else None
for e in csv.DictReader(open(os.path.join(A, "aturan_pemerintah.csv"), encoding="utf-8")):
    o = []
    for a, z in J:
        ih = gerak("IHSG", e["tanggal"], a, z); q = [x for x in (gerak(k, e["tanggal"], a, z) for k in e["saham"].split()) if x is not None]
        o.append(None if ih is None or not q else st.fmean(q)-(0 if e["saham"] == "IHSG" else ih))
    R.append((e, o)); print(e["tanggal"], f'{e["jenis"]:12s}{e["arah"]:4s}', " ".join("   --  " if x is None else f"{100*x:+6.1f}%" for x in o), e["peristiwa"][:75])
print("\nkolom: hari 0, +1..5, +1..20, +1..60 (saham sasaran dikurangi IHSG)")
def rangkum(nm, L):
    print(nm, "n", len(L), end=" ")
    for j in range(4):
        q = [o[j] for _, o in L if o[j] is not None]
        if q: print(f"| {'hari0 +5 +20 +60'.split()[j]}: rata {100*st.fmean(q):+.1f}% tengah {100*st.median(q):+.1f}% turun {sum(x < 0 for x in q)}/{len(q)}", end=" ")
    print()
P = [x for x in R if x[0]["saham"] != "IHSG" and x[0]["jenis"] != "pejabat"]
rangkum("ATURAN buruk", [x for x in P if x[0]["arah"] == "neg"]); rangkum("ATURAN baik ", [x for x in P if x[0]["arah"] == "pos"]); rangkum("  aturan buruk & hari0 turun >=3%", [x for x in P if x[0]["arah"] == "neg" and x[1][0] is not None and x[1][0] <= -.03])
for j in ("ekspor", "cukai", "harga_diatur", "royalti"): rangkum("  "+j, [x for x in P if x[0]["jenis"] == j])
G = [x for x in R if x[0]["jenis"] == "pejabat"]; rangkum("PEJABAT naik", [x for x in G if x[0]["arah"] == "pos"]); S = []
for e, _ in G:
    if e["arah"] == "pos":
        for k in e["saham"].split(): S.append((e, [None if (x := gerak(k, e["tanggal"], a, z)) is None else x-(gerak("IHSG", e["tanggal"], a, z) or 0) for a, z in J])); print("    ", e["tanggal"], k, " ".join("   --  " if x is None else f"{100*x:+6.1f}%" for x in S[-1][1]))
rangkum("PEJABAT per saham", S)
