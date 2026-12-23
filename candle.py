"""BACA CANDLESTICK + HASIL UJINYA (pengguna 23 Des 2026: foto video "How to Read Candlesticks Like a Pro", "pelajari, apply algoritma").
Rekaman layarnya dibaca dari gambar (tanpa suara) sore harinya -> setup Trend-Location-Confirmation, uji_tlk.json (PROTOKOL_tlk.txt). Pola: definisi umum + uji_candle.json (alat_uji/uji_candle.py, PROTOKOL_candle.txt, manual) -> hasil/candle.html.
ringkas() juga dipakai latihan.py untuk pengenal pola di Latihan cepat. Alat belajar, bukan nasihat investasi."""
import json, os
FOLDER = os.path.dirname(os.path.abspath(__file__))
# urutan = indeks pola di alat_uji/uji_candle.py: (kunci, nama, arti menurut ajaran, contoh lilin [buka, tinggi, rendah, tutup])
BULL = [("hammer", "Hammer", "Sempat dijual dalam lalu dibeli kembali. Diajarkan: tanda naik sesudah turun.", [[60, 62, 48, 50], [50, 52, 38, 40], [40, 43.5, 20, 43]]),
        ("hammer terbalik", "Hammer terbalik", "Pembeli mencoba naik sesudah turun.", [[60, 62, 48, 50], [50, 52, 38, 40], [37, 58, 36.5, 40]]),
        ("engulfing", "Bullish engulfing", "Lilin hijau menutup seluruh badan lilin merah kemarin.", [[60, 62, 48, 50], [46, 48, 36, 38], [35, 54, 33, 52]]),
        ("piercing", "Piercing line", "Hijau menembus lebih dari setengah badan merah besar.", [[62, 64, 53, 55], [54, 56, 30, 32], [29, 49, 27, 47]]),
        ("harami", "Bullish harami", "Lilin kecil di dalam badan merah besar: tekanan jual mereda.", [[62, 64, 53, 55], [54, 56, 28, 30], [38, 46, 36, 43]]),
        ("morning star", "Morning star", "Merah besar, lilin kecil, lalu hijau besar.", [[62, 64, 36, 38], [33, 37, 28, 34], [38, 60, 36, 58]]),
        ("doji", "Doji sesudah turun", "Buka hampir sama dengan tutup: ragu-ragu.", [[60, 62, 48, 50], [50, 52, 38, 40], [38, 48, 28, 38.5]]),
        ("tiga prajurit", "Tiga prajurit putih", "Tiga lilin hijau besar beruntun.", [[25, 38, 23, 36], [35, 48, 33, 46], [45, 60, 43, 58]]),
        ("marubozu", "Marubozu hijau", "Badan penuh tanpa ekor: pembeli menguasai seharian.", [[30, 36, 27, 34], [34, 38, 30, 33], [33, 60, 33, 60]])]
BEAR = [("hanging man", "Hanging man"), ("shooting star", "Shooting star"), ("engulfing", "Bearish engulfing"), ("dark cloud", "Dark cloud cover"), ("harami", "Bearish harami"),
        ("evening star", "Evening star"), ("doji", "Doji sesudah naik"), ("tiga gagak", "Tiga gagak hitam"), ("marubozu", "Marubozu merah")]
ARTI_BEAR = ["Bentuk hammer, tetapi muncul sesudah naik.", "Sempat naik tinggi lalu dijual habis.", "Lilin merah menutup seluruh badan hijau kemarin.", "Merah masuk lebih dari setengah badan hijau besar.",
             "Lilin kecil di dalam badan hijau besar.", "Hijau besar, lilin kecil, lalu merah besar.", "Ragu-ragu sesudah kenaikan.", "Tiga lilin merah besar beruntun.", "Badan merah penuh tanpa ekor: penjual menguasai seharian."]


def putusan(d, L, U):
    s = d * U["rata"]
    if d * L["rata"] > 0 and s > 0 and abs(L["t"]) >= 2 and abs(U["t"]) >= 3:
        return "arah benar, lebih kecil dari biaya" if s < .004 else "lolos"
    if d * L["rata"] < 0 and s < 0 and L["t"] * -d >= 2 and U["t"] * -d >= 2:
        return "terbalik dari ajaran"
    return "tidak terbukti"


