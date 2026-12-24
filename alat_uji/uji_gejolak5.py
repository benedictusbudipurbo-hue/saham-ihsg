# Tabel frekuensi untuk kotak "Naik besar vs turun besar": 5 tingkat gejolak 60 hari (peringkat antar saham likuid tanggal sama), hasil 20 hari bursa.
# python alat_uji/uji_gejolak5.py cache/<tgl> -> gejolak5.json (dibaca naik_turun.py). Semua tanggal berjarak 20 hari bursa sejak 2019, tanpa penyetelan.
import glob, json, os, statistics as st, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_akurasi2 import AKAR, satu, rank
if __name__ == "__main__":
    C = sys.argv[1]; b = [x for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c")]; T = [x["t"] for x in b]; IH = {T[i]: b[i]["c"]/b[i-1]["c"]-1 for i in range(1, len(T))}
    s = {t for t in T[260::5] if t >= "2012"}; per = {}
    with Pool(3) as pl:
        for h in pl.imap_unordered(satu, [(f, s, IH) for f in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in f], chunksize=12):
            for t, k, f, y in h:
                if y[2] is not None: per.setdefault(t, []).append((k, f[6], y[2]))
    out = {"sampai": T[-1]}
    for nm, a, z in (("2019-2026", "2019", "2027"), ("2012-2018", "2012", "2019"), ("3 tahun terakhir", "2024", "2027")):
        ts = [t for t in sorted(per) if a <= t < z and len(per[t]) >= 30][::4]; G = [[] for _ in range(5)]
        for t in ts:
            xs = sorted(per[t]); r = rank([x[1] for x in xs])
            for x, q in zip(xs, r): G[min(4, int((q+.5)*5))].append(x[2])
        out[nm] = {"tanggal": len(ts), "tingkat": [dict(n=len(g), naik=sum(v >= .1 for v in g)/len(g), turun=sum(v <= -.1 for v in g)/len(g), tengah=st.median(g)) for g in G]}
        print(nm, len(ts), *(f"[{100*q['naik']:.0f}/{100*q['turun']:.0f} med {100*q['tengah']:+.1f} n{q['n']}]" for q in out[nm]["tingkat"]))
    json.dump(out, open(os.path.join(AKAR, "gejolak5.json"), "w"), indent=0)
