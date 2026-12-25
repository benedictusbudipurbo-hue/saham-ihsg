# PROTOKOL_dividen.txt. python uji_dividen.py <cache/tgl> <folder dividen>
import glob, json, os, statistics as st, sys, time
from collections import defaultdict
f = st.fmean; fr = lambda p: 1 if p < 200 else 2 if p < 500 else 5 if p < 2000 else 10 if p < 5000 else 25
def bacadiv(p):
    d = json.load(open(p)); d = d.get("chart", {}).get("result", [d])[0] if isinstance(d, dict) else d
    if isinstance(d, dict): d = (d.get("events") or d).get("dividends", d if "events" not in d else {})
    o = {}
    for x in (d.values() if isinstance(d, dict) else d or []):
        if isinstance(x, dict): t = x.get("date", x.get("t")); a = x.get("amount", x.get("d", x.get("a")))
        else: t, a = x[0], x[1]
        t = time.strftime("%Y-%m-%d", time.gmtime(t+25200)) if isinstance(t, (int, float)) else t; o[t] = o.get(t, 0)+a
    return o
def t(X):
    m = f(x[1] for x in X); Q = defaultdict(float); [Q.__setitem__(a, Q[a]+b-m) for a, b in X]; n = len(Q); return 100*m, m/((sum(x*x for x in Q.values())*n/(n-1))**.5/len(X))
if __name__ == "__main__":
    C, DV = sys.argv[1:3]; T = [x["t"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; ti = {d: i for i, d in enumerate(T)}; n = len(T); DF = {os.path.basename(p).split(".")[0].split("_")[0]: p for p in glob.glob(os.path.join(DV, "*.json"))}; S = {}
    for p in sorted(glob.glob(os.path.join(C, "*_15th.json"))):
        k = os.path.basename(p)[:-10]
        if k == "IHSG": continue
        c = [0.0]*n; v = [0.0]*n
        for x in json.load(open(p)):
            i = ti.get(x["t"])
            if i is not None and x.get("c"): c[i] = x["c"]; v[i] = (x.get("v") or 0)*x["c"]
        for i in range(1, n): c[i] = c[i] or c[i-1]
        S[k] = (c, v, bacadiv(DF[k]) if k in DF else {})
    L = {}
    def lik(k, i):
        z = (k, i)
        if z not in L: v = S[k][1][i-59:i+1]; L[z] = sum(1 for x in v if x) >= 45 and st.median(v) >= 1e9
        return L[z]
    EX = {k: sorted(ti[d] for d in s[2] if d in ti) for k, s in S.items()}; W = (("D1 SEBELUM", -6, -1, 0), ("D2 TANGKAP", -1, 0, 1), ("D3 TAHAN", -1, 20, 1)); MB = {}
    def biasa(a, b):
        if (a, b) not in MB:
            r = [s[0][b]/s[0][a]-1 for k, s in S.items() if s[0][a] and s[1][a] and lik(k, a) and .3 < s[0][b]/s[0][a] < 3 and not any(a < e <= b for e in EX[k])]; MB[a, b] = f(r) if len(r) >= 15 else None
        return MB[a, b]
    E = []; J = []
    for k, (c, v, dv) in S.items():
        for d, am in dv.items():
            i = ti.get(d)
            if i is None or i < 70 or i+20 >= n or not c[i-1] or not v[i-1] or not v[i] or not lik(k, i-6): continue
            y = am/c[i-1]
            if not .01 <= y < .5 or not .6 < c[i]/c[i-1] < 1.5: continue
            E.append((k, i, y, am)); J.append((y, (1-c[i]/c[i-1]+(biasa(i-1, i) or 0))/y))
    print("kejadian", len(E), "| bagian dividen yang hilang di hari ex, tengah:", {nm: round(st.median(r for y, r in J if a <= y < b), 2) for nm, a, b in (("1-3%", .01, .03), (">=3%", .03, 1), (">=6%", .06, 1))}, "| turun lebih kecil dari dividen (>=3%):", round(100*f(r < 1 for y, r in J if y >= .03)), "%")
    for pl, gs in (("NYATA", 0), ("TANGGAL PALSU", 60)):
        for nm, a, b, dd in W:
            for kl, lo, hi in ((">=3%", .03, 1), ("1-3%", .01, .03), (">=6%", .06, 1)) if not gs else ((">=3%", .03, 1),):
                X = []
                for k, i, y, am in E:
                    i += gs
                    if not lo <= y < hi or i+20 >= n or (gs and any(i-7 < e <= i+20 for e in EX[k])): continue
                    c = S[k][0]; h = c[i+b]/c[i+a]-1+(0 if gs else dd*.9*am/c[i+a]); m = biasa(i+a, i+b)
                    if m is not None and -.7 < h < 2: X.append((T[i][:7], h-m, h-.004-fr(c[i+a])/c[i+a], h-m-.004-fr(c[i+a])/c[i+a]))
                g = lambda j, z=lambda x: 1: t([(x[0], x[j]) for x in X if z(x)]); A = lambda x: x[0] < "2020"; B = lambda x: x[0] >= "2020"
                m, u = g(1); q = (g(1, A)[0], g(1, B)[0]); s = g(3); r = g(2); ly = min(g(3, A)[0], g(3, B)[0], g(2, A)[0], g(2, B)[0]); ps = "POLA" if u >= 2.4 and min(q) > 0 else "MINUS KUAT" if u <= -2.4 and max(q) < 0 else "tidak"
                print(f"{pl} {nm} {kl} n {len(X)}: selisih {m:+.2f}% t {u:+.1f} (2012-19 {q[0]:+.2f}, 2020-26 {q[1]:+.2f}) unggul {100*f(x[1] > 0 for x in X):.0f}% | bersih {s[0]:+.2f}% t {s[1]:+.1f}, hasil bersih {r[0]:+.2f}% t {r[1]:+.1f} | {ps}", "LAYAK" if ps == "POLA" and ly > 0 and s[1] >= 2 and r[1] >= 2 else "")