def ringkas():
    """{"1": [[nama, selisih 5 hari uji, putusan] x 9], "-1": ...}"""
    D = json.load(open(os.path.join(FOLDER, "uji_candle.json"))); o = {}
    for d, w, nm in ((1, "bull", BULL), (-1, "bear", BEAR)):
        o[str(d)] = [[x[1], round(D[f"{w}|{x[0]}|semua|uji|5"]["rata"], 5), putusan(d, D[f"{w}|{x[0]}|semua|latih|5"], D[f"{w}|{x[0]}|semua|uji|5"])] for x in nm]
    return o


def gambar(b):
    y = lambda v: 78 - v
    return '<svg viewBox="0 0 74 64" width="74" height="64">' + "".join(
        f'<g stroke="{w}" fill="{w}"><line x1="{13 + 22 * i}" x2="{13 + 22 * i}" y1="{y(h):.1f}" y2="{y(l):.1f}" stroke-width="1.5"/><rect x="{7 + 22 * i}" y="{y(max(o, c)):.1f}" width="12" height="{max(1.2, abs(c - o)):.1f}" stroke="none"/></g>'
        for i, (o, h, l, c) in enumerate(b) for w in ["#3fb950" if c >= o else "#f85149"]) + "</svg>"


def video():
    U = json.load(open(os.path.join(FOLDER, "uji_tlk.json")))
    p = lambda v, d=1: f"{100 * v:.{d}f}%".replace(".", ",").replace("-", "−")
    def b(nm, k):
        x = U[k + "|uji"]
        return f'<tr><td class="ki">{nm}</td><td>{x["n"]:,}</td>'.replace(",", ".") + f'<td>{p(x["target"], 0)}</td><td>{p(x["target_acak"], 0)}</td><td class="neg">{p(x["bersih"])}</td><td>{p(x["acak"])}</td></tr>'
    return ("""<div class="kotak"><h3>Metode dari video: Trend, Location, Confirmation</h3>
<p>Pesan utamanya: <b>bentuk lilin saja tidak berarti</b>. Bentuk yang sama bisa berarti pantulan atau peringatan, tergantung tempatnya. Jadi baca berurutan:</p>
<ol style="margin:4px 0 0 18px;padding:0"><li><b>Trend</b>: puncak dan dasar makin tinggi (naik) atau makin rendah (turun).</li><li><b>Location</b>: harga kembali ke tempat penting, misalnya puncak lama yang sudah ditembus.</li>
<li><b>Confirmation</b>: tunggu hari berikutnya ditutup di atas lilin penolakan. Lilinnya sendiri belum cukup.</li><li><b>Rencana sebelum masuk</b>: stop di bawah lilin, target 2 kali risiko. Setup bagus pun bisa salah.</li><li><b>Catat 40 transaksi</b>, lalu nilai hasilnya sebagai kumpulan, bukan satu per satu.</li></ol>
<h3 style="margin-top:14px">Apakah berhasil di BEI? Uji 2019–2026</h3><div class="gulir"><table class="cd"><tr><th class="ki">Langkah yang dipakai</th><th>Transaksi</th><th>Kena target</th><th>Saham acak</th><th>Hasil bersih</th><th>Saham acak</th></tr>"""
            + b("Trend saja", "A1 trend saja") + b("Trend + location", "A2 trend+lokasi") + b("+ lilin penolakan", "A3 +lilin") + b("<b>Lengkap dengan konfirmasi</b>", "A4 LENGKAP") + b("Breakout dari rentang sempit", "B breakout") + b("Inside bar ditembus", "C inside bar")
            + """</table></div><p>Dengan target 2 kali risiko, harus kena target <b>lebih dari 33%</b> hanya untuk impas sebelum biaya. Tidak ada yang mencapainya, dan setup lengkap hampir sama dengan membeli saham acak pada hari yang sama dengan stop dan target yang sama.</p>
<p><b>Yang tetap berharga:</b> kebiasaannya, yaitu menentukan stop sebelum masuk, menunggu, dan mencatat. Itu bisa dilatih di <a href="latihan.html">Latihan cepat</a>, lengkap dengan pemeriksa Trend, Location, Confirmation.</p>
<p class="redup">Hasil bersih = rata-rata per transaksi sesudah biaya 0,4% dan selisih 1 fraksi. Aturan ditulis sebelum hasilnya dilihat. Video memakai contoh saham dan emas luar negeri; hasil ini hanya untuk harga harian saham likuid BEI.</p></div>""")


