"""POLA YANG MASIH BERTAHAN (pengguna 26 Des 2026: "Ya, buatkan" atas usul satu halaman ringkas). Menulis hasil/yang_bertahan.html.
Dipanggil di akhir pembanding.py. Angka TETAP, disalin dari rapor pola (tautan di tiap kotak = sumbernya). Status dicek hidup: bila rapor nyata memutuskan GUGUR,
kotaknya pindah ke bagian gugur dengan sendirinya. Bila putaran baru mengubah status atau angka, UBAH JUGA di sini.
Alat belajar, bukan nasihat investasi."""
import os, re
F = os.path.dirname(os.path.abspath(__file__)); H = os.path.join(F, "hasil")
W = {"terbukti": "#3fb950", "calon kuat": "#58a6ff", "calon": "#d29922", "pembanding": "#8b949e"}
# (kunci hidup, nama, status, jangkar rapor, hasil uji, harapan wajar / pembanding biasa, gunanya, batasnya)
ISI = [
 ("Memperkirakan besarnya gerak", "Paling akurat, tetapi tidak memberi tahu arahnya.", [
  ("", "Batas gerak harga besok", "terbukti", "", "Harga besok tetap di dalam batas pada 90 dari 100 hari, tiap tahun 2022–2026.", "Sasarannya memang 90, jadi tidak ada selisih yang perlu dipotong.", "Mengetahui gerak yang masih biasa. Batasnya tertulis di tiap kartu saham.", "Bukan ramalan arah. Pada tahun pasar jatuh, batas bawah IHSG untuk 5 hari lebih sering tertembus."),
  ("", "Saham tenang", "terbukti", "", "Besok tidak bergerak sampai 3% ke atas atau ke bawah: 95–96 dari 100.", "Saham biasa 48–55 dari 100.", "Mencari saham yang geraknya kecil besok.", "Hanya untuk satu hari. Tenang bukan berarti aman atau untung."),
  ("", "Radar gerak besar", "terbukti", "", "Besok sempat bergerak 5% atau lebih: 90–94 dari 100.", "Saham biasa 22–28 dari 100.", "Tahu saham mana yang besok akan liar.", "Bisa naik, bisa turun, hampir sama seringnya.")]),
 ("Mengurangi kemungkinan rugi besar", "Gunanya memilih yang lebih jarang jatuh dalam, bukan mencari untung terbesar.", [
  ("", "Bendera merah", "terbukti", "merah", "Sempat jatuh separuh dalam setahun: tanpa bendera 5 dari 100, dengan 3 bendera atau lebih 38 dari 100 (BEI 2020–2026).", "Saat pasar sudah jatuh dalam seperti Desember 2026, bedanya mengecil: 1–14 lawan 8–24 dari 100.", "Mengenali saham yang berisiko tinggi sebelum membeli.", "Ini risiko, bukan arah. Tanpa bendera pun 63% saham jatuh separuh sesudah 2008, dan 43% sesudah 2019."),
  ("", "Dividen dan tenang, dipegang 3 tahun", "calon kuat", "ciri3", "Rugi separuh atau lebih: 9 dari 100. Tanpa kedua ciri itu: 33 dari 100.", "Rata-rata hasilnya tidak jauh berbeda: +40% lawan +33% dalam 3 tahun.", "Pegangan panjang yang lebih jarang rugi besar.", "45 dari 100 tetap rugi, dan hanya 37–39 dari 100 yang mengalahkan IHSG."),
  ("bintang", "Menghitung tanda baik", "calon kuat", "bintang", "Untung dalam 120 hari: tanpa tanda 31 dari 100, dengan 4 tanda 54 dari 100 (BEI 2021–2026).", "Rata-rata untungnya tidak lebih besar daripada saham yang dekat puncak saja. Sebagai portofolio belum terbukti mengalahkan pasar.", "Memperbesar kemungkinan untung per saham.", "46 dari 100 tetap rugi. Pada 2025 kelompok ini tertinggal 21%. Di pasar yang sudah jatuh parah, keunggulan atas pasar hilang di luar negeri."),
  ("", "Transaksi mengering", "calon", "kering", "Kurang 2,9% dari pasar dalam 60 hari.", "@kurang 1–1,5%.", "Bila dua saham sama menariknya, yang mengering sedikit kurang baik.", "Bukan alasan menjual. 39–41 dari 100 tetap mengalahkan pasar, saham lain 40–43."),
  ("", "Tender wajib sebagai jaminan harga bawah", "calon", "tenderwajib", "Dibeli di harga tender atau lebih murah: 19 dari 21 kejadian untung atau impas, terburuk −0,4%, sesudah ongkos.", "@+0,6% untuk uang yang tertahan sekitar enam minggu, kira-kira setara deposito.", "Ruginya terbatas selama masa penawaran, karena saham bisa ditenderkan.", "Hanya untuk tender yang membeli semua saham publik, bukan yang jumlahnya dibatasi. Pada separuh kejadian harga tender di bawah pasar, jadi tidak ada jaminannya. Aturannya dirumuskan sesudah melihat data dan kejadiannya masih sedikit."),]),
 ("Calon pola naik", "Belum ada yang terbukti menghasilkan untung sesudah biaya. Semuanya masih ditunggu catatan nyatanya.", [
  ("", "Memesan di harga perdana (e-IPO), pesanan kecil", "calon", "perdana", "84 dari 100 IPO bisa dijual di atas harga perdana pada hari pertama, untung di 7 dari 7 tahun (319 IPO, 2020–2026).", "@sekitar Rp5–20 ribu per IPO dengan pesanan 1–5 lot, bila dijual begitu harganya mulai bergerak. Dengan pesanan sekecil itu, <a href=pembanding.html#satulot>7 dari 7 tahun di atas simpanan</a>.", "Peluang kecil yang tidak bergantung pada membaca grafik.", "Tidak bisa diperbesar: IPO yang ramai hanya memberi beberapa lot, sedangkan pesanan besar malah rugi di IPO yang sepi. Tahun 2026 hanya ada 9 IPO."),
  ("puncak", "Dekat puncak setahun", "pembanding", "wajar", "+0,91 sampai +0,93% per bulan di atas saham lain (Indonesia 2004–2026), +1,67 sampai +1,72% di BEI 2021–2026.", "@+0,59% per bulan sebelum biaya, sekitar +0,1% sesudahnya.", "Pola naik dengan bukti paling banyak. Dipakai di Kerja bulanan.", "Pernah turun 53%. Unggulnya terutama di saham kecil yang lebih sulit dijual. Di bursa luar, kelebihannya sebagian besar di bulan pertama dan habis sesudah sekitar 4 bulan, jadi bukan alasan memegang lama."),
  ("puncak250", "Naik setahun terbesar di antara yang dekat puncak", "calon", "pilih250", "+22,1% per tahun, lawan +13,5% bila memilih acak dari daftar yang sama.", "@+0,3% per bulan di atas pilihan acak.", "Cara memilih bila daftarnya terlalu panjang.", "Modal pernah turun 65%."),
  ("", "Skor 13 ciri saat pasar biasa", "calon kuat", "portofolio", "+92% pada 2019–2026, IHSG −16%.", "Belum meyakinkan secara statistik (t 1,5, syaratnya 2). Dengan biaya nyata BEI 2021–2026 hasilnya tinggal separuh.", "Menyusun daftar banyak saham sekaligus.", "Sangat bergantung tanggal transaksi: +21% sampai +171%. Satu saham saja lebih sering rugi."),
  ("", "Tertinggi 3 tahun yang baru", "calon", "wajar3", "+3 sampai +4% di atas saham lain dalam 20 hari, sebelum biaya.", "@sekitar +2% sebelum biaya, +0,6% sesudahnya (kisaran −0,2 sampai +1,5%).", "Kejadian yang dicatat dan dinilai tiap hari.", "Hanya 48 dari 100 yang naik. Bila diikuti terus, harapan wajarnya kalah dari deposito."),
  ("", "Lima hari bursa terakhir Desember", "calon", "musim", "IHSG naik pada 33 dari 36 tahun (92%).", "@72–81%, menurut 35 bursa dan indeks luar negeri. Kelebihannya sekitar 0,9%, hampir sama dengan biaya.", "Memahami musimnya, bukan alasan membeli.", "Hanya untuk indeks. Saham satuan naik cuma pada 49 dari 100.")]),
 ("Harga cenderung melemah", "Berguna untuk tidak mengejar dan sebagai keterangan saat mau keluar. Di BEI tidak ada jual kosong untuk pola ini.", [
  ("", "Sesudah lonjakan (naik 7% atau lebih, volume 5 kali)", "terbukti", "arah", "Sempat 2% lebih murah daripada harga buka besoknya dalam 10 hari: 94 dari 100, hari biasa 79.", "Ukuran yang adil adalah turun 2% lebih dulu: 71 dari 100, hari biasa 55.", "Jangan mengejar di harga buka sesudah lonjakan.", "82 dari 100 juga sempat 2% lebih mahal. Menjual untuk membeli lagi lebih murah tidak terbukti untung."),
  ("", "Terkunci ARA atau ARB", "terbukti", "dibuka", "Besok sempat bergerak 2% searah: ARA 95 dari 100, ARB 94 dari 100.", "Dihitung dari harga buka besok, arahnya sudah habis.", "Tahu bahwa harga besok biasanya dibuka searah.", "Tidak bisa diambil: saat terkunci, sulit mendapat barang atau pembeli."),
  ("", "Tertinggal jauh saat pasar naik", "calon", "pencari", "Kurang 3,8% dari saham lain dalam 60 hari (Indonesia 2004–2026), kalah pada 64 dari 100. BEI 2021–2026: kurang 3,9%.", "@kurang sekitar 1,4% dan kalah pada 59 dari 100, menurut uji ulang di 8 bursa baru.", "Saat pasar naik, jangan membeli saham hanya karena belum ikut naik.", "Hilang saat pasar turun. 36 dari 100 tetap mengalahkan saham lain, jadi bukan alasan menjual."),
  ("", "Sesudah tanggal ex rights issue", "calon", "rights", "79 dari 100 kalah dari IHSG dalam 5 hari, nilai tengah −8,1%.", "Tanggal acak 55 dari 100.", "Tahu tekanan jual yang sering datang sesudah tanggal ex.", "Hanya 62 kejadian. Nilai haknya tidak ikut dihitung."),
  ("", "Induk sesudah anak usahanya masuk bursa", "calon", "ipo", "76 dari 100 kalah dari IHSG dalam 5 hari, nilai tengah −5,7%.", "Hari biasa 54 dari 100.", "Tahu bahwa kabar yang sudah jadi kenyataan sering diikuti pelemahan.", "Hanya 34 kejadian. Kenaikan masa rumor tampak lebih mudah daripada kenyataannya."),
  ("", "Dikeluarkan dari indeks MSCI atau FTSE", "calon", "indeks", "84 dari 100 kalah dari IHSG sejak diumumkan sampai berlaku, nilai tengah −9,3%.", "Saham biasa 60 dari 100.", "Memahami tekanan jual dana yang meniru indeks. Sesudah berlaku sering memantul.", "Hanya 7 tanggal, semuanya 2025–2026.")]),
 ("Menghemat saat sudah memutuskan", "Bukan sinyal beli atau jual. Hanya memilih jam dan hari.", [
  ("", "Jam beli dan jual saham yang kemarin naik 5–20%", "terbukti", "jam", "Beli menjelang tutup lebih murah pada 59 dari 100. Harga rata-rata hari itu lebih baik daripada harga tutup bagi penjual pada 63 dari 100.", "Hematnya kecil: pembeli 0,3%, penjual 0,6%.", "Memilih jam bila memang sudah mau membeli atau menjual. <a href=pembanding.html#sabar>Menawar rendah berhari-hari</a> juga tidak menolong: 0,42% lebih rugi per bolak-balik.", "Tidak menutup biaya beli dan jual."),
  ("", "Menjual sesudah dividen didapat", "pembanding", "dividen", "Di hari ex harga turun hanya sekitar 81% dari dividennya.", "Sesudah biaya, berburu dividen hasilnya nol atau rugi.", "Yang sudah mau menjual menunggu sampai hari ex.", "Menang pada 62 dari 100, bukan selalu.")])]


