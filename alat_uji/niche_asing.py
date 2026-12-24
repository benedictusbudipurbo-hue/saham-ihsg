# ringkasan harian BEI (repositori publik) -> berkas tambahan untuk niche.exe, urutan saham & tanggal sama dengan niche.bin. python niche_asing.py <folder prices> <keluar.bin>
import array, csv, os, struct, sys
D, K = sys.argv[1:3]; n = 0
with open(K, "wb") as f:
    fs = sorted(x for x in os.listdir(D) if x.endswith(".csv")); f.write(struct.pack("<i", len(fs)))
    for x in fs:
        T, V = [], []
        for r in csv.DictReader(open(os.path.join(D, x), encoding="utf-8")):
            try: v = [float(r[k] or 0) for k in ("volume", "value", "frequency", "foreign_buy", "foreign_sell", "bid", "offer", "non_regular_value")]
            except (ValueError, KeyError): continue
            T.append(int(r["date"].replace("-", ""))); V += v
        k = x[:-4].encode(); f.write(struct.pack("<i", len(k))+k+struct.pack("<i", len(T))); array.array("i", T).tofile(f); array.array("d", V).tofile(f); n += len(T)
print(len(fs), "berkas", n, "baris")