def ai5():
    """Lima 'indikator AI' dari video Seputarforex; angka dari uji_ai5.json (PROTOKOL_ai5.txt)."""
    U = json.load(open(os.path.join(FOLDER, "uji_ai5.json")))
    p = lambda v, d=1: f"{100 * v:.{d}f}%".replace(".", ",").replace("-", "−")
    def b(nm, isi, k):
        x = U[k + "|uji"]
        return f'<tr><td class="ki"><b>{nm}</b><br><span class="redup">{isi}</span></td><td>{x["n"]:,}</td>'.replace(",", ".") + f'<td class="neg">{p(x["bersih"])}</td><td>{p(x["acak"])}</td></tr>'
    q = U["kalibrasi"]["uji|8"]
    return ("""<div class="kotak" id="ai5"><h3>Lima “indikator AI”: apakah lebih pintar?</h3>
<p>Dari video tentang indikator TradingView dengan contoh emas 1 menit. Kode aslinya tidak kami lihat; yang diuji adalah tiruan dari cara kerja yang dijelaskan, pada harga harian BEI 2019–2026, hanya sisi beli.</p>
<div class="gulir"><table class="cd"><tr><th class="ki">Indikator</th><th>Transaksi</th><th>Hasil bersih</th><th>Saham acak</th></tr>"""
            + b("AI Adaptive MFI", "arus uang, batas jenuh dicari sendiri", "1 MFI adaptif")
            + b("Logistic Regression", "beli di support dengan persentase tertinggi", "2 Support, peluang tertinggi")
            + b("SuperTrend biasa", "tanpa AI, sebagai pembanding", "3 SuperTrend biasa")
            + b("SuperTrend KNN", "hanya bila mirip kejadian naik di masa lalu", "3 SuperTrend + KNN")
            + b("Pattern Scanner", "double bottom yang menembus leher", "5 Double bottom")
            + f"""</table></div><p>Tidak ada yang lolos. Tambahan KNN malah lebih buruk daripada SuperTrend biasa. AI Trend Detector (neural network) tidak diuji karena isinya tertutup.</p>
<p><b>Hati-hati dengan persentase tinggi.</b> Support yang diberi angka {p(q["kata"], 0)} memang bertahan {p(q["nyata"], 0)}. Tetapi garis khayal pada jarak yang sama juga bertahan {p(q["khayal"], 0)}: angkanya tinggi terutama karena garisnya jauh di bawah harga, bukan karena support itu kuat.</p>
<p class="redup">Pembanding: saham acak yang dibeli hari itu dan dipegang sama lama (Pattern Scanner: stop dan target yang sama). Hasil bersih = rata-rata per transaksi sesudah biaya 0,4% dan selisih 1 fraksi. Belum diuji di grafik menit.</p></div>""")


