"""Kluster "Hidup tenang dari dividen" (pengguna 26 Des 2026): hasil/hidup_tenang.html. TERPISAH dari putaran pola. Aturan dan bukti: hidup_tenang/PROTOKOL.txt.

ATURAN 2 "HATI-HATI-TINGGI", DIKUNCI 26 Des 2026 (sama dengan uji.py mode "dua"): likuid (nilai tengah transaksi 60 hari >= Rp1 M), bukan sepertiga paling liar (gejolak 250 hari),
membayar dividen di masing-masing 3 tahun terakhir, urut dividen hati-hati = min(12 bulan, rata-rata 3 tahun) / harga (<= 20%), 20 teratas, maks 5 per sektor; tinjau tiap akhir Desember,
saham lama tetap bila masih memenuhi syarat dan masih 40 teratas. Angka uji di halaman ini TETAP; daftar dan penghasilan dihitung ulang tiap hari dari cache.
BUKAN nasihat pribadi: daftar = keluaran aturan. Jangan tampilkan tanpa batasnya. Jalankan sesudah dividen.py: python hidup_tenang/halaman.py
"""
import csv, glob, html, json, os, statistics as st, sys
from collections import defaultdict
A = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(A, ".."); H = os.path.join(F, "hasil"); sys.path.insert(0, F)
f = st.fmean; e = html.escape; BLN = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()
SEK = {"Basic Materials": "bahan baku", "Consumer Cyclicals": "konsumsi non-pokok", "Consumer Non-Cyclicals": "konsumsi pokok", "Energy": "energi", "Financials": "keuangan", "Healthcare": "kesehatan", "Industrials": "industri", "Infrastructure": "infrastruktur", "Properties & Real Estate": "properti", "Technology": "teknologi", "Transportation & Logistics": "transportasi"}
pc = lambda v, d=1: f"{100 * v:.{d}f}%".replace(".", ",").replace("-", "−")
rp = lambda v: f"{v:,.0f}".replace(",", ".")


def muat(cache):
    X = {}
    for p in glob.glob(os.path.join(cache, "*_div.json")):
        k = os.path.basename(p)[:-9]; q = os.path.join(cache, k + "_15th.json")
        if not os.path.exists(q):
            continue
        b = [(x["t"], x["c"], x.get("v") or 0) for x in json.load(open(q)) if x.get("c")]
        if len(b) < 260 or any(not .1 <= b[i][1] / b[i - 1][1] <= 5 for i in range(1, len(b))):
            continue
        D = defaultdict(float)
        for t, u in json.load(open(p, encoding="utf-8")):
            D[t[:7]] += u or 0
        X[k] = (b, dict(D))
    return X


def bulan(m, n):
    y, a = int(m[:4]), int(m[5:]) - 1 + n; return f"{y + a // 12}-{a % 12 + 1:02d}"


