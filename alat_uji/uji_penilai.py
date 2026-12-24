# PROTOKOL_penilai.txt. python uji_penilai.py <cache> <kb.json> <folder arsip tiruan (dibuat)>
import glob, json, math, os, statistics as st, sys
from multiprocessing import Pool
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
import penilai as PN, skor_baru as SB
from uji_irisan import satu
if __name__ == "__main__":
    C, KB, F = sys.argv[1:4]; D = json.load(open(KB)); T = [x["t"] for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; os.makedirs(F, exist_ok=True); j = SB.CIRI.index("dd52")
    M = [T[i] for i in range(270, len(T)) if T[i][:7] != T[i-1][:7] and T[i] >= "2018-12-28"]
    with Pool(3) as pl: R = sorted((x for x in pl.imap_unordered(satu, [(p, T, M, "yahoo") for p in sorted(glob.glob(os.path.join(C, "*_15th.json"))) if "IHSG" not in p], chunksize=15) if x), key=lambda x: x[0])
    for t in M:
        q = [(x[0], x[1][t]) for x in R if t in x[1]]
        if len(q) >= 50: json.dump({"t": t, "label": {k: "---" for k, _ in q}, "puncak": [k for _, k in sorted((-f[j], k) for k, f in q)][:len(q)//5]}, open(os.path.join(F, t+".json"), "w"))
    N = PN.nilai(F, C, "2018-12"); b = {x["t"][:7]: x["g"] for x in N["bulan"]}; u = {x[0]: x[1] for x in D["dd52+|0"] if x[0] >= "2019-01"}; s = sorted(set(b) & set(u))
    print("(1) bulan penilai", len(b), "uji", len(u), "sama", len(s), "| beda terbesar", f"{100*max(abs(b[k]-u[k]) for k in s):.4f}% | jumlah {100*sum(b[k] for k in s):+.2f} vs {100*sum(u[k] for k in s):+.2f}")
    print("   kalimat:", PN.kalimat({"bulan": N["bulan"][:4]})); print("   buatan buruk:", PN.kalimat({"bulan": [{"g": -.05}]*3}))
    for lb, aw in (("seluruh masa", ""), ("sejak 2013", "2013")):
        for nm, kur in (("aturan benar", 0), ("tanpa keunggulan", 1), ("kalah 1%/bulan", 2)):
            K = [0]*5; n = 0
            for g in (0, 5, 10, 15):
                v = [x[1] for x in D[f"dd52+|{g}"] if x[0] >= aw]; m = st.fmean(v) if kur else 0; v = [x-m-(.01 if kur == 2 else 0) for x in v]
                for a in range(len(v)-23):
                    n += 1; w = [100*(math.exp(sum(v[a:a+h]))-1) < b for h, b in PN.BATAS]; K = [x+y for x, y in zip(K, [*w, any(w)])]
            print(f"(2) {lb}, {nm}: gugur pada 3/6/12/24 bulan", "/".join(f"{100*x/n:.0f}" for x in K[:4]), f"| salah satu {100*K[4]/n:.0f}%")