def main():
    D = json.load(open(os.path.join(FOLDER, "uji_candle.json"))); R = ringkas()
    p = lambda v: f"{100 * v:+.2f}%".replace(".", ",").replace("-", "−")
    def tabel(d):
        w = "bull" if d > 0 else "bear"; o = []
        for i, x in enumerate(BULL if d > 0 else BEAR):
            u = lambda h, tm="semua": D.get(f"{w}|{x[0]}|{tm}|uji|{h}")
            b = BULL[i][3] if d > 0 else [[98 - a, 98 - l, 98 - h, 98 - c] for a, h, l, c in BULL[i][3]]
            j = R[str(d)][i][2]; t5 = u(5, "tepi")
            o.append(f'<tr><td class="ki">{gambar(b)}</td><td class="ki"><b>{x[1]}</b><br><span class="redup">{x[2] if d > 0 else ARTI_BEAR[i]}</span></td><td>{u(5)["n"]:,}</td><td>{p(u(1)["rata"])}</td><td>{p(u(5)["rata"])}</td><td>{p(u(20)["rata"])}</td><td>{p(t5["rata"]) if t5 else "–"}</td><td>{100 * u(5)["menang"]:.0f}%</td><td class="ki {"kun" if j[0] == "a" else "neg" if j.startswith("terbalik") else "redup"}">{j}</td></tr>'.replace(f'{u(5)["n"]:,}', f'{u(5)["n"]:,}'.replace(",", ".")))
        return ('<div class="gulir"><table class="cd"><tr><th class="ki">Bentuk</th><th class="ki">Pola</th><th>Kejadian</th><th>1 hari</th><th>5 hari</th><th>20 hari</th><th>5 hari, di tepi 60 hari</th><th>Di atas saham tengah</th><th class="ki">Hasil uji</th></tr>' + "".join(o) + "</table></div>")
    isi = ("""<style>.cd{border-collapse:collapse;width:100%}.cd td,.cd th{padding:6px 8px;border-bottom:1px solid #30363d;text-align:right;font-size:13px}.cd .ki{text-align:left}.gulir{overflow-x:auto}.redup{color:#8b949e}.neg{color:#f85149}.kun{color:#d29922}
.kotak{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px 16px;margin:14px 0}.kotak h3{margin:0 0 6px;font-size:18px}.kotak li{margin:5px 0}</style>
<nav><a href="index.html">&#8962; beranda</a> · <a href="latihan.html">latihan trading</a> · <a href="paket.html">paket lengkap</a></nav>
<h2 style="font-size:24px;margin:8px 0">Membaca candlestick, dan apakah polanya terbukti di BEI</h2>
<div class="kotak"><h3>Kesimpulan</h3><ul style="margin:4px 0 0 18px;padding:0"><li><b>Candlestick berguna untuk membaca apa yang sudah terjadi hari itu</b>, bukan untuk meramal besok.</li>
<li><b>Tidak ada satu pun dari 18 pola yang bisa dijadikan alasan beli atau jual sendirian.</b></li>
<li><b>Hammer dan bullish engulfing justru terbalik di BEI</b>: sesudah muncul, saham rata-rata tertinggal dari saham lain dalam 5 hari, di kedua periode.</li>
<li><b>Marubozu merah</b> satu-satunya yang arahnya sesuai ajaran di kedua periode, tetapi selisihnya lebih kecil daripada biaya jual-beli.</li>
<li>Menunggu pola muncul di dekat titik terendah atau tertinggi 60 hari juga tidak menolong.</li></ul></div>
""" + video() + ai5() + """<div class="kotak"><h3>Cara membaca satu lilin</h3><ul style="margin:4px 0 0 18px;padding:0"><li><b>Badan</b> = jarak harga buka ke harga tutup. Hijau: tutup di atas buka. Merah: tutup di bawah buka.</li><li><b>Ekor</b> = harga tertinggi dan terendah hari itu.</li>
<li><b>Badan panjang</b>: satu pihak menguasai. <b>Badan kecil</b>: seimbang atau ragu.</li><li><b>Ekor bawah panjang</b>: sempat dijual dalam lalu dibeli kembali. <b>Ekor atas panjang</b>: sempat naik lalu dijual.</li>
<li>Di saham murah, satu fraksi harga sudah tampak seperti badan besar, jadi lilinnya sering menipu.</li></ul></div>
<div class="kotak"><h3>Pola yang diajarkan sebagai tanda naik</h3>""" + tabel(1) + '</div><div class="kotak"><h3>Pola yang diajarkan sebagai tanda turun</h3>' + tabel(-1) + """</div>
<p class="redup">Angka = selisih dari rata-rata semua saham likuid pada tanggal yang sama, uji 2019 sampai Desember 2026, masuk di harga buka besok, belum dikurangi biaya ±0,4%. Lolos berarti arahnya sesuai ajaran di masa latih 2015–2018 dan masa uji.
Data 2011–2014 tidak dipakai karena harga buka Yahoo pada tahun-tahun itu banyak yang sama dengan harga tutup. Aturan pola ditulis sebelum hasilnya dilihat; masa latih digeser sesudahnya karena mutu data itu, dan kesimpulannya tidak berubah.
Definisi pola adalah definisi umum. Alat belajar, bukan nasihat investasi.</p>""")
    import ringkasan as RK
    open(os.path.join(FOLDER, "hasil", "candle.html"), "w", encoding="utf-8").write(RK.halaman("Membaca candlestick", isi))
    print("hasil/candle.html selesai.", {k: [(x[0], x[2]) for x in v if x[2] != "tidak terbukti"] for k, v in R.items()})


if __name__ == "__main__":
    main()
