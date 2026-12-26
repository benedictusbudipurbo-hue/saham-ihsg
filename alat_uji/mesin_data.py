# menulis data untuk mesin.cs: python mesin_data.py <keluar.tsv> luar <negara4> <merata> | indo <cache> <lama> | bei <harga>
import glob, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uji_modalpemegang import baca, AKHIR
def satu(a):
    m, b = baca(a); ak = AKHIR.get(m, "9"); b = [q for q in b if q[0] <= ak]
    return "" if len(b) < 330 else f"#{a[1]}\t{m}\t{len(b)}\n" + "".join(f"{q[0].replace('-', '')}\t{q[1]:.7g}\t{q[2]:.7g}\n" for q in b)
if __name__ == "__main__":
    kl, md, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    if md == "luar": A = [(md, os.path.basename(p)[2:-5], s, "") for s in args for p in glob.glob(os.path.join(s, "s_*.json")) if not os.path.basename(p).startswith("s__")]
    elif md == "indo": A = [(md, k, args[0], args[1]) for k in sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(args[1], "*.json"))} | {os.path.basename(p)[:-10] for p in glob.glob(os.path.join(args[0], "*_15th.json")) if "IHSG" not in p})]
    else: A = [(md, os.path.basename(p)[:-4], args[0], "") for p in glob.glob(os.path.join(args[0], "*.csv"))]
    with Pool(3) as p, open(kl, "w", newline="\n") as f:
        for s in p.imap_unordered(satu, A, chunksize=8): f.write(s)
