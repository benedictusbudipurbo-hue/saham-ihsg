"""Beranda hasil/index.html (laptop maupun GitHub Pages), disusun menurut PERTANYAAN pemakai:
"saya baru mulai", "saya investor", "saya trader", "cari satu saham", "seberapa bisa dipercaya".
Juga membuat hasil/petunjuk.html dari petunjuk_isi.html. Alat belajar, bukan nasihat investasi."""
import glob
import json
import os
import re

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")


def terbaru(pola):
    xs = sorted(glob.glob(os.path.join(HASIL, pola)))
    return os.path.basename(xs[-1]) if xs else None


def ada(u):
    return u if u and os.path.exists(os.path.join(HASIL, u.split("#")[0])) else None


def suasana_pasar():
    p = os.path.join(HASIL, "takut_serakah.html")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        s = f.read()
    m = re.search(r'<h3 style="[^"]*color:(#[0-9a-f]+)">(\d+) · ([^<]+)', s)
    t = re.search(r"data (\d\d-\d\d-\d{4})", s)
    return (m.group(2), m.group(3), m.group(1), t.group(1) if t else "") if m else None


GAYA_B = """
a{color:#58a6ff}
.sapa{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:6px 0 14px}
.lencana{border:1px solid #30363d;border-radius:20px;padding:4px 12px;background:#161b22;font-size:14px}
.cari{display:flex;gap:8px;margin:8px 0 18px}.cari input{flex:1;font-size:17px;padding:10px;border-radius:8px;
 border:1px solid #30363d;background:#0d1117;color:#e6edf3;text-transform:uppercase}
.cari button{font-size:16px;padding:10px 16px;border-radius:8px;border:0;background:#238636;color:#fff}
.peran{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}
.peran .kotak{margin:0}.peran h4{font-size:18px;margin:0 0 4px}.peran p{margin:4px 0 8px}
.langkah{list-style:none;padding:0;margin:0;counter-reset:n}
.langkah li{counter-increment:n;margin:8px 0;padding-left:34px;position:relative}
.langkah li:before{content:counter(n);position:absolute;left:0;top:0;width:24px;height:24px;border-radius:12px;
 background:#1f6feb;color:#fff;text-align:center;font-size:14px;line-height:24px}
.langkah a{font-weight:600}.kecil3{color:#8b949e;font-size:13px;display:block}
.istilah dt{font-weight:600;margin-top:6px}.istilah dd{margin:0 0 4px 0;color:#c9d1d9}
.lolos td:first-child{white-space:nowrap}
"""


