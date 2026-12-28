# PROTOKOL_pencaritahun.txt
# python uji_pencaritahun.py panel <pkl> luar <folder div,...> <folder...> | indo <div> <cache> <lama> | bei <div> <harga bei>
# python uji_pencaritahun.py cari <pkl> <aturan.json> naik|turun  |  uji <pkl> <aturan.json> naik|turun
import glob, json, os, pickle, random, statistics as st, sys, time
os.environ["HARI"] = "250"; os.environ["BUANG"] = "1"
from bisect import bisect_left
from collections import defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uji_pencari as U
from uji_modalpemegang import baca, AKHIR
f = st.fmean; H = int(os.environ.get("TAHAN", 250)); U.TU = 2.5; U.MINC, U.MINU = 4, 2
U.CIRI = ("imbal dividen", "naik20", "naik60", "naik120", "naik250x20", "puncak250", "puncak750", "terendah250", "umurpuncak", "rajin dividen", "gejolak60", "gejolak250", "gejolak20/250", "naik750", "dividen tumbuh", "harinaik60", "imbal vs 3th", "transaksi20/250", "transaksi60/500", "besartransaksi", "MA50", "MA50/200")
def saham(z):
    a, dv = z; m, b = baca(a); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]; n = len(b); O = []
    if n < 760+H: return m, O
    T = [q[0] for q in b]; c = [q[1] for q in b]; w = [q[1]*q[2] for q in b]; r = [0.0]+[c[i]/c[i-1]-1 for i in range(1, n)]; ad = [0]*(n+1); bk = [0]*(n+1); C = [0.0]*(n+1); W = [0.0]*(n+1); V = [0.0]*(n+1); X = [1.0]*n; dd = defaultdict(float)
    for t, u in dv:
        j = bisect_left(T, time.strftime("%Y-%m-%d", time.gmtime(t+25200)))
        if 0 < j < n and 0 < u < c[j-1]*.6: dd[j] += u
    for i in range(n): ad[i+1] = ad[i]+(w[i] > 0); bk[i+1] = bk[i]+(i > 0 and not .4 <= c[i]/c[i-1] <= 2.5); C[i+1] = C[i]+c[i]; W[i+1] = W[i]+w[i]; V[i+1] = V[i]+dd.get(i, 0); X[i] = (X[i-1] if i else 1)*(1+dd.get(i, 0)/c[i])
    ma = lambda i, k: (C[i+1]-C[i+1-k])/k; tr = lambda i, k: (W[i+1]-W[i+1-k])/k; dt = lambda i, k: V[i+1]-V[i+1-k]
    for e in range(756, n-H):
        if T[e][:7] == T[e+1][:7]: continue
        i = e-1
        if ad[i+1]-ad[i-59] < 45 or bk[e+H+1] != bk[i-749]: continue
        if m == "ID" and st.median(w[i-59:i+1]) < 1e9: continue
        y = c[i-249:i+1]; pk = max(y); x = c[i]; r60 = r[i-59:i+1]; s20, s60, s250 = st.pstdev(r[i-19:i+1]), st.pstdev(r60), st.pstdev(r[i-248:i+1]); d1, d2, d3 = dt(i, 250), dt(i-250, 250), dt(i-500, 250); im = d1/x
        O.append((T[e][:7], (im, x/c[i-20], x/c[i-60], x/c[i-120], c[i-20]/c[i-250], x/pk, x/max(c[i-749:i+1]), x/min(y), y[::-1].index(pk), (d1 > 0)+(d2 > 0)+(d3 > 0)+min(.9, im), s60, s250, s20/s250 if s250 else 0, x/c[i-749], (d1/d2 if d2 else 3 if d1 else 0), sum(q > 0 for q in r60), im/((d1+d2+d3)/3/ma(i, 750)) if d1+d2+d3 else 0, tr(i, 20)/tr(i, 250) if tr(i, 250) else 0, tr(i, 60)/tr(i, 500) if tr(i, 500) else 0, tr(i, 60), x/ma(i, 50), ma(i, 50)/ma(i, 200), a[1]), c[e+H]/c[e]*X[e+H]/X[e]-1))
    return m, O
