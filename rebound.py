"""
POTENSI REBOUND TEKNIKAL jangka pendek (pengguna 20 Des 2026): saham yang jatuh terlalu dalam terlalu cepat
(jenuh jual) sering memantul sedikit dalam hari-minggu. Diuji mundur 15 tahun sebelum ditampilkan.

Ukuran jenuh (semua dalam satuan gejolak harian saham itu sendiri, sig = simpangan baku return 60 hari):
  - ma20z = (harga / MA20 - 1) / sig        : seberapa jauh di bawah rata-rata 20 hari
  - z5    = return 5 hari / (sig x akar 5)   : seberapa tajam jatuhnya seminggu terakhir
  - RSI 2 hari (ditampilkan saja), kapitulasi = hari turun > 2 sig dengan volume > 3x median 20 hari
Status:
  - "kuat"  : ma20z < -2,5 DAN z5 < -2   (jenuh jual kuat)
  - "jenuh" : ma20z < -2   ATAU z5 < -2  (jenuh jual)
  - "beli"  : RSI 2 hari > 95 (jenuh beli jangka pendek; sisi sebaliknya, ditampilkan sebagai catatan)
Fase tren: di atas MA200 / di bawah MA200 0..-20% / di bawah MA200 lebih dari -20% (pisau jatuh).

Uji mundur: tiap hari bursa, saham dengan transaksi median 60 hari >= Rp1 M; satu kejadian per saham per status lalu jeda
10 hari bursa; masuk di harga BUKA hari berikutnya, hasil 5/10/20 hari bursa dibanding median semua saham
(definisi sama) pada tanggal yang sama. Saham = yang punya kartu hari ini (bias selamat: saham delisting tidak ikut).
Hasil eksplorasi 20 Des: efek nyata tetapi kecil (+0,5..1% dalam 10 hari, menang 53-56%), paling jelas pada
jenuh kuat di atas MA200; biaya beli+jual ±0,4% memakan sebagian besar. Pisau jatuh (< -20% dari MA200) lemah.
Keluaran: kotak <!--REBOUND--> di kartu, halaman hasil/rebound.html, data jelajah rb/rz.
Alat belajar, bukan nasihat investasi.
"""
import bisect
import glob
import json
import math
import os
import statistics
from concurrent.futures import ThreadPoolExecutor

import ringkasan as RK
import saham_ihsg as S
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
HS = (5, 10, 20)
JEDA = 10
MIN_NILAI = 1e9
BIAYA = 0.004            # perkiraan biaya beli + jual (fee broker + pajak jual), tanpa selisih harga
FASE = [("atas", "di atas MA200 (koreksi dalam tren naik)"), ("ringan", "di bawah MA200 sampai -20%"),
        ("dalam", "di bawah MA200 lebih dari -20% (pisau jatuh)")]
STATUS = {"kuat": "Jenuh jual kuat", "jenuh": "Jenuh jual", "beli": "Jenuh beli jangka pendek"}


def fase(m2):
    return "atas" if m2 > 0 else "ringan" if m2 > -0.2 else "dalam"


def status(x):
    if x["ma20"] < -2.5 and x["z5"] < -2:
        return "kuat"
    if x["ma20"] < -2 or x["z5"] < -2:
        return "jenuh"
    if x["r2"] is not None and x["r2"] > 95:
        return "beli"
    return None