def main():
    os.makedirs(HASIL, exist_ok=True)
    import ringkasan as RK
    try:
        with open(os.path.join(FOLDER, "petunjuk_isi.html"), encoding="utf-8") as f:
            isi = f.read()
        with open(os.path.join(HASIL, "petunjuk.html"), "w", encoding="utf-8") as f:
            f.write(RK.halaman("Petunjuk cara pakai", isi))
    except Exception as ex:
        print("Petunjuk gagal dibuat:", ex)

    kode = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(HASIL, "emiten", "*.html"))
                  if not p.endswith("index.html"))
    ps = suasana_pasar()
    lencana = []
    if ps:
        lencana.append(f'<a class="lencana" href="takut_serakah.html">Suasana pasar: <b style="color:{ps[2]}">{ps[0]} · {ps[1]}</b></a>')
        if ps[3]:
            lencana.append(f'<span class="lencana">Data {ps[3]} · diperbarui tiap hari bursa ±17:15 WIB</span>')
    lencana.append(f'<span class="lencana">{len(kode)} saham</span>')

    def a(teks, u, ket=""):
        u = ada(u)
        if not u:
            return ""
        return f'<li><a href="{u}">{teks}</a>' + (f'<span class="kecil3">{ket}</span>' if ket else "") + "</li>"

    tutup = ('<div class="kotak"><h4>📋 Hasil penutupan bursa</h4><ul class="akar">'
             + a("Daftar semua saham + filter, per hari bursa", "penutupan.html", "±880 saham: kecenderungan naik/turun/sideways, tembus MA50/MA200, transaksi, volume, tertinggi 52 minggu, sinyal. Hari-hari sebelumnya tetap tersimpan.")
             + "</ul></div>") if ada("penutupan.html") else ""

    pemula = f"""<div class="kotak analisa"><h4>🌱 Baru mulai? Ikuti 4 langkah ini</h4><ol class="langkah">
{a("Baca petunjuk (5 menit)", "petunjuk.html", "Apa isi tiap halaman, arti sinyal, dan cara membaca kartu saham.")}
{a("Daftar aturan hari ini: bisnis kuat, risiko tinggi, dan yang berubah", "aturan.html", "Hanya aturan yang lolos uji, alasan per saham dan kekuatan buktinya. Bukan saran pribadi.")}
{a("Jangka mana yang masuk akal? Paket lengkap 1 hari sampai 12 bulan", "paket.html", "Pilih, masuk dan keluar diuji bersama, sesudah biaya, dibanding IHSG. Baca ini sebelum memakai daftar mana pun.")}
{a("Latihan trading dengan uang pura-pura", "latihan.html", "Dipandu aturan program, lalu dibandingkan dengan portofolio program dan IHSG. Ada juga latihan cepat memakai grafik masa lalu.")}
{a("Kerja bulanan: menjalankan aturan dekat puncak", "kerja_bulanan.html", "Isi modal dan jumlah saham, lalu lihat apa yang ditahan, dijual, dan dibeli beserta jumlah lotnya. Untuk latihan; aturannya belum terbukti.")}
{a("Membaca candlestick, dan apakah polanya terbukti", "candle.html", "18 pola lilin dengan gambar dan hasil uji di BEI. Hammer ternyata terbalik.")}
{a("Skor baru: saham yang cenderung unggul 1 / 5 / 20 hari", "skor_baru.html", "Lebih tepat dari skor teknikal lama (uji 2019–2026: 54–57% dibanding tebakan 47–50%), tetapi keunggulannya di bawah biaya jual-beli.")}
{a("Rapor ramalan: seberapa tepat kemarin, dan per jangka waktu", "rapor.html", "Label tiap sore dicocokkan dengan harga sesudahnya (1 hari, 5 hari, 20 hari, 3 bulan, 12 bulan), selalu dibanding tebakan biasa.")}
{a("Lihat suasana pasar hari ini", "takut_serakah.html", "Pasar sedang takut atau serakah? Dulu, pasar yang takut ekstrem biasanya naik dalam 12 bulan.")}
{a("Lihat saham berpotensi 12 bulan", "potensi.html#h250", "20 saham dengan alasan dan perkiraan harga. Jangka 12 bulan paling teruji.")}
{a("Buka kartu sahamnya", "emiten/index.html", "Ketik kode di kotak cari di atas. Baca Kesimpulan dan kotak Sekilas dulu.")}
</ol><p class="redup">Aturan emas: sebar ke banyak saham, masuk bertahap, dan jangan pakai uang yang dibutuhkan dalam 1–2 tahun.</p></div>"""

    investor = f"""<div class="kotak"><h4>📈 Investor</h4><p class="redup">Simpan 6 bulan sampai bertahun-tahun.</p><ul class="akar">
{a("Daftar aturan hari ini", "aturan.html", "Gabungan terbaik, beli bertahap (fundamental kuat), hindari (fundamental lemah), lonjakan gorengan, dan perubahan sejak kemarin.")}
{a("Saham berpotensi 6 dan 12 bulan", "potensi.html#h250", "Skor dari faktor yang lolos uji 15 tahun + fundamental + perkiraan harga.")}
{a("Mercy harga bemo (bermutu tapi murah)", "salah_harga.html#daftar", "Nilai wajar sederhana, margin aman, dan tanda jebakan nilai. Uji baru 3 tahun.")}
{a("⭐ Gabungan terbaik: bemo + fundamental kuat", "emiten/index.html#fm=bemokuat&u=ma-", "Gabungan yang paling unggul di uji (tetapi baru 10 saham). Tombol kedua: + sedang terkoreksi.")}
{a("Mudah keluar: ukuran posisi per saham", "emiten/index.html#u=t-", "Di tiap kartu: berapa besar posisi yang bisa dijual habis dalam 3 hari tanpa merusak harga, plus cara keluarnya. Di jelajah: filter «Mudah keluar min Rp jt».")}
{a("Filter Mercy harga bemo di jelajah saham", "emiten/index.html#fm=bemo&u=ma-", "Bisa digabung dengan filter lain, mis. sinyal atau dividen.")}
{a("Dividen tertinggi dan konsisten", "dividen.html", "Tekan tombol «Tinggi + konsisten». Perhatikan kolom Tanda.")}
{a("Bisnis kuat (fundamental kuat)", "emiten/index.html#ff=kuat&u=fp-", "Lebih jarang jatuh dalam menurut uji; belum terbukti lebih untung.")}
{a("Pola 15 tahun: peristiwa, asing, gorengan, ke depan", "pola.html", "Naik-turun besar IHSG dihubungkan dengan aturan BEI/OJK, MSCI, geopolitik dan kebijakan; pola yang diuji ulang tiap bulan dan sebaran sejarah ke depan.")}
{a("Pelajaran makro: The Fed, BI, rupiah, komoditas", "makro.html", "Ketat atau longgarnya uang sekarang (BI-Rate dibanding inflasi), dan saham yang peka terhadap minyak. Untuk memahami risiko, bukan meramal.")}
{a("Hindari: fundamental lemah", "emiten/index.html#ff=lemah", "Kelompok yang paling sering ambruk dalam uji.")}
</ul></div>"""

    trader = f"""<div class="kotak"><h4>⚡ Trader</h4><p class="redup">Hari, minggu, sampai 3 bulan.</p><ul class="akar">
{a("🎯 Rencana transaksi: target dulu atau stop dulu", "rencana.html", "Isi harga beli, stop dan target: keluar peluangnya, biaya, dan jumlah lot sesuai batas rugi Anda. Hitungan risiko, bukan ramalan arah.")}
{a("Ramalan pagi dari pasar AS semalam", "pagi.html", "ELSA, INCO, MEDC, ANTM dan IHSG: dihitung tiap subuh, hanya menyala saat pasar AS bergerak tajam. Ada rapor nyata.")}
{a("Rapor semua pola + efek aturan pemerintah", "pembanding.html", "Pola terbukti, calon, dan pembanding dinilai tiap hari. Ada kalender aturan yang akan berlaku.")}
{a("Arah harga 3 bulan + batas harga", "emiten/index.html#fh=cenderung%20naik&u=pn-", "Lihat batas «tembus = tanda naik, tutup di bawah = tanda turun» di tiap kartu.")}
{a("Skenario Bull/Base/Bear + rapor ketepatan", terbaru("skenario_*.html") or "", "Saham pantauan dan kandidat hari ini.")}
{a("Saham berpotensi 3 bulan", "potensi.html#h63", "Hati-hati: untuk 3 bulan hampir setara tebakan.")}
{a("↺ Potensi rebound teknikal (1-4 minggu)", "rebound.html", "Saham jenuh jual hari ini + uji 15 tahun + rapor nyata harian. Hanya jenuh jual kuat dengan skor pendukung 2-3 (likuid, pasar ikut panik, di atas MA200) yang lolos; efeknya kecil (±+1% dalam 10 hari).")}
</ul><p class="redup">Jujur dari uji mundur: arah harga jangka pendek di BEI nyaris tak bisa ditebak. Pakai batas harga dan
perkiraan dasar/puncak untuk mengatur risiko, bukan untuk yakin arah.</p></div>"""

    percaya = """<div class="kotak"><h4>🔍 Seberapa bisa dipercaya?</h4><div class="gulir"><table class="kpi lolos">
<tr><th class="kiri">Alat</th><th class="kiri">Hasil uji 15 tahun</th></tr>
<tr><td class="kiri">✅ Dividen tinggi</td><td class="kiri">Lolos: dividen ≥ 10% sekitar +8%/tahun di atas saham biasa</td></tr>
<tr><td class="kiri">✅ Skor potensi 12 bln</td><td class="kiri">Lolos: +6% di atas saham biasa, risiko jatuh dalam lebih kecil</td></tr>
<tr><td class="kiri">🟡 Mercy harga bemo</td><td class="kiri">Uji PENDEK 2023–2026: +6% di atas saham biasa 12 bln (2 tahun naik, 1 datar); murah tanpa mutu −1%. Belum cukup untuk yakin</td></tr>
<tr><td class="kiri">🟡 ⭐ Gabungan bemo + fundamental kuat</td><td class="kiri">Uji PENDEK 2023–2026: 6 bln +13%, 12 bln +31% di atas saham biasa (menang 83%), tetapi hanya dari 10 saham. Waktu masuk: yang sedang di bawah MA200 lebih baik (+10%) daripada yang sudah tren naik (+2%)</td></tr>
<tr><td class="kiri">✅ Fundamental kuat</td><td class="kiri">Lolos, terutama untuk menghindari kerugian besar</td></tr>
<tr><td class="kiri">✅ Suasana pasar</td><td class="kiri">Lolos: pasar takut ekstrem biasanya diikuti kenaikan</td></tr>
<tr><td class="kiri">✅ Rentang puncak/dasar</td><td class="kiri">Lolos kalibrasi (8 dari 10 masuk rentang)</td></tr>
<tr><td class="kiri">🟡 ↺ Rebound teknikal</td><td class="kiri">Lolos tipis: jenuh jual kuat dengan skor pendukung 2-3 +1,2% (2011-18) lalu +0,9% (2019-26) dalam 10 hari di atas saham biasa, sebagian besar habis oleh biaya. Kedua periode ikut dilihat saat memilih aturannya, jadi bukti bersih menunggu rapor nyata yang dicatat tiap hari</td></tr>
<tr><td class="kiri">✅ Menjelang dividen</td><td class="kiri">20 hari sebelum tanggal ex, harga rata-rata +2% di atas saham biasa (lalu turun sebesar dividen)</td></tr>
<tr><td class="kiri">❌ Musim bulanan per saham</td><td class="kiri">Setara tebakan</td></tr>
<tr><td class="kiri">❌ Suku bunga, kurs, komoditas sebagai peramal</td><td class="kiri">0 dari 41 uji lolos; hanya bergerak bersamaan, tidak mendahului. Tidak dipakai dalam skor</td></tr>
<tr><td class="kiri">🟡 Kepekaan terhadap minyak dan bunga AS</td><td class="kiri">Lolos tipis sebagai ukuran risiko (arah tepat ±56%)</td></tr>
<tr><td class="kiri">✅ Peluang target dulu / stop dulu</td><td class="kiri">Cocok dengan kejadian nyata 2019–2026 (selisih rata-rata paling besar 3,5 poin, 20 hari bursa). Ukuran risiko, bukan arah; angka ekstrem berlebihan</td></tr>
<tr><td class="kiri">❌ Day trading tembus 15 menit pertama</td><td class="kiri">Hanya 57 hari data: rugi rata-rata 0,58% per transaksi sesudah biaya. Tidak dipakai</td></tr>
<tr><td class="kiri">⚠️ Arah harga 3 bulan</td><td class="kiri">Hampir setara tebakan</td></tr>
<tr><td class="kiri">❌ Elliott, Fibonacci, jejak volume</td><td class="kiri">Setara tebakan</td></tr>
</table></div>""" + (f'<p><a href="uji_backtest.html">Lihat semua hasil uji mundur →</a></p>' if ada("uji_backtest.html") else "") + "</div>"

    istilah = """<details class="kotak"><summary><b>📖 Kamus singkat</b> (istilah yang sering muncul)</summary><dl class="istilah">
<dt>Saham biasa</dt><dd>Median semua saham pada tanggal yang sama. "Lebih dari saham biasa" = lebih baik dari rata-rata pasar.</dd>
<dt>MA200</dt><dd>Rata-rata harga 200 hari bursa (±10 bulan). Harga di atasnya = tren besar naik.</dd>
<dt>Dividen 12 bulan (yield)</dt><dd>Dividen yang dibayar setahun terakhir dibagi harga sekarang.</dd>
<dt>Payout</dt><dd>Bagian laba yang dibayarkan sebagai dividen. Di atas 100% = membayar lebih dari labanya (sulit bertahan).</dd>
<dt>PER / PBV</dt><dd>Harga dibanding laba / dibanding nilai buku. Makin kecil makin "murah", tapi bandingkan dengan sesama industri.</dd>
<dt>Fundamental kuat/lemah</dt><dd>Skor laporan keuangan menurut aturan per industri (laba, ROE, utang, kas, dividen).</dd>
<dt>Nilai wajar / margin aman</dt><dd>Taksiran kasar harga yang pantas dari nilai buku dan ROE. Margin aman = seberapa jauh nilai wajar di atas harga sekarang.</dd>
<dt>Jebakan nilai</dt><dd>Saham yang tampak murah karena labanya memang akan turun. Murah bukan berarti salah harga.</dd>
<dt>Median</dt><dd>Angka tengah: separuh kejadian lebih baik, separuh lebih buruk.</dd>
<dt>10% terburuk / 1 dari 10</dt><dd>Seberapa dalam harga bisa jatuh pada kejadian yang sial. Ini ukuran risiko.</dd>
<dt>Uji mundur</dt><dd>Menguji aturan pada data lampau seolah-olah hidup di tanggal itu, tanpa mengintip masa depan.</dd></dl></details>"""

    semua = [("Petunjuk cara pakai", "petunjuk.html"), ("Daftar penutupan semua saham, per hari", "penutupan.html"), ("Semua saham (jelajah + filter)", "emiten/index.html"),
             ("Saham berpotensi 3/6/12 bulan", "potensi.html"), ("Peringkat dividen", "dividen.html"), ("Mercy harga bemo (bermutu + murah)", "salah_harga.html"),
             ("Indeks Takut–Serakah BEI", "takut_serakah.html"), ("Daftar aturan hari ini", "aturan.html"), ("Ramalan pagi dari pasar AS", "pagi.html"), ("Rapor semua pola + aturan pemerintah", "pembanding.html"), ("Rapor ramalan", "rapor.html"), ("Skor baru", "skor_baru.html"), ("Paket lengkap semua jangka", "paket.html"), ("Latihan trading", "latihan.html"), ("Membaca candlestick", "candle.html"), ("Pola 15 tahun IHSG", "pola.html"), ("Pelajaran makro: suku bunga, kurs, komoditas", "makro.html"), ("Rencana transaksi: target dulu atau stop dulu", "rencana.html"), ("Ringkasan pantauan + kandidat", terbaru("ringkasan_*.html")),
             ("Laporan harian seluruh IHSG (semua saham, juga yang kecil)", terbaru("laporan_*.html")),
             ("Skenario arah harga + rapor", terbaru("skenario_*.html")), ("Uji mundur lengkap", "uji_backtest.html"),
             ("Panduan investasi (sejarah 15 tahun)", terbaru("panduan_*.html"))]
    li = "".join(f'<li><a href="{u}">{n}</a></li>' for n, u in semua if ada(u))

    isi = f"""<h1 style="margin-bottom:2px">Analisa Saham IHSG</h1>
<div class="sapa">{''.join(lencana)}</div>
<form class="cari" onsubmit="var k=this.k.value.trim().toUpperCase();if(KODE.indexOf(k)>=0){{location.href='emiten/'+k+'.html'}}else{{location.href='emiten/index.html#cari='+encodeURIComponent(k)}};return false">
<input name="k" list="dk" placeholder="Cari saham, mis. BBCA" autocomplete="off" aria-label="Kode saham"><button>Buka</button></form>
<datalist id="dk">{''.join(f'<option value="{k}">' for k in kode)}</datalist>
{tutup}
{pemula}
<div class="peran">{investor}{trader}</div>
{percaya}
{istilah}
<details class="kotak"><summary><b>🗂 Semua halaman</b></summary><ul class="akar">{li}</ul></details>
<script>var KODE={json.dumps(kode)};</script>"""
    with open(os.path.join(HASIL, "index.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Analisa Saham IHSG", f"<style>{GAYA_B}</style>" + isi))


if __name__ == "__main__":
    main()
