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
.tanya{font-size:20px;margin:22px 0 10px}.pilihan{display:grid;gap:10px}
.pilih{background:#161b22;border:1px solid #30363d;border-radius:12px;scroll-margin-top:10px}
.pilih>summary{display:flex;align-items:center;gap:12px;padding:14px;cursor:pointer;list-style:none;min-height:44px}
.pilih>summary::-webkit-details-marker{display:none}.pilih>summary>i{font-style:normal;font-size:24px;width:32px;text-align:center}
.pilih>summary>span{flex:1}.pilih>summary b{display:block;font-size:17px}.pilih>summary small{color:#8b949e;font-size:13.5px}
.pilih>summary:after{content:"";width:9px;height:9px;border-right:2px solid #8b949e;border-bottom:2px solid #8b949e;transform:rotate(45deg);margin:0 6px 4px}
.pilih[open]>summary:after{transform:rotate(-135deg);margin-bottom:-4px}.pilih[open]{border-color:#1f6feb}
.dalam{padding:0 14px 14px}.dalam .akar{list-style:none;padding:0;margin:0}.dalam .akar li{border-top:1px solid #21262d;padding:10px 0}.dalam .akar a{font-weight:600;font-size:16px;display:inline-block;padding:2px 0}
.dalam details{border-top:1px solid #21262d;padding:12px 0 0;margin-top:4px}.dalam details>summary{cursor:pointer;color:#58a6ff;font-weight:600}
@media(min-width:900px){.pilihan{grid-template-columns:1fr 1fr;align-items:start}}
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

    def kelompok(id_, ikon, judul, ket, isi, buka=False):
        """satu pilihan di beranda: ditekan, lalu isinya terbuka"""
        return (f'<details class="pilih" id="{id_}"{" open" if buka else ""}><summary><i aria-hidden="true">{ikon}</i><span><b>{judul}</b><small>{ket}</small></span></summary>'
                f'<div class="dalam">{isi}</div></details>')

    def ul(*xs):
        return '<ul class="akar">' + "".join(xs) + "</ul>"

    mulai = ('<div class="kotak analisa"><h4>Baru pertama kali?</h4><ol class="langkah">'
             + a("Baca petunjuk", "petunjuk.html", "Sekitar 5 menit.")
             + '<li><b>Ketik kode saham yang Anda kenal</b><span class="kecil3">Di kotak cari di atas. Baca dulu bagian Kesimpulan dan Sekilas.</span></li>'
             + a("Coba dengan uang pura-pura", "latihan.html", "Jangan mulai dengan uang sungguhan.") + "</ol></div>")

    cari = ul(a("Semua saham", "emiten/index.html", "Saring sendiri menurut industri, harga, dividen, dan lainnya."),
              a("Dividen tinggi dan rajin", "dividen.html", "Tekan tombol «Tinggi + konsisten»."),
              a("Bagus tapi murah", "salah_harga.html#daftar", "«Saham mercy harga bemo»: bisnis bermutu dengan harga di bawah taksiran wajarnya."),
              a("Bagus, murah, dan keuangannya kuat", "emiten/index.html#fm=bemokuat&u=ma-", "Gabungan terbaik di uji, tetapi baru dari 10 saham."),
              a("Keuangan kuat", "emiten/index.html#ff=kuat&u=fp-", "Lebih jarang jatuh dalam. Belum terbukti lebih untung."),
              a("Berpotensi 6 sampai 12 bulan", "potensi.html#h250", "20 saham dengan alasan dan perkiraan harga."),
              a("Dekat harga tertinggi setahun", "skor_baru.html#puncak", "Pola naik terbaik di uji kita. Belum terbukti sesudah biaya."),
              a("Tertinggi 3 tahun yang baru", "puncak3.html", "Calon pola naik yang sedang diuji langsung, dengan rapor otomatis."),
              a("Menyempit di puncak, lalu tembus", "sempit.html", "Pola pembanding yang sedang diuji langsung, dengan rapor otomatis."),
              a("Sebaiknya dihindari", "emiten/index.html#ff=lemah", "Keuangan lemah: kelompok yang paling sering ambruk."))
    pasar = ul(a("Hasil bursa hari ini", "penutupan.html", "Semua saham: naik atau turun, tembus MA50 dan MA200, volume. Hari sebelumnya juga tersimpan."),
               a("Yang berubah hari ini", "aturan.html", "Saham yang bisnisnya kuat, yang berisiko tinggi, dan perubahannya sejak kemarin."),
               a("Pasar sedang takut atau serakah?", "takut_serakah.html", "Satu angka dari 0 sampai 100."),
               a("Kabar pagi dari pasar Amerika", "pagi.html", "Pengaruhnya ke IHSG, ELSA, INCO, MEDC, dan ANTM."),
               a("Suku bunga, rupiah, dan komoditas", "makro.html", "Untuk memahami risiko, bukan meramal."),
               a("Peristiwa besar 15 tahun", "pola.html", "Apa yang membuat IHSG naik dan turun."))
    hitung = ul(a("Hitung untung, rugi, dan jumlah lot", "rencana.html", "Isi harga beli, batas rugi, dan target. Keluar peluang dan lotnya."),
                a("Berapa lama sebaiknya dipegang?", "paket.html", "Dari 1 hari sampai 12 bulan, sesudah biaya, dibanding IHSG."),
                a("Berapa banyak yang mudah dijual lagi?", "emiten/index.html#u=t-", "Batas aman per saham supaya tidak terjebak."),
                a("Perkiraan naik, biasa, dan turun", terbaru("skenario_*.html") or "", "Tiga kemungkinan harga untuk saham pilihan."),
                a("Saham yang jatuh berlebihan", "rebound.html", "Kemungkinan memantul 1 sampai 4 minggu. Efeknya kecil."),
                a("Arah harga 3 bulan", "emiten/index.html#fh=cenderung%20naik&u=pn-", "Hati-hati: hampir setara tebakan."))
    tenang = ul(a("Buka halaman Hidup tenang", "hidup_tenang.html", "Daftar saham, perkiraan penghasilan, dan kapan berganti."),
                a("Perlu modal berapa?", "hidup_tenang.html#hasil", "Isi kebutuhan per bulan, keluar modalnya."),
                a("Dibanding deposito, obligasi, emas, reksa dana", "hidup_tenang.html#banding", "Termasuk pengaruh inflasi selama 10 tahun."))
    latih = ul(a("Kerja bulanan", "kerja_bulanan.html", "Sekali sebulan: apa yang ditahan, dijual, dan dibeli, beserta lotnya. Paling mudah diikuti."),
               a("Latihan trading", "latihan.html", "Beli dan jual kapan saja dengan uang pura-pura."),
               a("Belajar membaca lilin (candlestick)", "candle.html", "18 bentuk dengan gambar, dan mana yang tidak terbukti."))

    percaya = """<details><summary>Ringkasan hasil uji tiap alat</summary><div class="gulir"><table class="kpi lolos">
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
</table></div></details>"""
    bukti = ("<p><b>Tidak ada alat di sini yang bisa memastikan untung.</b> Bagian ini menunjukkan mana yang pernah lolos uji dan mana yang tidak.</p>"
             + ul(a("Pola yang masih bertahan", "yang_bertahan.html", "Mulai dari sini: yang tersisa sesudah semua uji, dengan harapan yang wajar dan batasnya."),
                  a("Rapor semua pola", "pembanding.html", "Pola mana yang terbukti, calon, atau hanya pembanding. Ada juga kalender aturan pemerintah."),
                  a("Lebih baik daripada deposito?", "pembanding.html#sederhana", "Dibandingkan dengan deposito, SBN, dan saham berdividen."),
                  a("Seberapa tepat ramalan kemarin?", "rapor.html", "Dicocokkan dengan harga sebenarnya, tiap hari."),
                  a("Skor harian saham", "skor_baru.html", "Cenderung unggul 1, 5, atau 20 hari. Keunggulannya di bawah biaya jual-beli."),
                  a("Semua hasil uji mundur", "uji_backtest.html", "Untuk yang ingin memeriksa angkanya.")) + percaya)

    istilah = """<details><summary>Kamus singkat: arti istilah yang sering muncul</summary><dl class="istilah">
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
             ("Saham berpotensi 3/6/12 bulan", "potensi.html"), ("Peringkat dividen", "dividen.html"), ("Hidup tenang dari dividen", "hidup_tenang.html"), ("Mercy harga bemo (bermutu + murah)", "salah_harga.html"),
             ("Indeks Takut–Serakah BEI", "takut_serakah.html"), ("Daftar aturan hari ini", "aturan.html"), ("Ramalan pagi dari pasar AS", "pagi.html"), ("Pola yang masih bertahan", "yang_bertahan.html"), ("Rapor semua pola + aturan pemerintah", "pembanding.html"), ("Rapor ramalan", "rapor.html"), ("Skor baru", "skor_baru.html"), ("Paket lengkap semua jangka", "paket.html"), ("Latihan trading", "latihan.html"), ("Kerja bulanan", "kerja_bulanan.html"), ("Tertinggi 3 tahun yang baru", "puncak3.html"), ("Menyempit di puncak, lalu tembus", "sempit.html"), ("Potensi rebound teknikal", "rebound.html"), ("Membaca candlestick", "candle.html"), ("Pola 15 tahun IHSG", "pola.html"), ("Pelajaran makro: suku bunga, kurs, komoditas", "makro.html"), ("Rencana transaksi: target dulu atau stop dulu", "rencana.html"), ("Ringkasan pantauan + kandidat", terbaru("ringkasan_*.html")),
             ("Laporan harian seluruh IHSG (semua saham, juga yang kecil)", terbaru("laporan_*.html")),
             ("Skenario arah harga + rapor", terbaru("skenario_*.html")), ("Uji mundur lengkap", "uji_backtest.html"),
             ("Panduan investasi (sejarah 15 tahun)", terbaru("panduan_*.html"))]
    li = "".join(f'<li><a href="{u}">{n}</a></li>' for n, u in semua if ada(u))

    isi = f"""<h1 style="margin-bottom:2px">Analisa Saham IHSG</h1>
<div class="sapa">{''.join(lencana)}</div>
<form class="cari" onsubmit="var k=this.k.value.trim().toUpperCase();if(KODE.indexOf(k)>=0){{location.href='emiten/'+k+'.html'}}else{{location.href='emiten/index.html#cari='+encodeURIComponent(k)}};return false">
<input name="k" list="dk" placeholder="Cari saham, mis. BBCA" autocomplete="off" aria-label="Kode saham"><button>Buka</button></form>
<datalist id="dk">{''.join(f'<option value="{k}">' for k in kode)}</datalist>
{mulai}
<h2 class="tanya">Mau apa hari ini?</h2>
<div class="pilihan">
{kelompok("cari", "🔎", "Mencari saham", "Menurut dividen, harga murah, atau keuangan kuat", cari)}
{kelompok("pasar", "📋", "Melihat kabar pasar", "Hasil bursa hari ini dan apa yang berubah", pasar)}
{kelompok("tenang", "🌿", "Hidup tenang dari dividen", "Penghasilan dari saham, dibanding deposito dan obligasi", tenang)}
{kelompok("hitung", "🧮", "Menghitung sebelum membeli atau menjual", "Risiko, jumlah lot, dan lama memegang", hitung)}
{kelompok("latihan", "🎓", "Berlatih dengan uang pura-pura", "Tidak terhubung ke sekuritas", latih)}
{kelompok("bukti", "⚖️", "Memeriksa seberapa bisa dipercaya", "Hasil uji yang jujur, termasuk yang gagal", bukti)}
{kelompok("bantuan", "❓", "Bantuan", "Petunjuk, arti istilah, dan daftar semua halaman", ul(a("Petunjuk cara pakai", "petunjuk.html")) + istilah + f'<details><summary>Semua halaman</summary><ul class="akar">{li}</ul></details>')}
</div>
<p class="redup">Sebar ke banyak saham, masuk bertahap, dan jangan pakai uang yang dibutuhkan dalam 1–2 tahun.</p>
<script>(function(){{function buka(){{var d=document.getElementById(location.hash.slice(1));if(d&&d.classList.contains('pilih')){{d.open=true;d.scrollIntoView()}}}}window.addEventListener('hashchange',buka);buka()}})();</script>
<script>var KODE={json.dumps(kode)};</script>"""
    with open(os.path.join(HASIL, "index.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Analisa Saham IHSG", f"<style>{GAYA_B}</style>" + isi))


if __name__ == "__main__":
    main()