def gugur(cache):
    """-> himpunan kunci yang sudah digugurkan rapor nyata"""
    g = set()
    try:
        import penilai as P, pilih250 as Q, bintang as B
        if "GUGUR" in P.kalimat(): g.add("puncak")
        if any(r[3] == "GUGUR" for r in P.putusan(P.nilai(kunci="puncak250", dasar="puncak")["bulan"], Q.BATAS)): g.add("puncak250")
        if "GUGUR" in B.kalimat(cache): g.add("bintang")
    except Exception as x:
        print("Status hidup gagal:", x); return None
    return g


def kotak(p, jatuh=False):
    k, nm, st, a, uji, wajar, guna, batas = p
    return (f'<div class="pl"><h4>{nm} <span class="st" style="color:{"#f85149" if jatuh else W[st]}">{"gugur di catatan nyata" if jatuh else st}</span></h4><dl><dt>Hasil uji</dt><dd>{uji}</dd><dt>{"Harapan wajar" if wajar[0] == "@" else "Bandingkan"}</dt><dd>{wajar.lstrip("@")[0].upper() + wajar.lstrip("@")[1:]}</dd>'
            f'<dt>Gunanya</dt><dd>{guna}</dd><dt>Batasnya</dt><dd>{batas}</dd></dl><a href="pembanding.html{"#" + a if a else ""}">Lihat buktinya</a></div>')