def pilih(X, sek, tgl):
    """keadaan per saham pada tanggal bursa `tgl`: {kode: dict}, dan daftar 20"""
    m = tgl[:7]; S = {}
    for k, (b, D) in X.items():
        i = next((j for j in range(len(b) - 1, -1, -1) if b[j][0] <= tgl), -1)
        if i < 250 or b[i][0][:7] != m or st.median(b[q][1] * b[q][2] for q in range(i - 59, i + 1)) < 1e9:
            continue
        d = [sum(D.get(bulan(m, -12 * a - q), 0) for q in range(12)) for a in range(3)]
        S[k] = {"h": b[i][1], "d": d, "g": st.pstdev(b[q][1] / b[q - 1][1] - 1 for q in range(i - 249, i + 1)), "y": min(d[0], f(d)) / b[i][1], "y12": d[0] / b[i][1], "bl": [D.get(bulan(m, -q), 0) for q in range(12)], "m": m}
    g = sorted(x["g"] for x in S.values()); bt = g[2 * len(g) // 3] if g else 0
    for x in S.values():
        x["al"] = "tidak membayar dividen di tiap 3 tahun terakhir" if not all(x["d"]) else "geraknya termasuk sepertiga paling liar" if x["g"] > bt else "dividennya di atas 20%, dianggap istimewa atau salah catat" if x["y"] > .2 else ""
    u = sorted((k for k in S if not S[k]["al"]), key=lambda k: -S[k]["y"]); cs = defaultdict(int); L = []
    for i, k in enumerate(u):
        S[k]["r"] = i + 1
        if len(L) < 20 and cs[sek.get(k)] < 5:
            L.append(k); cs[sek.get(k)] += 1
    return S, L


def tb(ju, B, k1="ki"):
    return '<div class="gulir"><table class="at"><tr>' + "".join(f'<th{" class=ki" if i == 0 else ""}>{x}</th>' for i, x in enumerate(ju)) + "</tr>" + "".join(f'<tr><td class="ki">{a[0]}</td>' + "".join(f'<td data-l="{j}">{x}</td>' for j, x in zip(ju[1:], a[1:])) + "</tr>" for a in B) + "</table></div>"


def rapor(X, sek, kal, ih, y):
    """hasil daftar akhir Desember tahun y sampai sekarang, per 100 modal: (perubahan harga, dividen bersih, IHSG, jumlah)"""
    t0 = max(t for t in kal if t[:4] == str(y)); S, L = pilih(X, sek, t0)
    if len(L) < 15:
        return None
    a = b = 0
    for k in L:
        h = S[k]["h"]; a += X[k][0][-1][1] / h - 1; b += .9 * sum(u for m, u in X[k][1].items() if m > t0[:7]) / h
    return a / len(L), b / len(L), ih[kal[-1]] / ih[t0] - 1, len(L), t0


GAYA = """<style>.ht h2{margin:22px 0 6px;font-size:19px}.ht .isi{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin:10px 0}.ht .isi a{display:block;padding:11px 12px;border:1px solid #30363d;border-radius:10px;background:#161b22;color:#e6edf3;text-decoration:none;font-size:14px}.ht .isi a:hover{border-color:#58a6ff}
.ht label{display:block;font-size:13px;color:#8b949e;margin:8px 0}.ht input,.ht select,.ht textarea{width:100%;box-sizing:border-box;padding:10px;font-size:16px;border-radius:8px;border:1px solid #30363d;background:#0d1117;color:#e6edf3;margin-top:4px}.ht .dua{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:0 14px}
.ht .besar{font-size:24px;font-weight:700}.ht .kol{display:flex;align-items:flex-end;gap:4px;height:96px;margin:10px 0 2px}.ht .kol span{flex:1;background:#1f6feb;border-radius:4px 4px 0 0;min-height:2px}.ht .nb{display:flex;gap:4px;font-size:11px;color:#8b949e}.ht .nb span{flex:1;text-align:center}.at{width:100%;border-collapse:collapse;font-size:14px}.at th,.at td{padding:7px 8px;border-bottom:1px solid #30363d;text-align:right;vertical-align:top}.at .ki{text-align:left}.at th{color:#8b949e;font-weight:600;font-size:12px}
.ht .hsl{margin:6px 0;padding:8px 10px;border-left:3px solid #30363d}.ht li{margin:5px 0}</style>"""


def main():
    import ringkasan as RK
    from aturan_hari_ini import cache_terbaru
    c = cache_terbaru(); ih = {x["t"]: x["c"] for x in json.load(open(os.path.join(c, "IHSG_15th.json"))) if x.get("c")}; kal = sorted(ih); kini = kal[-1]
    em = list(csv.DictReader(open(os.path.join(F, "daftar_emiten.csv"), encoding="utf-8"))); sek = {r["kode"]: r["sektor"] for r in em}; nama = {r["kode"]: r["nama"] for r in em}
    X = muat(c); S, L = pilih(X, sek, kini); y0 = int(kini[:4]) - 1; R = [r for r in (rapor(X, sek, kal, ih, y) for y in (y0 - 1, y0)) if r]
    des = kini[5:7] == "12"; tj, LT = (kini, L) if des else (max(t for t in kal if t[:4] == str(y0)), None)
    if LT is None:
        LT = pilih(X, sek, tj)[1]
    if len(LT) < 8:
        raise SystemExit("daftar terlalu sedikit, halaman tidak ditulis")
    bersih = f(S[k]["y"] if k in S else 0 for k in LT) * .9; kld = [0.0] * 12
    for k in LT:
        if k in S:
            for q, u in enumerate(S[k]["bl"]):
                kld[int(bulan(S[k]["m"], -q)[5:]) - 1] += u / S[k]["h"] / len(LT) * .9
    harga = [S[k]["h"] * 100 for k in LT if k in S]
    def baris(k):
        x = S.get(k)
        if not x:
            return (f'<b>{k}</b>', "tidak lagi ramai", "–", "–", "–")
        bl = ", ".join(BLN[i] for i in sorted({int(bulan(x["m"], -q)[5:]) - 1 for q, u in enumerate(x["bl"]) if u}))
        t = "" if not x["al"] else f'<br><span class="neg">{x["al"]}</span>'
        return (f'<a href="emiten/{k}.html"><b>{k}</b></a><br><span class="redup" style="font-size:12px">{e(nama.get(k, "")[:30])} · {SEK.get(sek.get(k), "lain")}</span>{t}', pc(x["y"]), pc(x["y12"]), bl or "–", "Rp" + rp(x["h"]))
    st_ = {k: ([1, f'memenuhi syarat, peringkat {x["r"]}'] if not x["al"] and x["r"] <= 40 else [0, x["al"] or f'peringkat {x["r"]}, di luar 40 teratas']) + [round(100 * x["y"], 1)] for k, x in S.items()}
    ket = "Tahun ini aturannya ditinjau akhir Desember, jadi daftar ini masih bisa bergeser sampai penutupan terakhir." if des else f"Daftar ini ditetapkan pada penutupan {tj} dan baru ditinjau lagi akhir Desember."
    O = [GAYA, '<div class="ht"><nav><a href="index.html">&#8592; beranda</a> · <a href="dividen.html">peringkat dividen</a></nav><h1>Hidup tenang dari dividen</h1>'
         f'<p class="redup">Data penutupan {kini}. Bagian ini berdiri sendiri, terpisah dari rapor pola.</p>',
         f'<div class="kotak analisa"><p><b>Dalam uji, bisa, asal modalnya cukup besar dan pengeluarannya kecil dibanding modal.</b> Selama 2010–2026, 20 saham menurut aturan di bawah memberi dividen bersih rata-rata <b>5% setahun</b> dari nilai modalnya (tahun biasa sekitar 4%, terendah 2,5%), dan modalnya tetap tumbuh. Nilainya juga pernah turun 41%.</p>'
         f'<p>Untuk daftar saat ini, perkiraannya <b>{pc(bersih)}</b> setahun sesudah pajak, jauh di atas rata-rata karena harga saham sedang rendah. Jangan menganggap angka setinggi itu akan bertahan.</p></div>',
         '<div class="isi"><a href="#saham">📋 Saham apa?</a><a href="#hasil">💰 Berapa penghasilannya?</a><a href="#waktu">⏳ Berapa lama?</a><a href="#ganti">🔁 Kapan berganti saham?</a><a href="#banding">⚖️ Dibanding deposito, obligasi, emas</a><a href="#batas">⚠️ Batas dan pajak</a></div>',
         f'<div class="kotak" id="saham"><h2>Saham apa?</h2><p>Aturannya memilih sendiri, bukan selera:</p><ol><li>Ramai: nilai transaksi hariannya minimal Rp1 miliar.</li><li>Bukan sepertiga saham yang geraknya paling liar.</li><li>Membayar dividen di masing-masing 3 tahun terakhir.</li><li>Diurutkan menurut <b>dividen hati-hati</b>: yang lebih kecil antara dividen setahun terakhir dan rata-rata 3 tahun.</li><li>Diambil 20 teratas, paling banyak 5 dari satu sektor, dengan modal sama rata.</li></ol><p>{ket}</p>'
         + tb(("Saham", "Dividen hati-hati", "Setahun terakhir", "Bulan ex", "Harga"), [baris(k) for k in LT])
         + f'<p class="redup">Persentase sebelum pajak. Satu lot dari setiap saham perlu sekitar Rp{rp(sum(harga) / 1e6)} juta. Supaya porsinya bisa sama rata, perlu sekitar Rp{rp(20 * max(harga) / 1e6)} juta. Daftar ini keluaran aturan yang sama bagi semua orang, bukan anjuran untuk Anda. Baca kartu tiap sahamnya dulu.</p></div>',
         '<div class="kotak" id="hasil"><h2>Berapa penghasilannya?</h2><div class="dua"><label>Modal (juta rupiah)<input id="md" type="number" inputmode="decimal" value="100"></label><label>Pajak dividen<select id="pj"><option value="0.9">10%, dividen dibelanjakan</option><option value="1">0%, dividen diinvestasikan lagi sesuai aturan</option></select></label></div><div id="hs"></div>'
         '<p>Dividen tidak datang tiap bulan. Bila pola setahun terakhir terulang, uangnya masuk kira-kira begini (menurut bulan ex; uangnya biasanya cair beberapa minggu sesudahnya):</p><div class="kol" id="kl"></div><div class="nb">' + "".join(f"<span>{b}</span>" for b in BLN) + '</div>'
         '<p><b>Sebaliknya: perlu modal berapa?</b></p><label>Kebutuhan per bulan (juta rupiah)<input id="kb" type="number" inputmode="decimal" value="5"></label><div id="hk"></div>'
         '<p class="redup">Seberapa tepat perkiraan ini? Dalam 17 tahun uji, dividen yang benar-benar diterima antara 0,82 dan 1,72 kali perkiraan, nilai tengahnya 1,14 kali. Tiap tahun 18 dari 100 saham memotong dividennya 30% atau lebih, dan 2 dari 100 berhenti membayar. Karena itu dipakai 20 saham.</p></div>',
         '<div class="kotak" id="waktu"><h2>Berapa lama?</h2><p>Dividen dibelanjakan semua, dihitung dari semua waktu mulai sejak akhir 2009:</p>'
         + tb(("Dipegang", "Nilai modal turun", "Tetap rugi walau dihitung dividennya", "Mengalahkan deposito", "Hasil terburuk"), (("1 tahun", "31%", "17%", "75%", "−29%"), ("3 tahun", "28%", "11%", "84%", "−7%"), ("<b>5 tahun</b>", "2%", "<b>0%</b>", "98%", "+2%"), ("10 tahun", "0%", "0%", "100%", "+101%")))
         + '<p><b>Jadi ukurannya minimal 5 tahun.</b> Uang yang mungkin dipakai sebelum itu tidak cocok untuk cara ini.</p><p><b>Dua tahap dalam uji:</b></p><ul><li><b>Mengumpulkan.</b> Dividen dibelikan saham lagi. Hasilnya 12,8% setahun, dibanding 7,5% untuk semua saham ramai.</li><li><b>Menikmati.</b> Dividen dibelanjakan. Nilai modal tetap naik 7,4% setahun, dan dividennya tumbuh dari 2,5 menjadi 31,8 per tahun untuk setiap 100 modal awal (2010 ke 2026).</li></ul>'
         '<p class="redup">Pada harga resmi BEI 2021–2026, yang memuat saham yang dihapus, hasilnya lebih rendah: 10,0% setahun bila ditanam lagi (semua saham 6,9%). Bila dibelanjakan, modalnya hanya naik 1,0% setahun. Jendela waktunya saling tumpang tindih, jadi buktinya lebih sedikit daripada kelihatannya.</p></div>',
         '<div class="kotak" id="ganti"><h2>Kapan berganti saham?</h2><p><b>Sekali setahun, pada akhir Desember.</b> Dalam uji, sekitar 4 dari 20 saham diganti tiap tahun. Sering berganti hanya menambah biaya.</p><ul><li><b>Tetap</b> bila masih memenuhi syarat 1–3 dan masih di 40 teratas.</li><li><b>Ganti</b> bila tidak membayar dividen setahun penuh, menjadi liar, menjadi sepi, atau keluar dari 40 teratas. Uangnya pindah ke saham teratas yang belum dimiliki.</li><li>Sesudah itu porsinya disamakan lagi.</li></ul>'
         '<label>Periksa saham yang sudah dipegang (tulis kodenya, pisahkan dengan spasi)<input id="pg" placeholder="mis. BBRI TLKM UNVR" autocapitalize="characters"></label><div id="hp"></div><p class="redup">Jawabannya hanya "menurut aturan ini", bukan perintah menjual. Aturan ini tidak tahu harga beli, pajak, dan kebutuhan Anda.</p></div>',
         '<div class="kotak" id="banding"><h2>Dibanding deposito, obligasi, emas, dan reksa dana</h2><p><b>Uji hidup tenang:</b> tiap tahun diambil 4% dari modal awal, dan jumlahnya naik mengikuti inflasi. Setelah 10 tahun, berapa nilai modal yang tersisa sesudah inflasi? (2010–2026)</p>'
         + tb(("Pilihan", "Hasil per tahun", "Pernah turun", "Daya beli modal utuh setelah 10 tahun", "Sisa terburuk"), (("Saham dividen (uji)", "+12,6%", "−36%", "96%", "99%"), ("Saham dividen (versi hati-hati)", "+7,8%", "−42%", "22%", "56%"), ("SBN ritel", "+5,9%", "0%", "0%", "71%"), ("Deposito", "+4,2%", "0%", "0%", "57%"), ("Emas", "+11,4%", "−28%", "44%", "60%"), ("IHSG dengan dividen", "+5,7%", "−41%", "11%", "60%"), ("<b>½ saham dividen, ½ SBN</b> (uji)", "+9,6%", "−19%", "63%", "90%"), ("½ saham dividen, ½ SBN (hati-hati)", "+7,2%", "−19%", "15%", "68%"), ("40% dividen, 40% SBN, 20% emas (uji)", "+10,3%", "−11%", "63%", "87%"), ("40/40/20 yang sama (hati-hati)", "+8,4%", "−11%", "26%", "69%")))
         + '<p class="redup">"Versi hati-hati" = hasil saham dividen sengaja dikurangi 4,4 poin per tahun, karena hasil uji jarang terulang penuh. "Daya beli modal utuh" = porsi waktu mulai yang sisa modalnya masih senilai semula.</p>'
         '<ul><li><b>Deposito dan SBN:</b> nilainya tidak bergoyang, tetapi jumlah rupiahnya tetap. Bila bunganya dibelanjakan semua, inflasi menggerogoti modalnya.</li><li><b>Saham dividen:</b> dividennya bisa tumbuh, tetapi bisa juga dipotong, dan nilai modalnya bergoyang keras.</li><li><b>Emas:</b> tidak memberi penghasilan sama sekali, jadi harus dijual sedikit demi sedikit. Hasil bagusnya datang dari masa harga emas naik sangat besar.</li><li><b>Campuran:</b> turunnya jauh lebih dangkal, dan ini biasanya lebih mudah dijalani.</li></ul>'
         '<p><b>Reksa dana</b> tidak bisa saya simulasikan karena data harian lengkapnya tidak saya punya. Angka rata-rata per tahun yang saya temukan di berita:</p>'
         + tb(("Tahun", "Pasar uang", "Pendapatan tetap", "Saham"), (("2020", "–", "+9,0%", "−10,3%"), ("2021", "+3,3%", "+2,3%", "–"), ("2022 (s.d. 29 Des)", "+2,7%", "+1,4%", "–"), ("2025", "+4,7%", "+7,2%", "+20,8%"), ("2026 (s.d. akhir April)", "+1,3%", "−0,3%", "−5,3%")))
         + '<p class="redup">Sumber: data Infovesta yang dikutip <a href="https://investasi.kontan.co.id/news/kinerja-portofolio-investasi-2022-lebih-rendah-dibandingkan-tahun-2021">Kontan (2021–2022)</a>, <a href="https://id.tradingview.com/news/kontan:a5ac1a04887ea:0/">Kontan (2025)</a>, <a href="https://id.tradingview.com/news/kontan:1996b38d387ea:0/">Kontan (2026)</a>, serta <a href="https://investasi.kontan.co.id/news/kinerja-reksadana-pendapatan-tetap-tertinggi-tahun-lalu-reksadana-saham-terjeblok">Kontan</a> dan <a href="https://market.bisnis.com/read/20210105/92/1338838/dear-investor-ini-jenis-reksa-dana-paling-cuan-sepanjang-2020">Bisnis.com</a> (2020). Tahun 2023–2024 tidak saya temukan. Jenis indeksnya tidak selalu sama antar tahun.</p>'
         '<p><b>Penghasilan setahun pada bunga sekarang</b>, untuk modal yang Anda isi di atas. Bunganya bisa diubah:</p><div class="dua"><label>Bunga deposito (% setahun)<input id="bd" type="number" step="any" inputmode="decimal" value="3"></label><label>Kupon SBN ritel (% setahun)<input id="bs" type="number" step="any" inputmode="decimal" value="7.45"></label></div><div id="hb"></div>'
         '<p class="redup">Isian awal per Desember 2026: deposito bank besar <a href="https://www.fortuneidn.com/finance/daftar-bunga-deposito-bank-desember-2026-d7w02-00-yyq45-52m6v0">sekitar 3%</a> (bunga di atas batas LPS 4,25% tidak dijamin), dan perkiraan kupon sukuk tabungan <a href="https://www.industry.co.id/read/161078/sbn-hari-ini-22-desember-2026-yield-1-tahun-7-78-kupon-st017-berpotensi-7-45">7,45%</a>. Pajak bunga deposito 20%, pajak kupon 10%. Dalam simulasi di atas, bunga deposito dan SBN diperkirakan dari BI Rate.</p></div>',
         '<div class="kotak" id="batas"><h2>Batas dan pajak</h2><ul><li><b>Data Yahoo tidak memuat saham yang sudah dihapus,</b> jadi hasil 2010–2026 terlalu bagus.</li><li><b>Aturan pertama saya sempat saya nyatakan gagal karena salah hitung.</b> Sesudah dibetulkan hasilnya cukup baik, tetapi modalnya tidak tumbuh di BEI 2021–2026. Aturan kedua inilah yang dipakai.</li><li><b>Pemilihannya dipengaruhi hasil yang sudah terlihat di Indonesia.</b> Karena itu hakimnya bursa lain: aturan ini mengalahkan rata-rata saham di 6 dari 7 bursa, dengan selisih rata-rata 3,8 poin setahun.</li><li><b>Banyak saham komoditas dan bank.</b> Dividen batu bara 2022–2024 luar biasa besar. Tanpa saham batu bara, hasilnya masih 11,9% setahun.</li></ul>'
         '<p><b>Pajak.</b> Dividen dalam negeri untuk orang pribadi <a href="https://ortax.org/ikuti-cara-berikut-ini-agar-dividen-bebas-pajak-final">kena 10% dan disetor sendiri</a>. Bisa bebas bila diinvestasikan lagi di Indonesia selama 3 tahun pajak dan dilaporkan. Untuk dividen 2026, <a href="https://news.ddtc.co.id/berita/nasional/1825128/terima-dividen-sepanjang-2026-penuhi-ketentuan-ini-agar-bebas-pajak">batasnya 31 Maret 2027</a>. Periksa aturan terbaru di DJP.</p>'
         + ('<p><b>Rapor daftar tiap akhir tahun, dihitung otomatis:</b></p>' + tb(("Daftar dari", "Perubahan harga", "Dividen bersih", "Jumlah", "IHSG tanpa dividen"), [(r[4], pc(r[0]), pc(r[1]), pc(r[0] + r[1]), pc(r[2])) for r in R]) if R else "")
         + '<p class="redup">Rapor memakai aturan yang dikunci 26 Desember 2026, jadi baru daftar akhir Desember 2026 yang benar-benar diuji ke depan. Belum dipotong biaya.</p><p><b>Ini bahan belajar, bukan nasihat investasi, dan pembuatnya bukan penasihat berlisensi.</b> Untuk uang pensiun atau uang hidup, bicarakan dulu dengan perencana keuangan berizin OJK.</p></div></div>',
         f'<script>var Y={bersih / .9:.5f},K={json.dumps([round(x / .9, 5) for x in kld])},ST={json.dumps(st_)};' + r"""
(function(){var $=function(i){return document.getElementById(i)},n=function(i){return Math.max(0,parseFloat(String($(i).value).replace(',','.'))||0)};
function r(j){return j>=1000?'Rp'+(j/1000).toLocaleString('id-ID',{maximumFractionDigits:2})+' miliar':j>=1?'Rp'+j.toLocaleString('id-ID',{maximumFractionDigits:1})+' juta':'Rp'+Math.round(j*1000).toLocaleString('id-ID')+' ribu'}
function t(h,b){return '<div class="gulir"><table class="at"><tr>'+h.map(function(x,i){return '<th'+(i?'':' class="ki"')+'>'+x+'</th>'}).join('')+'</tr>'+b.map(function(a){return '<tr>'+a.map(function(x,i){return '<td'+(i?'':' class="ki"')+'>'+x+'</td>'}).join('')+'</tr>'}).join('')+'</table></div>'}
function hitung(){var m=n('md'),p=parseFloat($('pj').value),b=function(nm,y){return [nm,r(m*y),r(m*y/12)]},W=.05/.9*p;
$('hs').innerHTML=t(['Keadaan','Setahun','Rata-rata sebulan'],[b('Bila seperti perkiraan sekarang',Y*p),b('Bila meleset seperti tahun terburuk (0,82 kali)',Y*p*.82),b('<b>Bila kembali ke rata-rata 2010–2026</b>',W)]);
var M=Math.max.apply(null,K);$('kl').innerHTML=K.map(function(x){return '<span style="height:'+(M?Math.max(2,100*x/M):2)+'%" title="'+r(m*x*p)+'"></span>'}).join('');
var k=n('kb')*12;$('hk').innerHTML=t(['Bila hasil bersihnya','Modal yang diperlukan'],[['5% setahun (rata-rata 2010–2026)',r(k/.05)],['<b>4% setahun</b> (lebih aman, ada sisa untuk melawan inflasi)','<b>'+r(k/.04)+'</b>']]);
$('hb').innerHTML=t(['Pilihan','Setahun, bersih','Bila bunga atau dividennya dibelanjakan semua'],[['Deposito',r(m*n('bd')/100*.8),'modal tetap, daya beli turun'],['SBN ritel',r(m*n('bs')/100*.9),'modal tetap, daya beli turun'],['Saham dividen, rata-rata 2010–2026',r(m*W),'modal bisa naik atau turun besar'],['Emas','tidak ada','harus dijual sedikit-sedikit']]);
var q=$('pg').value.toUpperCase().split(/[^A-Z]+/).filter(Boolean);$('hp').innerHTML=q.map(function(k){var s=ST[k];return '<div class="hsl" style="border-color:'+(s&&s[0]?'#3fb950':'#d29922')+'"><b>'+k+'</b>: '+(s?(s[0]?'tetap':'ganti pada tinjauan berikutnya')+' menurut aturan ('+s[1]+'; dividen hati-hati '+String(s[2]).replace('.',',')+'%)':'tidak ada di data: sepi, terlalu baru, atau kodenya salah')+'</div>'}).join('')}
['md','pj','kb','bd','bs','pg'].forEach(function(i){$(i).addEventListener('input',hitung);$(i).addEventListener('change',hitung)});hitung()})();</script>"""]
    with open(os.path.join(H, "hidup_tenang.html"), "w", encoding="utf-8") as g:
        g.write(RK.halaman("Hidup tenang dari dividen", "".join(O)))
    print(f"Hidup tenang: {len(LT)} saham ({tj}), dividen hati-hati bersih {pc(bersih)}; {' '.join(LT)}; rapor {[(r[4], round(100 * r[0], 1), round(100 * r[1], 1), round(100 * r[2], 1)) for r in R]}")


if __name__ == "__main__":
    main()
