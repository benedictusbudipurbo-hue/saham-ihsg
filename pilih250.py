"""Catatan nyata calon "naik setahun terbesar di dalam daftar dekat puncak" (putaran 49, PROTOKOL_pilihdaftar.txt, dikunci 25 Des 2026).
pilih() dipanggil skor_baru.py saat menulis arsip harian di awan; kotak() dipanggil pembanding.py. JANGAN ubah definisi atau BATAS. Bukan saran."""
import glob, math, os
import penilai
FOLDER = os.path.dirname(os.path.abspath(__file__))
BATAS = ((3, -8.7), (6, -12.2), (12, -16.8), (24, -25.8))


def pilih(daftar, akhir, cache=None):
    """-> separuh daftar (dibulatkan ke atas) dengan kenaikan 250 hari bursa terbesar pada tanggal akhir"""
    from skor_baru import muat
    n = []
    for k in daftar:
        b = [x for x in muat([p for d in cache or sorted(glob.glob(os.path.join(FOLDER, "cache", "20*")))[-2:] for p in [os.path.join(d, k + "_15th.json")] if os.path.exists(p)]) if x["t"] <= akhir]
        if len(b) > 250:
            n.append((-sum(math.log(y["c"] / x["c"]) for x, y in zip(b[-251:], b[-250:]) if .6 < y["c"] / x["c"] < 1.6), k))
    return [k for _, k in sorted(n)[:(len(n) + 1) // 2]]


def turun(r):
    v = p = 1.0; d = 0.0
    for x in r:
        v *= x; p = max(p, v); d = min(d, v / p - 1)
    return 100 * d


def kotak(N=None):
    pk = penilai._pk; N = N or penilai.nilai(kunci="puncak250", dasar="puncak"); o = N["bulan"]; R = penilai.putusan(o, BATAS); gg = next((r for r in R if r[3] == "GUGUR"), None); x = 100 * (math.exp(sum(y["g"] for y in o)) - 1)
    if gg:
        s = f'<b>GAGAL</b> pada pemeriksaan {gg[0]} bulan: {pk(gg[2])} dibanding seluruh daftar, melewati batas {pk(gg[1])}. Jangan dipakai lagi.'
    elif o:
        s = f'sesudah {len(o)} bulan penuh, {pk(x)} dibanding seluruh daftar "dekat puncak".'
    else:
        s = 'belum ada bulan yang genap. Pencatatan mulai Januari 2027, pemeriksaan pertama sesudah 3 bulan penuh.'
    h = f'<h3>Rapor nyata, dihitung sendiri tiap hari</h3><p>Status: {s}</p>'
    if N["jalan"] is not None:
        h += f'<p>Bulan berjalan, belum dinilai: {pk(100 * (math.exp(N["jalan"]) - 1))}.</p>'
    if o:
        h += f'<p>Penurunan terdalam sejauh ini (harga akhir bulan): {pk(turun(y["a"] for y in o))} untuk pilihan ini, {pk(turun(y["b"] for y in o))} untuk seluruh daftar.</p>'
    h += '<div class="gulir"><table class="at"><tr><th class=ki>Pemeriksaan</th><th>Batas gagal</th><th>Hasil nyata</th><th>Putusan</th></tr>' + "".join(
        f'<tr><td class="ki">{a} bulan</td><td data-l="Batas gagal">{pk(b)}</td><td data-l="Hasil nyata">{"belum" if c is None else pk(c)}</td><td data-l="Putusan">{ {"belum": "menunggu", "GUGUR": "GAGAL"}.get(d, d)}</td></tr>' for a, b, c, d in R) + '</table></div>'
    return h + ('<p><b>Rapor ini rem darurat, bukan alat bukti.</b> Keunggulan yang wajar terlalu kecil dibanding goyangannya: untuk membuktikannya perlu sekitar 38 tahun. Aturan yang benar pun salah dinyatakan gagal pada 11 dari 100 kejadian dalam 24 bulan, dan yang tidak punya keunggulan hanya tertangkap 16 dari 100.</p>'
                '<p class="redup">Yang dicatat: separuh daftar dengan kenaikan setahun terbesar, dikunci pada hari bursa pertama tiap bulan dan dibeli di penutupan hari berikutnya. Sebelum biaya.</p>')