def putar(a):
    p, ar, benih = a; U.TURUN = ar == "turun"; P = U.muat(p)
    if benih:
        R = random.Random(benih); Y = P["Y"]; N = [None]*len(Y); K = defaultdict(set)
        for m, t, i, j in P["L"]: K[m] |= set(P["KD"][i:j])
        G = {}
        for m in sorted(K): a1 = sorted(K[m]); a2 = a1[:]; R.shuffle(a2); G[m] = dict(zip(a1, a2))
        for m, t, i, j in P["L"]:
            h = {P["KD"][q]: Y[q] for q in range(i, j)}; sisa = [h[k] for k in h if k not in {G[m][x] for x in h}]; R.shuffle(sisa)
            for q in range(i, j): g = G[m][P["KD"][q]]; N[q] = h[g] if g in h else sisa.pop()
        P["Y"] = N
    nA, nH, nL, K = U.cari(P); return benih, nA, nH, nL, [(k, r, U.rinci(P, U.topeng(P, k), U.UJ)) for k, r, _ in K]
if __name__ == "__main__":
    md, p, *a = sys.argv[1:]
    if md == "panel":
        jn, dv, *a = a
        def div(k):
            for d in dv.split(","):
                q = os.path.join(d, ("s_" if jn == "luar" else "")+k+".json")
                if os.path.exists(q): return json.load(open(q)) or []
            return []
        if jn == "luar": A = [(jn, os.path.basename(q)[2:-5], x, "") for x in a for q in glob.glob(os.path.join(x, "s_*.json")) if not os.path.basename(q).startswith("s__")]
        elif jn == "indo": A = [(jn, k, a[0], a[1]) for k in sorted({os.path.basename(q)[:-5] for q in glob.glob(os.path.join(a[1], "*.json"))} | {os.path.basename(q)[:-10] for q in glob.glob(os.path.join(a[0], "*_15th.json")) if "IHSG" not in q})]
        else: A = [(jn, os.path.basename(q)[:-4], a[0], "") for q in sorted(glob.glob(os.path.join(a[0], "*.csv")))]
        G = defaultdict(list)
        with Pool(3) as q: [G[m].append(O) for m, O in q.imap(saham, [(x, div(x[1])) for x in A], 8) if O]
        P = U.susun(G); pickle.dump(P, open(p, "wb")); print("panel", P["n"], "baris", len(P["L"]), "bursa-bulan", {m: sum(x[0] == m for x in P["L"]) for m in G})
    elif md == "cari":
        with Pool(3) as q: R = q.map(putar, [(p, a[1], b) for b in range(6)], 1)
        _, nA, nH, nL, K = R[0]; print(a[1].upper(), "aturan", nA, "| kocokan lolos pencari", [x[3] for x in R[1:]], "lolos penguji", [sum(U.lolos(z[2]) for z in x[4]) for x in R[1:]]); ok = [z for z in K if U.lolos(z[2])]; print("NYATA lolos pencari", nL, "daftar pendek", len(K), "lolos penguji", len(ok))
        for k, r, u in K: print(("LOLOS " if U.lolos(u) else "      ")+" + ".join(U.nama(q) for q in k)); print("   cari", U.tulis(r)); print("   uji ", U.tulis(u) if u else "kurang data")
        json.dump([k for k, r, u in sorted(ok, key=lambda z: -z[2]["t"])[:3]], open(a[0], "w"))
    else:
        U.TURUN = a[1] == "turun"; P = U.muat(p)
        for k in json.load(open(a[0])): x = U.topeng(P, k); print(" + ".join(U.nama(q) for q in k)); r = U.rinci(P, x, ("ID",)); print("  ", U.tulis(r) if r else f"kurang data ({x.bit_count()} kejadian)")
