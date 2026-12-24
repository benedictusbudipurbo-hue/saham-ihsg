"""Pencegah halaman mundur (24 Des 2026). Lewat tengah malam Yahoo kadang menghilangkan bar hari bursa terakhir; jadwal GitHub yang terlambat
(00:22 dan 01:55) lalu menimpa situs dengan harga sehari lebih lama. Bila data yang baru diunduh LEBIH LAMA daripada arsip penutupan final,
tulis segar=tidak ke GITHUB_OUTPUT: langkah berikutnya di harian.yml dilewati dan situs yang sudah benar dibiarkan.
"""
import collections, glob, json, os
FOLDER = os.path.dirname(os.path.abspath(__file__))


def tanggal_data():
    n = collections.Counter()
    for p in glob.glob(os.path.join(sorted(glob.glob(os.path.join(FOLDER, "cache", "20*")))[-1], "*_15th.json")):
        try:
            n[max(x["t"] for x in json.load(open(p)) if x.get("c"))] += 1
        except Exception:
            pass
    return max(n, key=n.get) if n else ""          # tanggal terbanyak: beberapa saham memang tidak diperdagangkan


def tanggal_final():
    for p in sorted(glob.glob(os.path.join(FOLDER, "arsip_penutupan", "20*.json")), reverse=True):
        if json.load(open(p, encoding="utf-8")).get("final"):
            return os.path.basename(p)[:10]
    return ""


if __name__ == "__main__":
    a, b = tanggal_data(), tanggal_final(); segar = "ya" if a >= b else "tidak"
    print(f"Data unduhan {a}, penutupan final di arsip {b} -> segar={segar}")
    if segar == "tidak":
        print("::warning::Yahoo memberi data lebih lama daripada arsip; situs tidak ditimpa.")
    if os.environ.get("GITHUB_OUTPUT"):
        open(os.environ["GITHUB_OUTPUT"], "a").write(f"segar={segar}\n")
