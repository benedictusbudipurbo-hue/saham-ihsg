# PROTOKOL_irisan.txt. python uji_irisan.py <cache> <jkse_lama.json> yahoo|lama|bei|bei_yahoo|bei_nol <folder harga>
import bisect, csv, glob, json, math, os, random, statistics as st, sys
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
import skor_baru as SB
from uji_portofolio import tegang
E_ = os.environ.get; BS = float(E_("BIAYA", .003)); JT = float(E_("JATUH", .10)); KF = E_("KF");  GS = (0, 5, 10, 15)
def bar_bei(p):
    b = []; g = 1.0
    for r in csv.DictReader(open(p)):
        c, pv = float(r["close"] or 0), float(r["previous"] or 0)
        if not c: continue
        if b: g *= (b[-1]["r"]/pv) if pv and abs(pv/b[-1]["r"]-1) > .001 else 1      # faktor pecah/rights: tutup lama ke 'previous' resmi
        v = float(r["volume"] or 0); b.append({"t": r["date"], "r": c, "g": g, "h": float(r["high"] or 0) if v else c, "l": float(r["low"] or 0) if v else c, "v": v, "nl": float(r["value"] or 0)})
    for x in b: s = x["g"]/g; x["c"] = x["r"]*s; x["h"] = (x["h"] or x["r"])*s; x["l"] = (x["l"] or x["r"])*s; x["v"] /= s
    return b
def satu(a):
    p, T, M, md = a
    if md == "lama": k = os.path.basename(p)[:-5]; b = [{"t": x[0], "o": x[1], "h": x[2] or x[4], "l": x[3] or x[4], "c": x[4], "v": x[5] or 0} for x in json.load(open(p))["b"] if x[4]]
    elif md == "yahoo": k = os.path.basename(p)[:-10]; b = SB.muat([p])
    else: k = os.path.basename(p)[:-4]; b = bar_bei(p)
    n = len(b)
    if n < 270: return None
    c = [x["c"] for x in b]; nl = [x["nl"] if "nl" in x else (x.get("v") or 0)*x["c"] for x in b]; ix = {x["t"]: i for i, x in enumerate(b)}; F = {}
    for t in M:
        i = ix.get(t)
        if i is not None and i >= 260 and (f := SB.ciri(b, c, nl, i)): F[t] = tuple(f)
    if not F: return None
    P = [None]*len(T); g = 1.0; lalu = None; K1 = set(); K2 = set(); KL = set(); diam = 0; mulai = None; nol = None; t0 = min(F)
    for d, t in enumerate(T):
        i = ix.get(t); ada = i is not None and (b[i].get("v") or 0) > 0
        if i is not None:
            if lalu is not None: r = c[i]/lalu; g *= r if .6 < r < 1.6 else 1
            if ada and i > 20 and lalu:
                r = c[i]/lalu-1
                if .07 <= r < .36 and b[i]["v"] >= 5*sum((x.get("v") or 0) for x in b[i-19:i+1])/20: K1.add(d)
                if -.4 < r <= -JT: K2.add(d)
                if r <= -.065 and c[i] <= b[i]["l"]*1.0001: KL.add(d)
            lalu = c[i]
        if lalu is None: continue
        P[d] = g
        if ada: diam = 0
        else:
            diam += 1
            if diam == 60 and nol is None and t > t0: nol = d-59
    if nol is None and diam >= 20: nol = len(T)-diam      # hilang di ujung data
    if md == "bei_nol" and nol is not None:
        for d in range(nol, len(T)): P[d] = 1e-9
    return k, F, P, K1, K2, nol, KL
