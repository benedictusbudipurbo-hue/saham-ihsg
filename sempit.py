"""Daftar harian "menyempit di dekat puncak, lalu tembus" dan rapor otomatisnya (PEMBANDING putaran 98, PROTOKOL_sempitpuncak.txt, V2 dikunci 27 Des 2026).
Dipanggil di akhir puncak3.py; mesinnya sama. Awan menambah baris ke arsip_puncak3/sempit.csv sebelum hasilnya diketahui; di laptop hanya membaca. Bukan daftar beli."""
import math, os, statistics as st
from itertools import accumulate
import puncak3 as P
from skor_baru import muat
ARSIP = os.path.join(P.FOLDER, "arsip_puncak3", "sempit.csv"); MULAI, HARI = "2026-12-28", P.HARI
BATAS = ((10, -3.1), (20, -1.1), (40, 0.2))
pk, rb, tg = P.pk, P.rb, P.tg


def satu(a):
    """bentuk keluaran sama dengan puncak3.satu"""
    k, berkas, minta, lihat = a
    b = muat(berkas); m = len(b)
    if m < 320:
        return k, [], {}, None
    r = [0.0]
    for x, y in zip(b, b[1:]):
        z = y["c"] / x["c"]; r.append(math.log(z) if .6 < z < 1.6 else 0.0)
    L = list(accumulate(r)); H = [math.exp(x) for x in L]; g = [0.0] + [y / x - 1 for x, y in zip(H, H[1:])]; v = [x.get("v") or 0 for x in b]; ix = {x["t"]: i for i, x in enumerate(b)}

    def layak(i):
        return i >= 250 and v[i] > 0 and sum(1 for x in v[i - 59:i + 1] if x) >= 45 and st.median(v[j] * b[j]["c"] for j in range(i - 59, i + 1)) >= 1e9

    def sempit(i):
        w = H[i - 20:i]; s = st.pstdev(g[i - 20:i]); vr = sum(v[i - 50:i]) / 50
        return max(w) / min(w) <= 1.1 and 0 < s <= .7 * st.pstdev(g[i - 120:i]) and v[i] >= 1.5 * vr
    K = []; puncak = catat = -999
    for i in range(max(255, m - lihat - 300), m):
        if L[i] > max(L[i - 249:i]) + 1e-9:   # 1e-9: harga yang sama persis bukan puncak baru (galat pembulatan)
            lama, puncak = puncak, i
            if i - lama > 10 and i - catat > 20 and layak(i) and sempit(i):
                catat = i
                if i >= m - lihat:
                    K.append((b[i]["t"], b[i]["c"], m - 1 - i))
    N = {}
    for t in minta:
        i = ix.get(t)
        if i is not None:
            N[t] = (layak(i), m - 1 - i, math.exp(L[-1] - L[i + 1]) - 1 if i + 1 < m else None, math.exp(L[i + 1 + HARI] - L[i + 1]) - 1 if i + 1 + HARI < m else None)
    return k, K, N, b[-1]["t"]


def hitung(**kw):
    return P.hitung(**{"arsip": ARSIP, "mulai": MULAI, "satu": satu, **kw})


def halaman(D):
    return P.halaman(D, dict(judul="Menyempit di dekat puncak, lalu tembus", kait="sempitpuncak", batas=BATAS, mulai=MULAI, perlu="Kejadiannya jarang, sekitar 15 kali setahun. Perlu beberapa tahun untuk mulai yakin.", cara=(
        '<div class="kotak"><h3>Cara membacanya</h3><p>Saham masuk daftar bila 20 hari sebelumnya bergerak sempit (selisih tertinggi dan terendah paling banyak 10%) dan tenang, lalu ditutup di harga tertinggi setahun dengan volume 1,5 kali biasa atau lebih. Hanya saham dengan transaksi biasanya Rp1 miliar sehari ke atas.</p>'
        '<p><b>Dalam uji Indonesia 2002–2026,</b> 63 dari 100 kejadian mengalahkan saham tengah dan 59 dari 100 untung dalam 20 hari. Rata-ratanya unggul sekitar 4% per kejadian dari saham biasa, sebelum biaya.</p>'
        '<p><b>Harapan yang wajar jauh lebih kecil:</b> sekitar 0,9% sebelum biaya, jadi kira-kira habis oleh biaya. Di sepuluh bursa luar pola ini tidak lolos, dan di saham ramai (Rp10 miliar sehari atau lebih) hasilnya lemah. <a href="pembanding.html#sempitpuncak">Hasil ujinya</a></p>'
        '<p><b>Mengapa dicatat tiap hari:</b> saham dicatat sebelum hasilnya diketahui, dan catatan yang jelek tidak bisa dihapus. Kejadian baru inilah yang menilai polanya.</p>'
        '<p class="redup">Alat belajar, bukan nasihat investasi. Program ini bukan penasihat berlisensi. Harga dari Yahoo, tanpa dividen dan biaya.</p></div>')))


def main():
    import ringkasan as RK
    D = hitung(); open(os.path.join(P.HASIL, "sempit.html"), "w", encoding="utf-8").write(RK.halaman("Menyempit di dekat puncak, lalu tembus", halaman(D)))
    print(f"Menyempit di puncak: data {D['akhir']}, {len(D['catatan'])} catatan ({D['baru']} baru), {len(D['kejadian'])} kejadian 45 hari terakhir")


if __name__ == "__main__":
    main()
