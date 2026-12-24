"""KERJA BULANAN (pengguna 24 Des 2026: "implementasi dalam saham bei bagaimana caranya?" -> "Ya, buatkan").
hasil/kerja_bulanan.html (kerja_bulanan_isi.html): dari daftar "dekat puncak setahun" yang DIKUNCI pada hari bursa pertama bulan itu, tunjukkan
tahan / jual / beli beserta jumlah lot. Uang, saham dan catatan pengguna HANYA di browser (localStorage saham.bulanan). Tidak ada order sungguhan.
Aturan sama dengan PROTOKOL_modal.txt: tahan selama masih di daftar, jual bila keluar, tempat kosong diisi ACAK, kas dibagi rata ke tempat kosong.
Alat belajar, bukan nasihat investasi."""
import csv, glob, json, os

import penilai
FOLDER = os.path.dirname(os.path.abspath(__file__)); HASIL = os.path.join(FOLDER, "hasil")


def daftar(akhir, arsip=None):
    """-> (tanggal dikunci, [kode], contoh?). Sebelum penilaian nyata mulai (penilai.MULAI) atau bila arsip bulan ini belum ada: daftar terbaru sebagai contoh."""
    for p in sorted(glob.glob(os.path.join(arsip or os.path.join(FOLDER, "arsip_skor"), akhir[:7] + "-*.json"))):
        d = json.load(open(p))
        if akhir[:7] >= penilai.MULAI and d["t"] <= akhir and d.get("puncak"):
            return d["t"], d["puncak"], False
    H = __import__("skor_baru").hitung(); import skor_baru as SB
    return max(H), SB.dekat_puncak(H)[1], True


def main():
    cache = max(glob.glob(os.path.join(FOLDER, "cache", "20*"))); I = [x for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c")]; akhir = I[-1]["t"]
    nama = {r["kode"]: r["nama"] for r in csv.DictReader(open(os.path.join(FOLDER, "daftar_emiten.csv"), encoding="utf-8-sig"))}; s = {}
    for p in glob.glob(os.path.join(cache, "*_15th.json")):
        k = os.path.basename(p)[:-10]; b = [x for x in json.load(open(p)) if x.get("c")] if k != "IHSG" else []
        if b:
            s[k] = [round(b[-1]["c"], 1), 1 if b[-1]["t"] == akhir and (b[-1].get("v") or 0) > 0 else 0, nama.get(k, "").replace(" Tbk.", "").replace(" Tbk", "")]
    t, L, contoh = daftar(akhir)
    try:
        import pasar_tegang as PT
        tg = bool(PT.rinci([x["c"] for x in I], len(I) - 1)[0])
    except Exception as x:
        print("Keadaan pasar gagal:", x); tg = None
    D = {"harga": akhir, "kunci": t, "contoh": contoh, "daftar": [k for k in L if k in s], "s": s, "tegang": tg, "gugur": "GUGUR" in penilai.kalimat()}
    import ringkasan as RK
    isi = open(os.path.join(FOLDER, "kerja_bulanan_isi.html"), encoding="utf-8").read(); assert isi.count("/*DATA*/null") == 1
    open(os.path.join(HASIL, "kerja_bulanan.html"), "w", encoding="utf-8").write(RK.halaman("Kerja bulanan", isi.replace("/*DATA*/null", json.dumps(D, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))))
    print(f"Kerja bulanan: daftar {t} ({'contoh' if contoh else 'dikunci'}), {len(D['daftar'])} saham, harga {akhir}, tegang {tg}")


if __name__ == "__main__":
    main()