def main(cache):
    import ringkasan as RK
    g = gugur(cache); G = g or set(); semua = [p for _, _, L in ISI for p in L]; hidup = [p for p in semua if p[0] not in G]; mati = [p for p in semua if p[0] and p[0] in G]
    n = lambda s: sum(p[2] == s for p in hidup)
    o = ["""<style>.st{font-size:12px;border:1px solid currentColor;border-radius:10px;padding:1px 8px;margin-left:6px;white-space:nowrap;font-weight:400}.pl{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:12px 16px;margin:10px 0}.pl h4{margin:0 0 8px;font-size:16px}
.pl dl{display:grid;grid-template-columns:120px 1fr;gap:4px 12px;margin:0 0 8px;font-size:14px}.pl dt{color:#8b949e}.pl dd{margin:0}.redup{color:#8b949e}.lp{display:inline-block;border:1px solid #30363d;border-radius:14px;padding:7px 12px;margin:3px 0;font-size:13px}.kotak{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px 16px;margin:14px 0}h3{margin:26px 0 4px;font-size:19px}
@media(max-width:640px){.pl dl{display:block}.pl dt{font-size:12px;margin-top:6px}}</style><nav><a href="index.html">&#8962; beranda</a> · <a href="pembanding.html">semua pola dan buktinya</a></nav>
<h2 style="font-size:24px;margin:8px 0">Pola yang masih bertahan</h2>""",
         f'<p>{len(hidup)} pola yang tersisa dari puluhan yang diuji: {n("terbukti")} terbukti, {n("calon kuat")} calon kuat, {n("calon")} calon, dan {n("pembanding")} pembanding yang tetap dicatat.</p>'
         '<div class="kotak"><b>Intinya</b><ul><li>Yang paling bisa diramal adalah <b>besarnya gerak dan risikonya</b>, bukan arahnya.</li><li>Belum ada pola naik yang terbukti untung sesudah biaya.</li><li>Pakailah <b>harapan wajar</b>, bukan hasil uji. Hasil uji hampir selalu terlalu bagus.</li></ul>'
         '<p class="redup"><b>Terbukti</b>: hasilnya sama di beberapa masa. <b>Calon kuat</b> dan <b>calon</b>: lolos sebagian besar uji, tetapi belum cukup bukti atau kejadian. <b>Pembanding</b>: menarik, tetapi pernah gagal di salah satu uji.</p></div>']
    o.append('<p>' + " ".join(f'<a class="lp" href="#b{i}">{j}</a>' for i, (j, _, L) in enumerate(ISI) if any(p[0] not in G for p in L)) + '</p>')
    if g is None: o.append('<p class="redup">Status terbaru dari catatan nyata gagal dibaca hari ini.</p>')
    for i, (j, k, L) in enumerate(ISI):
        L = [p for p in L if p[0] not in G]
        if L: o.append(f'<h3 id="b{i}">{j}</h3><p class="redup">{k}</p>' + "".join(map(kotak, L)))
    if mati: o.append('<h3>Gugur di catatan nyata</h3><p class="redup">Pernah bertahan di uji, tetapi melewati batas gugurnya. Jangan dipakai.</p>' + "".join(kotak(p, True) for p in mati))
    o.append('<div class="kotak"><b>Yang sudah gugur atau setara tebakan</b><p>Antara lain menunggu harga turun dulu, saham terpuruk yang mulai bangkit, bulan baik tiap saham, support dan resistance yang sering diuji, Elliott, dan Fibonacci. Rinciannya di <a href="pembanding.html">rapor semua pola</a>.</p></div>'
             '<p class="redup">Angka dari data Yahoo dan BEI. Hasil masa lalu tidak menjamin masa depan. Alat belajar, bukan nasihat investasi; program ini bukan penasihat berlisensi.</p>')
    s = open(os.path.join(H, "pembanding.html"), encoding="utf-8").read(); kurang = [p[3] for p in semua if p[3] and f'id="{p[3]}"' not in s]
    if kurang: print("PERINGATAN, bukti tidak ditemukan:", kurang)
    open(os.path.join(H, "yang_bertahan.html"), "w", encoding="utf-8").write(RK.halaman("Pola yang masih bertahan", "".join(o)))
    print(f"Pola yang bertahan: {len(hidup)}, gugur {len(mati)}")


if __name__ == "__main__":
    from aturan_hari_ini import cache_terbaru
    main(cache_terbaru())
