# cache/<tgl> -> berkas biner untuk niche.cs. python alat_uji/niche_data.py cache/<tgl> <keluar.bin>
import array, bisect, csv, glob, json, os, struct, sys
from multiprocessing import Pool
AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BATAS = "2026-12-21"
SERI = ["POLA_spx", "POLA_vix", "POLA_dxy", "POLA_eido", "POLA_hsi", "POLA_batubara", "MAKRO_emas", "MAKRO_minyak", "MAKRO_tembaga", "MAKRO_usd", "MAKRO_ust", "MAKRO_kedelai"]
hari = lambda t: int(t[:4])*10000+int(t[5:7])*100+int(t[8:10])
def satu(p):
    try: b = [x for x in json.load(open(p)) if x.get("c") and x.get("h") and x.get("l") and x.get("o") and "2013-06" <= x["t"] <= BATAS]
    except Exception: return None
    if len(b) < 300: return None
    nl = sorted((x.get("v") or 0)*x["c"] for x in b)
    if nl[int(len(nl)*.8)] < 5e8: return None            # tidak pernah likuid
    dv = []
    q = p.replace("_15th.json", "_div.json")
    if os.path.exists(q): dv = [(hari(t), float(v)) for t, v in json.load(open(q)) if v]
    return os.path.basename(p)[:-10], [hari(x["t"]) for x in b], [(x["o"], x["h"], x["l"], x["c"], x.get("v") or 0) for x in b], dv
if __name__ == "__main__":
    C, K = sys.argv[1:3]; sek = {r["kode"]: r["sektor"] or "?" for r in csv.DictReader(open(os.path.join(AKAR, "daftar_emiten.csv"), encoding="utf-8"))}
    with Pool(3) as pl: X = sorted(r for r in pl.map(satu, [f for f in glob.glob(os.path.join(C, "*_15th.json")) if "IHSG" not in f], chunksize=12) if r)
    S = sorted({sek.get(x[0], "?") for x in X}); s = lambda t: struct.pack("<i", len(t.encode()))+t.encode()
    with open(K, "wb") as f:
        ih = [(hari(x["t"]), x["c"]) for x in json.load(open(os.path.join(C, "IHSG_15th.json"))) if x.get("c") and x["t"] <= BATAS]
        seri = [("IHSG", ih)]+[(n, [(hari(x[0]), x[1]) for x in json.load(open(os.path.join(C, n+".json"))) if x[1] and x[0] <= BATAS]) for n in SERI]
        f.write(struct.pack("<i", len(seri)))
        for n, d in seri: f.write(s(n)+struct.pack("<i", len(d))); array.array("i", [x[0] for x in d]).tofile(f); array.array("d", [x[1] for x in d]).tofile(f)
        f.write(struct.pack("<i", len(S))); [f.write(s(x)) for x in S]; f.write(struct.pack("<i", len(X)))
        for k, T, B, dv in X:
            f.write(s(k)+struct.pack("<iii", S.index(sek.get(k, "?")), len(T), len(dv))); array.array("i", T).tofile(f); array.array("d", [v for r in B for v in r]).tofile(f)
            array.array("i", [d[0] for d in dv]).tofile(f); array.array("d", [d[1] for d in dv]).tofile(f)
    print(len(X), "saham", len(S), "sektor", os.path.getsize(K)//1024, "KB", [(n, len(d), d[-1][0]) for n, d in seri][:5])