if __name__ == "__main__":
    C, J, md, FL = sys.argv[1:5]; W = timezone(timedelta(hours=7)); q = json.load(open(J))["chart"]["result"][0]
    D = {datetime.fromtimestamp(t, W).strftime("%Y-%m-%d"): x for t, x in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]) if x}
    if md == "lama": D = {t: x for t, x in D.items() if "1998-07" < t < "2012"}
    else: D = {x["t"]: x["c"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")}
    T = sorted(D); ci = [D[t] for t in T]; n = len(T); z = tegang(ci); AW, AK = {"lama": ("2003", "2012"), "yahoo": ("2019", "2027")}.get(md, ("2021-03", "2027"))
    M = {s: [i for i in range(270, n-2) if T[i-s][:7] != T[i-s-1][:7]] for s in GS}; semua = sorted({T[i] for L in M.values() for i in L if T[i] >= str(int(AW[:4])-1)})
    pp = sorted(glob.glob(os.path.join(FL, {"yahoo": "*_15th.json", "lama": "*.json"}.get(md, "*.csv")))); pp = [p for p in pp if "IHSG" not in p]
    if md == "bei_yahoo": pp = [p for p in pp if os.path.exists(os.path.join(C, os.path.basename(p)[:-4]+"_15th.json"))]
    with Pool(int(E_("KERJA", 3))) as pl: R = [x for x in pl.imap_unordered(satu, [(p, T, semua, md) for p in pp], chunksize=15) if x]
    R.sort(key=lambda x: x[0]); PR = {x[0]: x[2] for x in R}; K1 = {x[0]: x[3] for x in R}; K2 = {x[0]: x[4] for x in R}; LK = {x[0]: x[6] for x in R}; NOL = {x[0]: x[5] for x in R if x[5] is not None}
    w = list(json.load(open(os.path.join(A, "..", "bobot_biasa.json")))["20"].values()); U = {}
    for t in semua:
        q = [(x[0], x[1][t]) for x in R if t in x[1]]
        if len(q) < (25 if md == "lama" else 50): continue
        rk = list(zip(*[SB.rank([f[j] for _, f in q]) for j in range(13)])); s = [sum(a*b for a, b in zip(w, r)) for r in rk]; o = sorted(range(len(q)), key=lambda i: -s[i]); U[t] = ([q[i][0] for i in o], {k: f[6] for k, f in q})
    a0 = max(bisect.bisect_left(T, AW)-1, max(min(i for i in M[s] if T[i] in U) for s in GS)+1); a1 = bisect.bisect_left(T, AK); ih = [x/ci[a0] for x in ci[a0:a1]]; print(md, "saham", len(R), "sinyal", len(U), T[a0], T[a1-1], "| hilang/berhenti >=60 hari:", len(NOL))
    def jalan(s, pilih="skor", rd=None, keluar=None, p=0, bobot=None):
        """nilai harian a0..a1; pilih skor|semua|acak|sangga"""
        mi = set(M[s]); awal = max((i for i in M[s] if i <= a0-1 and T[i] in U), default=None); pos = {}; tn = 1.0; tunda = set(); V = []; gt = []; nk = nh = 0; pakai = False; st0 = awal if awal is not None else a0
        for d in range(st0, a1):
            if d > st0: pos = {k: u*PR[k][d]/PR[k][d-1] for k, u in pos.items()}
            if d-1 in mi: tunda = set()
            if d-1 in mi and T[d-1] in U or d == st0 and False:
                L, vl = U[T[d-1]]; m = len(L)//5; tot = tn+sum(pos.values())
                if z[d-1]: q = []
                elif pilih == "skor": q = L[:m]
                elif pilih == "semua": q = L
                elif pilih == "acak": q = rd.sample(L, m)
                else: at = set(L[:2*m]); q = [k for k in L if k in pos and k in at][:m]; q += [k for k in L if k not in q][:m-len(q)]
                q = [k for k in q if PR[k][d] and PR[k][d] > 1e-8]
                if q:
                    g = [1/vl[k] for k in q] if bobot else [1]*len(q)
                    if bobot == "kocok": rd.shuffle(g)
                    sg = sum(g); tuju = {k: tot*x/sg for k, x in zip(q, g)}
                    if pos: gt.append(sum(k not in pos for k in q)/len(q))
                else: tuju = {}
                bi = BS*sum(abs(tuju.get(k, 0)-pos.get(k, 0)) for k in set(tuju) | set(pos)); pos = {k: u*(1-bi/tot) for k, u in tuju.items()}; tn = tot-bi-sum(pos.values())
            elif keluar and pos:
                for k in list(pos):
                    nh += 1
                    if k in tunda or ((d-1 in keluar[k]) if keluar != "acak" else rd.random() < p):
                        if KF and d in LK[k]: tunda.add(k); continue
                        tunda.discard(k); nk += 1; tn += pos.pop(k)*(1-BS)
            if d >= a0: V.append(tn+sum(pos.values()))
        return [x/V[0] for x in V], gt, nk, nh
    gab = lambda VS: [sum(x)/len(x) for x in zip(*VS)]
    def dd(v): pk = 0; o = 0; [(pk := max(pk, x), o := min(o, x/pk-1)) for x in v]; return 100*o
    MA = {"lama": (("2003-07", "2003", "2008"), ("2008-11", "2008", "2012")), "yahoo": (("2019-21", "2019", "2022"), ("2022-23", "2022", "2024"), ("2024-26", "2024", "2027"))}.get(md, (("2021-23", "2021-03", "2024"), ("2024-26", "2024", "2027")))
    def ms(v): return " ".join(f"{lb} {100*(v[bisect.bisect_left(T, b)-1-a0]/v[max(0, bisect.bisect_left(T, a)-1-a0)]-1):+.0f}" for lb, a, b in MA)
    bl = [i-a0 for i in range(a0+1, a1) if T[i][:7] != T[i-1][:7]]; lg = lambda v: [math.log(v[b]/v[a]) for a, b in zip(bl, bl[1:])]
    def tt(v, u): d = [a-b for a, b in zip(lg(v), lg(u))]; return st.fmean(d)/st.stdev(d)*len(d)**.5
    f = lambda v: f"{100*(v[-1]-1):+.0f}% (dd {dd(v):.0f}) [{ms(v)}]"
    rd = random.Random(20); B = {s: jalan(s) for s in GS}; G = gab([B[s][0] for s in GS]); P3 = gab([jalan(s, "semua")[0] for s in GS]); ac = [gab([jalan(s, "acak", rd)[0] for s in GS]) for _ in range(2 if KF else 60 if md in ("yahoo", "lama") else 30)]; ak = sorted(x[-1] for x in ac)
    print("KA IHSG", f(ih)); print("   P3 bertahap", f(P3)); print("   P4 tiap geser", " ".join(f"{100*(B[s][0][-1]-1):+.0f}(dd {dd(B[s][0]):.0f})" for s in GS)); print("   P4 BERTAHAP", f(G), f"t vs IHSG {tt(G, ih):+.1f} vs P3 {tt(G, P3):+.1f} | acak tengah {100*(st.median(ak)-1):+.0f} tertinggi {100*(ak[-1]-1):+.0f}, mengalahkan {100*sum(x < G[-1] for x in ak)/len(ak):.0f}%")
    if KF:
        X = {s: jalan(s, keluar=K2) for s in GS}; p = sum(X[s][2] for s in GS)/sum(X[s][3] for s in GS); g = gab([X[s][0] for s in GS]); a = sorted(gab([jalan(s, keluar="acak", rd=rd, p=p)[0] for s in GS])[-1] for _ in range(int(E_("ACAK", 40))))
        print(f"KF {md} jatuh {100*JT:.0f}% biaya {100*BS:.1f}%:", f(g), "menang", sum(X[s][0][-1] > B[s][0][-1] for s in GS), "dari 4 lawan P4", f"{100*(G[-1]-1):+.0f} (dd {dd(G):.0f}) | keluar {sum(X[s][2] for s in GS)}x | acak tengah {100*(st.median(a)-1):+.0f} mengalahkan {100*sum(x < g[-1] for x in a)/len(a):.0f}% | t vs P4 {tt(g, G):+.1f}"); sys.exit()
    if md.startswith("bei"):
        kena = sorted({(k, T[NOL[k]]) for s in GS for i in M[s] if T[i] in U and not z[i] for k in U[T[i]][0][:len(U[T[i]][0])//5] if k in NOL and i < NOL[k] <= i+22}); print("   pernah dipegang saat berhenti:", kena); sys.exit()
    def lapor(nm, X, acak): # X[s]=nilai
        g = gab([X[s] for s in GS]); m = sum(X[s][-1] > B[s][0][-1] for s in GS); a = sorted(gab([acak(s) for s in GS])[-1] for _ in range(30)) if acak else None
        print(f"{nm:24s}", f(g), "menang", m, "dari 4:", " ".join(f"{100*(X[s][-1]-1):+.0f}" for s in GS), f"| acak tengah {100*(st.median(a)-1):+.0f} mengalahkan {100*sum(x < g[-1] for x in a)/30:.0f}%" if a else "")
    X = {s: jalan(s, "sangga") for s in GS}; print("pergantian isi P4", f"{100*st.fmean(x for s in GS for x in B[s][1]):.0f}%", "penyangga", f"{100*st.fmean(x for s in GS for x in X[s][1]):.0f}%"); lapor("KC penyangga", {s: X[s][0] for s in GS}, None)
    for nm, K in (("KD1 keluar lonjakan", K1), ("KD2 keluar jatuh 10%", K2)):
        X = {s: jalan(s, keluar=K) for s in GS}; p = sum(X[s][2] for s in GS)/sum(X[s][3] for s in GS); print(nm, "jumlah keluar", [X[s][2] for s in GS], f"peluang/hari {100*p:.2f}%"); lapor(nm, {s: X[s][0] for s in GS}, lambda s: jalan(s, keluar="acak", rd=rd, p=p)[0])
    lapor("KE kebalikan gejolak", {s: jalan(s, bobot="ya")[0] for s in GS}, lambda s: jalan(s, bobot="kocok", rd=rd)[0])