def fitur(b):
    """Fitur harian (rolling, O(n)). Hanya hari i >= 260 dengan data lengkap."""
    n = len(b)
    c = [x["c"] for x in b]
    r2 = S.rsi(c, 2)
    lr = [0.0] + [math.log(c[i] / c[i - 1]) if c[i] and c[i - 1] else 0.0 for i in range(1, n)]
    out = [None] * n
    s1 = s2 = 0.0
    m20 = m200 = 0.0
    nilai, vol = [], []           # jendela terurut
    for i in range(n):
        s1 += lr[i]; s2 += lr[i] ** 2
        m20 += c[i]; m200 += c[i]
        bisect.insort(nilai, c[i] * b[i]["v"]); bisect.insort(vol, b[i]["v"])
        if i >= 60:
            s1 -= lr[i - 60]; s2 -= lr[i - 60] ** 2
            nilai.pop(bisect.bisect_left(nilai, c[i - 60] * b[i - 60]["v"]))
        if i >= 20:
            m20 -= c[i - 20]
            vol.pop(bisect.bisect_left(vol, b[i - 20]["v"]))
        if i >= 200:
            m200 -= c[i - 200]
        if i < 260 or not c[i] or not c[i - 1] or not c[i - 5]:
            continue
        sig = math.sqrt(max(s2 / 60 - (s1 / 60) ** 2, 0)) or 1e-9
        v20 = vol[len(vol) // 2] or 1
        out[i] = {"t": b[i]["t"], "c": c[i], "r1": lr[i], "r2": r2[i], "sig": sig, "ma20v": m20 / 20,
                  "ma20": (c[i] / (m20 / 20) - 1) / sig, "z5": math.log(c[i] / c[i - 5]) / (sig * math.sqrt(5)),
                  "z1": lr[i] / sig, "vk": b[i]["v"] / v20, "ma200": c[i] / (m200 / 200) - 1,
                  "med": nilai[len(nilai) // 2], "v": b[i]["v"]}
        fw = {}
        for h in HS:
            if i + h < n and b[i + 1]["o"]:
                fw[h] = c[i + h] / b[i + 1]["o"] - 1
        out[i]["fw"] = fw
    return out


def layak(x):
    return x and x["med"] >= MIN_NILAI and x["v"] > 0 and abs(x["r1"]) < 0.35


def siap(arg):
    cache, k = arg
    try:
        return k, fitur(U.muat(cache, k))
    except Exception:
        return k, None


def uji(data):
    per_t = {}
    for xs in data.values():
        for x in xs:
            if layak(x):
                for h, v in x["fw"].items():
                    per_t.setdefault((x["t"], h), []).append(v)
    med = {key: statistics.median(v) for key, v in per_t.items()}
    ev = {}
    for xs in data.values():
        last = {}                   # jeda per status: jenuh yang mendalam menjadi "kuat" tetap dihitung
        for i, x in enumerate(xs):
            if not layak(x):
                continue
            st = status(x)
            if st is None or i - last.get(st, -99) < JEDA:
                continue
            last[st] = i
            g = (st, fase(x["ma200"]) if st != "beli" else ("atas" if x["ma200"] > 0 else "bawah"))
            for h, v in x["fw"].items():
                if (x["t"], h) in med:
                    ev.setdefault((g, h), []).append((x["t"].year, v - med[(x["t"], h)], v))
    hasil = {}
    for (g, h), xs in ev.items():
        if len(xs) < 30:
            continue
        lebih = [e for _, e, _ in xs]
        mentah = sorted(r for _, _, r in xs)
        awal = [e for y, e, _ in xs if y < 2019]
        akhir = [e for y, e, _ in xs if y >= 2019]
        hasil[(g, h)] = {"n": len(xs), "lebih": statistics.median(lebih), "rata": statistics.mean(lebih),
                         "menang": sum(1 for e in lebih if e > 0) / len(xs),
                         "p10": mentah[len(mentah) // 10], "p25": mentah[len(mentah) // 4],
                         "p50": mentah[len(mentah) // 2], "p75": mentah[3 * len(mentah) // 4],
                         "awal": statistics.median(awal) if len(awal) >= 20 else None,
                         "akhir": statistics.median(akhir) if len(akhir) >= 20 else None}
    return hasil


def vonis(x):
    """Label jujur dari hasil 10 hari bursa."""
    if not x:
        return "data kurang", "#8b949e"
    stabil = (x["awal"] is None or x["awal"] > 0) and (x["akhir"] is None or x["akhir"] > 0)
    if x["lebih"] >= 0.005 and x["menang"] >= 0.53 and stabil:
        return "terbukti (efek kecil)", "#3fb950"
    if x["lebih"] > 0.001 and stabil:
        return "tipis (habis dimakan biaya)", "#d29922"
    if x["lebih"] < -0.001:
        return "cenderung tertinggal", "#f85149"
    return "tidak terbukti", "#f85149"


def pc(v):
    return RK.pct(100 * v)


def baris_uji(hasil, g, judul):
    sel = ""
    for h in HS:
        x = hasil.get((g, h))
        sel += (f"<td><b>{pc(x['lebih'])}</b><div class='kecil2'>menang {100 * x['menang']:.0f}%</div></td>" if x else "<td>–</td>")
    x10 = hasil.get((g, 10))
    vn, w = vonis(x10)
    stab = (f"{pc(x10['awal']) if x10['awal'] is not None else '–'} / {pc(x10['akhir']) if x10['akhir'] is not None else '–'}"
            if x10 else "–")
    return (f"<tr><td class='kiri'>{judul}</td><td>{x10['n'] if x10 else 0}</td>{sel}<td>{stab}</td>"
            f"<td style='color:{w}'><b>{vn}</b></td></tr>")


KEPALA = ("<tr><th class='kiri'>Kelompok</th><th>Kejadian</th><th>5 hari</th><th>10 hari</th><th>20 hari</th>"
          "<th>10 hari: 2011-18 / 2019-26</th><th>Vonis (10 hari)</th></tr>")


def tabel_uji(hasil):
    r = ""
    for st in ("kuat", "jenuh"):
        for f, nf in FASE:
            r += baris_uji(hasil, (st, f), f"{STATUS[st]} · {nf}")
    for f, nf in (("atas", "di atas MA200"), ("bawah", "di bawah MA200")):
        r += baris_uji(hasil, ("beli", f), f"{STATUS['beli']} (RSI 2 hari &gt; 95) · {nf}")
    return f"<div class='gulir'><table class='kpi'>{KEPALA}{r}</table></div>"


def kotak(k, x, hasil):
    st = status(x)
    f = fase(x["ma200"])
    meter = (f"RSI 2 hari <b>{x['r2']:.0f}</b> · harga {x['ma20']:+.1f}σ dari MA20 · gerak 5 hari {x['z5']:+.1f}σ · "
             f"{'di atas' if x['ma200'] > 0 else 'di bawah'} MA200 ({pc(x['ma200'])})").replace(".", ",")
    kap = x["z1"] < -2 and x["vk"] > 3
    if st in ("kuat", "jenuh"):
        g = (st, f)
        h = hasil.get((g, 10))
        vn, w = vonis(h)
        isi = (f"<p><b style='color:{w}'>{STATUS[st]}</b> · fase {dict(FASE)[f]}. Vonis uji untuk kelompok ini: "
               f"<b style='color:{w}'>{vn}</b>.</p>")
        if h:
            lo, hi, buruk = x["c"] * (1 + h["p25"]), x["c"] * (1 + h["p75"]), h["p10"]
            isi += (f"<ul class='akar'><li>Dari <b>{h['n']}</b> kejadian serupa sejak 2011, 10 hari bursa kemudian (masuk di harga buka besoknya) "
                    f"median <b>{pc(h['lebih'])}</b> dibanding saham biasa, menang {100 * h['menang']:.0f}%.</li>"
                    f"<li>Hasil biasa (tengah 50%): {pc(h['p25'])} s/d {pc(h['p75'])}, kira-kira Rp{RK.ribu(lo)}–Rp{RK.ribu(hi)} dari harga sekarang. "
                    f"1 dari 10 kejadian justru turun {pc(buruk)} atau lebih.</li>"
                    + (f"<li>Biaya beli + jual ±{100 * BIAYA:.1f}% sudah memakan sebagian besar keunggulan ini.</li>".replace(".", ",")
                       if h["lebih"] > 0 else "<li>Rata-rata kelompok ini malah tertinggal dari saham biasa: tidak ada alasan rebound di sini.</li>")
                    + "</ul>")
        if f == "dalam":
            isi += ("<p class='redup'>Harga sudah jauh di bawah MA200: di uji, pantulan di fase ini paling lemah. Yang jatuh dalam "
                    "tren turun sering terus jatuh (momentum, lihat kotak Suasana).</p>")
    else:
        batas = x["ma20v"] * (1 - 2 * x["sig"])
        isi = (f"<p>Tidak sedang jenuh jual. Masuk wilayah jenuh jual bila harga ditutup sekitar ≤ <b>Rp{RK.ribu(batas)}</b> "
               f"(2σ di bawah MA20; batas bergeser tiap hari) atau jatuh tajam lebih dari 2σ dalam 5 hari.</p>")
        if st == "beli":
            hb = hasil.get((("beli", "atas" if x["ma200"] > 0 else "bawah"), 5))
            isi += (f"<p><b style='color:#d29922'>Jenuh beli jangka pendek</b> (RSI 2 hari &gt; 95)."
                    + (f" Di uji, 5 hari kemudian median {pc(hb['lebih'])} dibanding saham biasa (menang {100 * hb['menang']:.0f}%): "
                       "sering istirahat sebentar, tetapi efeknya kecil, bukan alasan menjual." if hb else "") + "</p>")
    if kap:
        isi += "<p class='redup'>Hari ini tampak kapitulasi: turun tajam dengan volume lebih dari 3x biasa.</p>"
    return f"""<div class="kotak" id="rebound"><h4>Potensi rebound teknikal (jangka pendek, 1-4 minggu)</h4>
<p class="redup">{meter}</p>
{isi}
<p class="redup">Rebound teknikal = pantulan singkat setelah jatuh terlalu dalam terlalu cepat. Ini permainan jangka pendek dengan efek kecil;
bukan tanda dasar harga jangka panjang. Untuk jangka menengah, saham yang sangat lemah cenderung tetap lemah (kotak Suasana).
Uji dan daftar hari ini: <a href="../rebound.html">halaman rebound teknikal</a>. Alat belajar, bukan nasihat investasi.</p></div>"""


def main():
    cache = U.folder_cache()
    kartu = [p for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")) if not p.endswith("index.html")]
    kode = sorted(os.path.basename(p)[:-5] for p in kartu)
    with ThreadPoolExecutor(6) as ex:
        data = {k: [x for x in v if x] for k, v in ex.map(siap, [(cache, k) for k in kode]) if v}
    hasil = uji(data)
    for (g, h), x in sorted(hasil.items()):
        if h == 10:
            print(f"Rebound uji {g}: n={x['n']} lebih {100 * x['lebih']:+.2f}% menang {100 * x['menang']:.0f}% -> {vonis(x)[0]}")
    kini = {k: xs[-1] for k, xs in data.items() if xs}
    n = 0
    for p in kartu:
        k = os.path.basename(p)[:-5]
        with open(p, encoding="utf-8") as f:
            s = f.read()
        if "<!--REBOUND-->" not in s:
            continue
        s = s.replace("<!--REBOUND-->", kotak(k, kini[k], hasil) if k in kini else "")
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
        n += 1
    print(f"Kotak rebound ditempel ke {n} kartu.")
    tulis_halaman(kini, hasil)
    tempel_jelajah(kini)


def tulis_halaman(kini, hasil):
    nama = {}
    p = os.path.join(FOLDER, "daftar_emiten.csv")
    if os.path.exists(p):
        import csv
        with open(p, encoding="utf-8") as f:
            nama = {r["kode"]: r["nama"] for r in csv.DictReader(f)}
    urut_fase = {"atas": 0, "ringan": 1, "dalam": 2}
    jual = sorted((k for k, x in kini.items() if status(x) in ("kuat", "jenuh")),
                  key=lambda k: (status(kini[k]) != "kuat", urut_fase[fase(kini[k]["ma200"])], kini[k]["ma20"]))
    beli = sorted((k for k, x in kini.items() if status(x) == "beli"), key=lambda k: -kini[k]["r2"])
    t_kini = max(x["t"] for x in kini.values())
    baris = ""
    for k in jual:
        x = kini[k]
        st, f = status(x), fase(x["ma200"])
        vn, w = vonis(hasil.get(((st, f), 10)))
        s20 = f"{x['ma20']:+.1f}σ".replace(".", ",")
        s5 = f"{x['z5']:+.1f}σ".replace(".", ",")
        baris += (f"<tr><td class='kiri'><a href='emiten/{k}.html'><b>{k}</b></a><div class='kecil2'>{RK.e(nama.get(k, ''))}</div></td>"
                  f"<td>Rp{RK.ribu(x['c'])}</td><td>{STATUS[st]}</td><td>{s20}</td><td>{s5}</td>"
                  f"<td>{x['r2']:.0f}</td><td>{pc(x['ma200'])}</td><td style='color:{w}'>{vn}</td>"
                  f"<td>{'ya' if x['z1'] < -2 and x['vk'] > 3 else ''}</td></tr>")
    n_terbaik = sum(1 for k in jual if status(kini[k]) == "kuat" and kini[k]["ma200"] > 0)
    kb = ", ".join(f"<a href='emiten/{k}.html'>{k}</a>" for k in beli) or "tidak ada"
    xk = hasil.get((("kuat", "atas"), 10))
    ring = (f"Kelompok paling jelas, <b>jenuh jual kuat di atas MA200</b>: 10 hari bursa kemudian median <b>{pc(xk['lebih'])}</b> "
            f"dibanding saham biasa, menang {100 * xk['menang']:.0f}% dari {xk['n']} kejadian." if xk else "")
    isi = f"""<nav><a href="index.html">&#8592; beranda</a> · <a href="emiten/index.html">semua saham</a> · <a href="uji_backtest.html">uji mundur</a></nav>
<h1>Potensi rebound teknikal (jangka pendek)</h1>
<p class="redup">Data {t_kini.strftime('%d-%m-%Y')} · {len(kini)} saham. Hari ini {len(jual)} saham jenuh jual, {len(beli)} jenuh beli jangka pendek.</p>
<div class="kotak analisa"><h4>Kesimpulan uji (jujur)</h4><ul class="akar">
<li><b>Rebound teknikal itu nyata, tetapi kecil.</b> {ring}</li>
<li>Biaya beli + jual ±0,4% memakan sebagian besar keunggulan. Ini bukan mesin uang; paling berguna untuk <b>memilih waktu masuk</b>
saham yang memang sudah ingin dibeli karena alasan lain (fundamental, bemo), bukan untuk mengejar pantulan.</li>
<li>Pantulan paling sering pada saham yang <b>masih dalam tren naik</b> (di atas MA200) dan sedang dijual panik sesaat.
Saham yang sudah jauh di bawah MA200 (&gt; 20%) memantul paling lemah: pisau jatuh.</li>
<li>Efeknya melemah di 2019-2026 dibanding 2011-2018 (pasar makin efisien atau kebetulan). Jenuh beli jangka pendek hanya sedikit
tertinggal (±0,2% dalam 5 hari): bukan alasan menjual.</li>
<li>Jangka menengah (3-12 bulan) polanya berbalik menjadi <b>momentum</b>: yang jenuh jual cenderung tetap tertinggal (kotak Suasana per saham).</li></ul></div>
<div class="kotak"><h4>Cara mengukur</h4><ul class="akar">
<li><b>Jarak dari MA20</b> dalam satuan gejolak harian saham itu (σ, simpangan baku return 60 hari): -2σ = jauh di bawah rata-rata 20 hari.</li>
<li><b>Jatuh 5 hari</b> dalam σ×√5. <b>Jenuh jual</b> = salah satu di bawah -2; <b>jenuh jual kuat</b> = MA20 di bawah -2,5σ <i>dan</i> jatuh 5 hari di bawah -2σ.</li>
<li><b>Jenuh beli jangka pendek</b> = RSI 2 hari di atas 95. Kapitulasi = turun lebih dari 2σ dengan volume lebih dari 3x biasa (dicatat, tidak dipakai menilai).</li>
<li>Uji: tiap hari bursa sejak 2012, saham dengan transaksi ≥ Rp1 M/hari, satu kejadian per saham lalu jeda 10 hari, masuk di harga buka besoknya,
dibanding median semua saham pada tanggal sama. Saham delisting tidak ikut (bias selamat).</li></ul></div>
<div class="kotak" id="uji"><h4>Hasil uji mundur: selisih median vs saham biasa</h4>{tabel_uji(hasil)}
<p class="redup">Vonis: terbukti = 10 hari ≥ +0,5%, menang ≥ 53%, positif di kedua periode. Angka belum dikurangi biaya.</p></div>
<div class="kotak" id="daftar"><h4>Jenuh jual hari ini ({len(jual)} saham)</h4>
<p><b>Kelompok yang lolos uji (jenuh jual kuat di atas MA200) hari ini: {n_terbaik} saham.</b>{" Yang lain di daftar ini belum terbukti memantul (lihat kolom Vonis)." if jual else ""}</p>
<p class="redup">Urut: jenuh kuat dulu, lalu fase tren (di atas MA200 lebih dulu), lalu yang paling jauh dari MA20.
Saring di jelajah: <a href="emiten/index.html#fr=terbaik&amp;u=rz%2B">jenuh kuat di atas MA200</a> · <a href="emiten/index.html#fr=jual&amp;u=rz%2B">semua jenuh jual</a>.</p>
<div class="gulir"><table class="kpi"><tr><th class="kiri">Saham</th><th>Harga</th><th>Status</th><th>vs MA20</th><th>Jatuh 5 hari</th>
<th>RSI 2</th><th>vs MA200</th><th>Vonis kelompok</th><th>Kapitulasi</th></tr>{baris}</table></div>
<p class="redup">Jenuh beli jangka pendek hari ini: {kb}.</p></div>
<p class="redup">Saya bukan penasihat berlisensi; ini keluaran aturan yang sama untuk semua saham. Alat belajar, bukan nasihat investasi.</p>"""
    gaya = "<style>a{color:#58a6ff}.kpi td.kiri,.kpi td.kiri *{text-align:left}</style>"
    with open(os.path.join(HASIL, "rebound.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Potensi rebound teknikal", gaya + isi))
    print(f"hasil/rebound.html: {len(jual)} jenuh jual, {len(beli)} jenuh beli.")


def tempel_jelajah(kini):
    p = os.path.join(HASIL, "emiten", "index.html")
    if not os.path.exists(p):
        return
    with open(p, encoding="utf-8") as f:
        s = f.read()
    a = s.find("<script>var DATA=")
    b = s.find(";</script>", a)
    if a < 0 or b < 0:
        return
    xs = json.loads(s[a + len("<script>var DATA="):b])
    for d in xs:
        x = kini.get(d["k"])
        d["rb"] = status(x) if x else None
        d["rz"] = round(x["ma20"], 1) if x else None
        if x and d.get("tr") is None:
            d["tr"] = round(100 * x["ma200"], 1)
    s = s[:a] + "<script>var DATA=" + json.dumps(xs, ensure_ascii=False).replace("</", "<\\/") + s[b:]
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)
    print(f"Penjelajah: status rebound diisi untuk {sum(1 for d in xs if d['rb'])} saham.")


if __name__ == "__main__":
    main()
