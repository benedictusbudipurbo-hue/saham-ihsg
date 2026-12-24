"""
Panduan Investasi IHSG: gambaran sejarah 15 tahun yang sistematis + arah per saham.

Dibuat oleh laporan_ihsg.py (fungsi tulis_panduan) setelah semua saham dianalisa,
menjadi hasil/panduan_YYYY-MM-DD.html. Isinya:
  1. Sejarah pasar (IHSG 15 tahun): kinerja tahunan, setiap kejatuhan >= 20%
     (seberapa dalam, berapa lama, berapa lama pulih), peluang untung menurut lama
     menyimpan, simulasi menabung rutin (DCA), dan fase pasar sekarang.
  2. Sejarah per sektor dan per karakter saham (pertumbuhan tahunan 10 tahun).
  3. Pelajaran yang dihitung dari data di atas.
  4. Arah per saham menurut aturan yang tetap (pohon keputusan), dikelompokkan.
  5. Aturan portofolio dan jadwal tinjauan.

PENTING: alat belajar, bukan nasihat investasi. "Arah" = hasil aturan tertulis
yang bisa diperiksa, bukan ramalan. Harga Yahoo belum termasuk dividen, dan hanya
saham yang masih tercatat yang punya data (bias penyintas), jadi angka sejarah
sedikit lebih bagus dari kenyataan.
"""
import html
import json
import math
import os
import statistics
import urllib.request
from datetime import date, datetime

import sektor as K

FOLDER = os.path.dirname(os.path.abspath(__file__))
NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


# ---------------------------------------------------------------- data IHSG
def ihsg_15th():
    folder = os.path.join(FOLDER, "cache", date.today().isoformat())
    os.makedirs(folder, exist_ok=True)
    berkas = os.path.join(folder, "IHSG_15th.json")
    if os.path.exists(berkas):
        with open(berkas, encoding="utf-8") as f:
            b = json.load(f)
    else:
        req = urllib.request.Request(
            "https://query1.finance.yahoo.com/v8/finance/chart/%5EJKSE?range=15y&interval=1d",
            headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.load(r)["chart"]["result"][0]
        q = d["indicators"]["quote"][0]
        b = [{"t": datetime.fromtimestamp(t).date().isoformat(), "c": c, "h": h or c, "l": l or c}
             for t, c, h, l in zip(d["timestamp"], q["close"], q["high"], q["low"]) if c]
        with open(berkas, "w", encoding="utf-8") as f:
            json.dump(b, f)
    for r in b:
        r["t"] = date.fromisoformat(r["t"]) if isinstance(r["t"], str) else r["t"]
    return b


def bln(d):
    return f"{NAMA_BULAN[d.month - 1]} {d.year}"


def bulan_antara(a, z):
    return round((z - a).days / 30.44)


def episode_turun(b, batas=20):
    """Setiap kejatuhan >= batas% dari puncak: dalam, lama turun, lama pulih."""
    hasil, puncak_i, ep = [], 0, None
    for i, r in enumerate(b):
        if r["c"] >= b[puncak_i]["c"]:
            if ep:
                ep["pulih_t"] = r["t"]
                hasil.append(ep)
                ep = None
            puncak_i = i
            continue
        dd = 100 * (r["c"] / b[puncak_i]["c"] - 1)
        if dd <= -batas and not ep:
            ep = {"puncak_t": b[puncak_i]["t"], "puncak": b[puncak_i]["c"], "dasar_t": r["t"],
                  "dasar": r["c"], "dalam": dd, "pulih_t": None}
        if ep and r["c"] < ep["dasar"]:
            ep.update(dasar_t=r["t"], dasar=r["c"], dalam=dd)
    if ep:
        hasil.append(ep)
    for e in hasil:
        e["bulan_turun"] = bulan_antara(e["puncak_t"], e["dasar_t"])
        e["bulan_pulih"] = bulan_antara(e["dasar_t"], e["pulih_t"]) if e["pulih_t"] else None
    return hasil


def kinerja_tahunan(b):
    akhir, n = {}, {}
    for r in b:
        akhir[r["t"].year] = r["c"]
        n[r["t"].year] = n.get(r["t"].year, 0) + 1
    th = sorted(akhir)
    out = []
    for y0, y in zip(th, th[1:]):
        out.append({"tahun": y, "r": 100 * (akhir[y] / akhir[y0] - 1),
                    "jalan": y == date.today().year})
    return out


def peluang_tahan(b):
    """Untuk setiap hari di sejarah: bila beli hari itu dan simpan N tahun, untung?"""
    out = []
    for th, n in ((1, 250), (3, 750), (5, 1250), (10, 2500)):
        r = [b[i + n]["c"] / b[i]["c"] - 1 for i in range(0, len(b) - n, 5)]
        if len(r) < 20:
            continue
        tahunan = [100 * ((1 + x) ** (1 / th) - 1) for x in r]
        out.append({"tahun": th, "untung": 100 * sum(1 for x in r if x > 0) / len(r),
                    "median": statistics.median(tahunan), "terburuk": min(tahunan),
                    "terbaik": max(tahunan), "n": len(r)})
    return out


def dca(b, tahun=5, setor=1_000_000):
    """Menabung Rp 1 juta tiap awal bulan selama `tahun`, dimulai tiap Januari."""
    pertama = {}
    for r in b:
        pertama.setdefault((r["t"].year, r["t"].month), r)
    kunci = sorted(pertama)
    out = []
    for y in sorted({k[0] for k in kunci}):
        bulan = [k for k in kunci if y <= k[0] < y + tahun]
        if len(bulan) < tahun * 12 or (y, 1) not in pertama:
            continue
        unit = sum(setor / pertama[k]["c"] for k in bulan)
        akhir_k = (y + tahun, 1)
        harga_akhir = pertama[akhir_k]["c"] if akhir_k in pertama else b[-1]["c"]
        total = setor * len(bulan)
        sekaligus = total / pertama[bulan[0]]["c"] * harga_akhir
        out.append({"mulai": y, "setor": total, "nilai": unit * harga_akhir,
                    "hasil": 100 * (unit * harga_akhir / total - 1),
                    "sekaligus": 100 * (sekaligus / total - 1)})
    return out


def fase_pasar(b):
    c = [r["c"] for r in b]
    ma200 = sum(c[-200:]) / 200
    ma200_lalu = sum(c[-220:-20]) / 200
    puncak = max(c)
    dd = 100 * (c[-1] / puncak - 1)
    naik = ma200 > ma200_lalu
    if c[-1] > ma200 and naik and dd > -10:
        f, ket = "Naik", "IHSG di atas rata-rata 200 hari yang sedang menanjak, dekat puncaknya."
    elif dd > -20 and naik:
        f, ket = "Koreksi dalam tren naik", "Turun dari puncak, tetapi tren panjang masih naik."
    elif dd <= -20 and c[-1] < ma200:
        f, ket = "Turun (bear market)", "Lebih dari 20% di bawah puncak dan di bawah rata-rata 200 hari."
    elif dd <= -10 and c[-1] > ma200:
        f, ket = "Pemulihan", "Masih jauh dari puncak, tetapi sudah kembali di atas rata-rata 200 hari."
    else:
        f, ket = "Mendatar / ragu", "Tren panjang belum jelas naik atau turun."
    return {"fase": f, "ket": ket, "dd": dd, "ma200": ma200, "harga": c[-1], "puncak": puncak,
            "puncak_t": b[c.index(puncak)]["t"], "koreksi": K.statistik_koreksi(b)}


# ---------------------------------------------------------------- arah per saham
def arah(h, min_nilai):
    """Pohon keputusan tetap. Kembali (kode_kelompok, arah, zona, alasan)."""
    c, a = h["harga"], []
    jarak52 = 100 * (c / h["tinggi52"] - 1) if h["tinggi52"] else 0
    fs = h["f_skor"]
    bahaya = any("PERHATIAN" in x for x in h.get("b_alasan", []))
    tren_naik = (h["ma200"] is not None and h["ma200_lalu"] is not None
                 and c > h["ma200"] and h["ma200"] > h["ma200_lalu"])

    # langkah 1: saring yang berbahaya / tidak layak
    if "Pemantauan" in (h["papan"] or ""):
        return "E", "Hindari (papan pemantauan khusus)", "-", ["Papan Pemantauan Khusus (ada masalah di emiten)"]
    if bahaya:
        return "E", "Hindari (berita bahaya)", "-", ["Berita suspensi/PKPU/gagal bayar/sejenis"]
    if h["nilai20"] < 1e9:
        return "E", "Hindari (tidak likuid)", "-", [f"Transaksi hanya {h['nilai20'] / 1e6:,.0f} juta/hari"]
    if h["karakter"] == "spekulatif":
        return "E", "Hindari (spekulatif)", "-", [h["karakter_ket"]]
    if fs is not None and fs <= -2:
        return "E", "Hindari (fundamental lemah)", "-", [f"Fundamental {fs:+d}"]

    likuid = h["nilai20"] >= min_nilai
    # langkah 2: inti jangka panjang
    stabil = h["karakter"] == "tumbuh stabil" and (fs or 0) >= 1
    kualitas = (h["karakter"] == "campuran" and (fs or 0) >= 3 and h["profil"] != "siklikal"
                and h["cagr"] is not None and h["cagr"] >= 3 and h["th_cagr"] >= 8)
    if (stabil or kualitas) and likuid:
        a.append(h["karakter_ket"] if stabil else
                 f"Fundamental kuat ({fs:+d}) dan tumbuh jangka panjang, walau naik-turun tahunan lebih besar")
        if h["cagr"] is not None:
            a.append(f"Harga tumbuh {h['cagr']:+.0f}%/th selama {h['th_cagr']:.0f} th (belum termasuk dividen)")
        zona = f"≤ {h['tinggi52'] * 0.85:,.0f} (−15% dari puncak 52 mgg)"
        if jarak52 <= -15:
            ar = "Zona cicil lebih"
            a.append(f"Harga {jarak52:.0f}% di bawah puncak 52 minggu")
            k = h.get("koreksi")
            if k and k.get("n", 0) >= 3:
                a.append(f"Dulu {k['n']} kali turun sedalam ini: 1 th kemudian naik {k['naik']:.0f}% kali")
        elif h["rsi"] > 75 or (h["r3m"] or 0) > 25:
            ar = "Cicil ditahan (sedang panas)"
            a.append(f"RSI {h['rsi']:.0f}, 3 bulan {h['r3m']:+.0f}%: tunggu lebih tenang")
        else:
            ar = "Cicil rutin"
        return "A", ar, zona, a

    # langkah 3: holding / perusahaan investasi
    if h["profil"] == "investasi" and likuid:
        g = h.get("g_buku")
        if h["pbv"] and h["pbv"] < 1 and g is not None and g > 0:
            a.append(f"PBV {h['pbv']:.2f}x (diskon {100 * (1 - h['pbv']):.0f}% dari nilai buku), "
                     f"nilai buku tumbuh {g:+.0f}%/th")
            ar = "Nilai: cicil kecil, sabar" if tren_naik else "Nilai: tunggu tren membaik"
            a.append("Tren 200 hari " + ("naik" if tren_naik else "belum naik"))
            return "C", ar, f"PBV < 0,8x ≈ ≤ {c * 0.8 / h['pbv']:,.0f}", a

    # langkah 4: siklikal komoditas
    if (h["karakter"] == "siklikal" or h["profil"] == "siklikal") and (fs or 0) >= 0 and likuid:
        pos = h["pos5"]
        if pos is not None:
            a.append(f"Posisi dalam rentang 5 tahun: {100 * pos:.0f}% "
                     f"({h['lo5']:,.0f} – {h['hi5']:,.0f})")
        if tren_naik and (pos or 0) < 0.8:
            ar = "Ikut tren, wajib stop"
        elif tren_naik:
            ar = "Tren naik tapi dekat puncak 5 th"
        else:
            ar = "Tunggu tren berbalik naik"
            if h["ma200"] and c < h["ma200"]:
                a.append(f"Harga di bawah rata-rata 200 hari ({h['ma200']:,.0f})")
            elif h["ma200"]:
                a.append(f"Rata-rata 200 hari ({h['ma200']:,.0f}) masih menurun")
        return "B", ar, f"stop {h['stop']:,.0f}", a

    # langkah 5: momentum pendek
    if h["skor"] >= 3 and (fs or 0) >= 0 and likuid:
        a.append(f"Teknikal {h['skor']:+d}, fundamental {fmt(fs)}; bukan saham bertipe stabil")
        return "D", "Momentum pendek, wajib stop", f"stop {h['stop']:,.0f}", a

    return "F", "Netral / pantau", "-", ["Tidak memenuhi aturan kelompok A-D"]


KELOMPOK = {
    "A": ("A. Inti jangka panjang", "#1a7f37",
          "Saham yang naik di sebagian besar tahun dengan fundamental baik, atau berfundamental sangat kuat dan tumbuh jangka panjang. Cara: cicil tiap "
          "bulan (DCA), tambah lebih banyak saat koreksi ≥ 15% dari puncak 52 minggu, simpan "
          "bertahun-tahun, tinjau laporan keuangan tiap tahun. Tidak pakai stop harian."),
    "B": ("B. Siklikal (ikut tren)", "#bc4c00",
          "Naik-turun tahunan besar mengikuti siklus (harga komoditas, siklus usaha atau suku bunga). Masuk hanya saat tren naik (harga di atas "
          "rata-rata 200 hari yang menanjak), selalu pakai stop, keluar saat tren patah. "
          "Jangan disimpan selamanya."),
    "C. ": None,
    "C": ("C. Nilai / holding", "#8250df",
          "Perusahaan investasi yang harganya di bawah nilai buku dan nilai bukunya tumbuh. "
          "Butuh kesabaran (diskon bisa bertahan lama); porsi kecil."),
    "D": ("D. Momentum pendek", "#0969da",
          "Sinyal teknikal kuat pada saham yang tidak stabil. Hanya untuk trading pendek "
          "(hari–minggu) dengan stop; porsi kecil."),
    "E": ("E. Hindari", "#cf222e", "Papan pemantauan khusus, berita bahaya, tidak likuid, "
          "spekulatif, atau fundamental lemah."),
    "F": ("F. Netral / pantau", "#656d76", "Tidak masuk aturan mana pun; cukup dipantau."),
}
del KELOMPOK["C. "]


def fmt(v):
    return "-" if v is None else f"{v:+d}"


# ---------------------------------------------------------------- grafik SVG
def svg_ihsg(b, eps):
    W, H1, H2, L, R = 900, 300, 110, 50, 12
    pts = b[::3] + [b[-1]]
    t0, t1 = pts[0]["t"].toordinal(), pts[-1]["t"].toordinal()
    X = lambda t: L + (W - L - R) * (t.toordinal() - t0) / (t1 - t0)
    lo, hi = math.log(min(r["c"] for r in pts)), math.log(max(r["c"] for r in pts))
    Y = lambda v: 12 + (H1 - 32) * (1 - (math.log(v) - lo) / (hi - lo))
    s = [f'<svg viewBox="0 0 {W} {H1 + H2}" class="grafik">']
    for e in eps:
        x0, x1 = X(e["puncak_t"]), X(e["pulih_t"] or b[-1]["t"])
        s.append(f'<rect x="{x0:.1f}" y="8" width="{x1 - x0:.1f}" height="{H1 + H2 - 30}" '
                 f'fill="#cf222e" opacity=".08"/>')
        s.append(f'<text x="{X(e["dasar_t"]):.1f}" y="{Y(e["dasar"]) + 16:.1f}" class="lbl merah" '
                 f'text-anchor="middle">{e["dalam"]:.0f}%</text>')
    for v in (3000, 4000, 5000, 6000, 7000, 8000, 9000):
        if math.exp(lo) * 0.95 < v < math.exp(hi) * 1.05:
            s.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="kisi"/>'
                     f'<text x="{L - 4}" y="{Y(v) + 4:.1f}" class="lbl" text-anchor="end">{v:,}</text>')
    for y in range(pts[0]["t"].year + 1, pts[-1]["t"].year + 1):
        x = X(date(y, 1, 1))
        s.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="8" y2="{H1 + H2 - 22}" class="kisi"/>'
                 f'<text x="{x:.1f}" y="{H1 + H2 - 8}" class="lbl" text-anchor="middle">{y}</text>')
    s.append('<polyline fill="none" stroke="#1f2328" stroke-width="1.6" points="'
             + " ".join(f"{X(r['t']):.1f},{Y(r['c']):.1f}" for r in pts) + '"/>')
    # panel bawah: jarak dari puncak
    puncak, dd = 0, []
    for r in pts:
        puncak = max(puncak, r["c"])
        dd.append((r["t"], 100 * (r["c"] / puncak - 1)))
    mn = min(v for _, v in dd)
    Yd = lambda v: H1 + 4 + (H2 - 30) * (v / mn)
    s.append(f'<text x="{L}" y="{H1 - 2}" class="lbl">Jarak dari puncak tertinggi sebelumnya</text>')
    s.append(f'<polygon fill="#cf222e" opacity=".45" points="{X(dd[0][0]):.1f},{Yd(0):.1f} '
             + " ".join(f"{X(t):.1f},{Yd(v):.1f}" for t, v in dd)
             + f' {X(dd[-1][0]):.1f},{Yd(0):.1f}"/>')
    for v in (0, -20, -40):
        if v >= mn:
            s.append(f'<text x="{L - 4}" y="{Yd(v) + 4:.1f}" class="lbl" text-anchor="end">{v}%</text>')
    s.append("</svg>")
    return "".join(s)


def svg_batang(data, label_fmt="{:+.0f}%", tinggi=180, lebar=900, catatan=None):
    """data = [(label, nilai, redup)] batang vertikal hijau/merah."""
    if not data:
        return ""
    L, B = 40, 26
    hi = max(0, max(v for _, v, _ in data))
    lo = min(0, min(v for _, v, _ in data))
    w = (lebar - L - 10) / len(data)
    skala = (tinggi - B - 24) / ((hi - lo) or 1)
    Y0 = 12 + hi * skala
    s = [f'<svg viewBox="0 0 {lebar} {tinggi}" class="grafik">',
         f'<line x1="{L}" x2="{lebar - 10}" y1="{Y0:.1f}" y2="{Y0:.1f}" stroke="#8c959f"/>']
    for i, (lbl, v, redup) in enumerate(data):
        x = L + i * w + w * 0.15
        hgt = abs(v) * skala
        y = Y0 - hgt if v > 0 else Y0
        warna = "#4caf6a" if v > 0 else "#e5534b"
        s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w * 0.7:.1f}" height="{hgt:.1f}" '
                 f'fill="{warna}" opacity="{0.45 if redup else 1}"/>')
        ty = y - 3 if v > 0 else y + hgt + 11
        s.append(f'<text x="{x + w * 0.35:.1f}" y="{ty:.1f}" class="lbl" text-anchor="middle">'
                 f'{label_fmt.format(v)}</text>')
        s.append(f'<text x="{x + w * 0.35:.1f}" y="{tinggi - 8}" class="lbl" text-anchor="middle">'
                 f'{html.escape(str(lbl))}</text>')
    s.append("</svg>")
    return "".join(s)


def svg_horizontal(baris, lebar=900):
    """baris = [(label, nilai %/th, persen_positif, n)] batang horizontal."""
    if not baris:
        return ""
    L, tinggi_baris = 250, 24
    H = 20 + tinggi_baris * len(baris)
    vals = [v for _, v, _, _ in baris]
    lo, hi = min(0, min(vals)), max(0, max(vals))
    X = lambda v: L + (lebar - L - 230) * (v - lo) / ((hi - lo) or 1)
    s = [f'<svg viewBox="0 0 {lebar} {H}" class="grafik">',
         f'<line x1="{X(0):.1f}" x2="{X(0):.1f}" y1="6" y2="{H - 6}" stroke="#8c959f"/>']
    for i, (lbl, v, pos, n) in enumerate(baris):
        y = 10 + i * tinggi_baris
        x0, x1 = sorted((X(0), X(v)))
        s.append(f'<text x="{L - 8}" y="{y + 14}" class="lbl" text-anchor="end">{html.escape(lbl)} '
                 f'({n})</text>')
        s.append(f'<rect x="{x0:.1f}" y="{y + 3}" width="{x1 - x0:.1f}" height="15" '
                 f'fill="{"#4caf6a" if v > 0 else "#e5534b"}"/>')
        s.append(f'<text x="{max(x1, X(0)) + 6:.1f}" y="{y + 14}" class="lbl">{v:+.1f}%/th · '
                 f'{pos:.0f}% sahamnya naik</text>')
    s.append("</svg>")
    return "".join(s)


def svg_alur():
    """Diagram pohon keputusan arah per saham."""
    kotak = [
        ("Papan pemantauan khusus, berita bahaya, tidak likuid, spekulatif, atau fundamental ≤ −2?", "E. Hindari", "#cf222e"),
        ("Tumbuh stabil + fundamental ≥ +1, atau campuran + fundamental ≥ +3 + tumbuh ≥ 3%/th 8+ th; likuid?", "A. Inti jangka panjang", "#1a7f37"),
        ("Holding dengan PBV < 1 dan nilai buku tumbuh?", "C. Nilai / holding", "#8250df"),
        ("Siklikal (komoditas / naik-turun tahunan besar) + fundamental ≥ 0?", "B. Siklikal (ikut tren)", "#bc4c00"),
        ("Teknikal ≥ +3 + fundamental ≥ 0?", "D. Momentum pendek", "#0969da"),
    ]
    W, h, g = 900, 46, 18
    H = len(kotak) * (h + g) + h + 10
    s = [f'<svg viewBox="0 0 {W} {H}" class="grafik alur">',
         '<defs><marker id="p" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">'
         '<path d="M0,0 L8,4 L0,8z" fill="#8c959f"/></marker></defs>']
    for i, (tanya, hasil, warna) in enumerate(kotak):
        y = 5 + i * (h + g)
        s.append(f'<rect x="10" y="{y}" width="560" height="{h}" rx="8" fill="#fff" stroke="#d0d7de"/>'
                 f'<text x="22" y="{y + 18}" class="lbl tebal">Langkah {i + 1}</text>'
                 f'<text x="22" y="{y + 35}" class="lbl">{html.escape(tanya)}</text>')
        s.append(f'<line x1="570" x2="640" y1="{y + h / 2}" y2="{y + h / 2}" stroke="#8c959f" '
                 f'marker-end="url(#p)"/><text x="598" y="{y + h / 2 - 5}" class="lbl">ya</text>')
        s.append(f'<rect x="645" y="{y + 6}" width="245" height="{h - 12}" rx="17" fill="{warna}"/>'
                 f'<text x="767" y="{y + h / 2 + 4}" class="lbl" fill="#fff" style="fill:#fff;font-weight:600" '
                 f'text-anchor="middle">{hasil}</text>')
        s.append(f'<line x1="290" x2="290" y1="{y + h}" y2="{y + h + g}" stroke="#8c959f" '
                 f'marker-end="url(#p)"/><text x="296" y="{y + h + 13}" class="lbl">tidak</text>')
    y = 5 + len(kotak) * (h + g)
    s.append(f'<rect x="170" y="{y + 6}" width="240" height="{h - 12}" rx="17" fill="#656d76"/>'
             f'<text x="290" y="{y + h / 2 + 4}" style="fill:#fff;font-weight:600" class="lbl" '
             f'text-anchor="middle">F. Netral / pantau</text></svg>')
    return "".join(s)


def svg_mini(h):
    pts = [r["c"] for r in h["b"][-120:]]
    lo, hi = min(pts), max(pts)
    t = " ".join(f"{i * 120 / (len(pts) - 1):.1f},{22 - 20 * (v - lo) / ((hi - lo) or 1):.1f}"
                 for i, v in enumerate(pts))
    w = "#1a7f37" if pts[-1] >= pts[0] else "#cf222e"
    return f'<svg viewBox="0 0 120 24" class="mini"><polyline points="{t}" fill="none" stroke="{w}" stroke-width="1.4"/></svg>'


# ---------------------------------------------------------------- sejarah per kelompok
def statistik_kelompok(semua, kunci, min_tahun=9.5):
    grup = {}
    for h in semua:
        if h.get("cagr") is None or h["th_cagr"] < min_tahun:
            continue
        grup.setdefault(kunci(h), []).append(h["cagr"])
    out = []
    for k, xs in grup.items():
        if len(xs) < 5:
            continue
        out.append((k, statistics.median(xs), 100 * sum(1 for x in xs if x > 0) / len(xs), len(xs)))
    return sorted(out, key=lambda x: -x[1])


# ---------------------------------------------------------------- halaman
def rp(v):
    return f"Rp {v / 1e6:,.1f} jt" if v < 1e9 else f"Rp {v / 1e9:,.1f} M"


def tulis_panduan(semua, min_nilai, pantau_kode, berkas, laporan_nama):
    b = ihsg_15th()
    eps = episode_turun(b, 20)
    th = kinerja_tahunan(b)
    tahan = peluang_tahan(b)
    tab_dca = dca(b, 5)
    fase = fase_pasar(b)
    tahun_awal, tahun_akhir = b[0]["t"], b[-1]["t"]
    lama = (tahun_akhir - tahun_awal).days / 365.25
    cagr_ihsg = 100 * ((b[-1]["c"] / b[0]["c"]) ** (1 / lama) - 1)
    penuh = [x["r"] for x in th if not x["jalan"]]

    # ---- bab 1
    baris_ep = "".join(
        f'<tr><td>{bln(e["puncak_t"])}</td><td>{bln(e["dasar_t"])}</td><td>{e["dalam"]:.0f}%</td>'
        f'<td>{e["bulan_turun"]} bln</td><td>{(str(e["bulan_pulih"]) + " bln") if e["bulan_pulih"] is not None else "belum pulih"}</td>'
        f'<td>{bln(e["pulih_t"]) if e["pulih_t"] else "-"}</td></tr>' for e in eps)
    baris_tahan = "".join(
        f'<tr><td>{x["tahun"]} tahun</td><td><b>{x["untung"]:.0f}%</b></td><td>{x["median"]:+.1f}%/th</td>'
        f'<td>{x["terburuk"]:+.1f}%/th</td><td>{x["terbaik"]:+.1f}%/th</td></tr>' for x in tahan)
    baris_dca = "".join(
        f'<tr><td>{d["mulai"]}–{d["mulai"] + 4}</td><td>{rp(d["setor"])}</td><td>{rp(d["nilai"])}</td>'
        f'<td class="{"pos" if d["hasil"] > 0 else "neg"}">{d["hasil"]:+.0f}%</td>'
        f'<td>{d["sekaligus"]:+.0f}%</td></tr>' for d in tab_dca)
    k = fase["koreksi"]
    teks_kor = ""
    if k and k.get("n", 0) >= 3:
        teks_kor = (f" Dulu, {k['n']} kali IHSG berada {k['kini']:.0f}% di bawah puncak 52 minggunya; "
                    f"1 tahun kemudian naik di {k['naik']:.0f}% kejadian (median {k['median']:+.0f}%).")

    # ---- bab 2
    sek = statistik_kelompok(semua, lambda h: h["sektor"] or "Lainnya")
    kar = statistik_kelompok(semua, lambda h: h["karakter"])
    kel = statistik_kelompok(semua, K.kelompok)
    kel = [x for x in kel if x[0] in ("Bank", "Investasi / holding")]
    n10 = sum(1 for h in semua if h.get("cagr") is not None and h["th_cagr"] >= 9.5)
    kalah = sum(1 for h in semua if h.get("cagr") is not None and h["th_cagr"] >= 9.5 and h["cagr"] < cagr_ihsg)
    jatuh = [h for h in semua if h.get("puncak_semua") and h["harga"] / h["puncak_semua"] < 0.2
             and h["tahun_data"] >= 5]

    # ---- bab 3 pelajaran (angka dihitung)
    p1 = next((x for x in tahan if x["tahun"] == 1), None)
    p5 = next((x for x in tahan if x["tahun"] == 5), None)
    dalam = min(eps, key=lambda e: e["dalam"]) if eps else None
    stabil = next((x for x in kar if x[0] == "tumbuh stabil"), None)
    spek = next((x for x in kar if x[0] == "spekulatif"), None)
    pel = []
    if p1 and p5:
        pel.append(f"<b>Waktu menyimpan lebih penting dari waktu membeli.</b> Membeli IHSG di hari "
                   f"sembarang lalu menyimpan 1 tahun untung di {p1['untung']:.0f}% kejadian; "
                   f"menyimpan 5 tahun untung di {p5['untung']:.0f}% kejadian.")
    if dalam:
        pel.append(f"<b>Kejatuhan besar itu normal dan berulang.</b> Dalam {lama:.0f} tahun ada "
                   f"{len(eps)} kali IHSG turun ≥ 20%; terdalam {dalam['dalam']:.0f}% "
                   f"({bln(dalam['puncak_t'])} – {bln(dalam['dasar_t'])}). Siapkan mental dan kas "
                   f"sebelum itu terjadi, bukan sesudahnya.")
    if tab_dca:
        neg = [d for d in tab_dca if d["hasil"] < 0]
        pel.append(f"<b>Menabung rutin (DCA) meratakan harga beli.</b> Dari {len(tab_dca)} periode "
                   f"5 tahun, cicil Rp 1 juta/bulan ke IHSG berakhir rugi di {len(neg)} periode. "
                   f"IHSG di sini belum termasuk dividen (±2–3%/th), jadi hasil nyata lebih baik.")
    if stabil and spek:
        pel.append(f"<b>Pilih karakter, bukan cerita.</b> Saham bertipe tumbuh stabil: median "
                   f"{stabil[1]:+.1f}%/th, {stabil[2]:.0f}% sahamnya naik dalam 10 tahun. Saham "
                   f"spekulatif: median {spek[1]:+.1f}%/th, hanya {spek[2]:.0f}% yang naik.")
    if n10:
        pel.append(f"<b>Kebanyakan saham kalah dari indeks.</b> Dari {n10} saham dengan data ≥ 10 "
                   f"tahun, {kalah} ({100 * kalah / n10:.0f}%) tumbuh lebih lambat dari IHSG "
                   f"({cagr_ihsg:+.1f}%/th). {len(jatuh)} saham kini lebih dari 80% di bawah puncaknya. "
                   f"Ini alasan porsi per saham dibatasi.")
    pel.append("<b>Sinyal teknikal harian bukan ramalan.</b> Uji 15 tahun di laporan harian: "
               "sinyal skor teknikal benar sekitar 50% (lempar koin), dan aturan jual-beli "
               "teknikal kalah dari beli-dan-tahan pada kebanyakan saham. Teknikal dipakai untuk "
               "<i>waktu</i> (kapan menambah, kapan stop), bukan untuk <i>memilih</i> saham.")

    # ---- bab 4 arah
    for h in semua:
        h["arah_k"], h["arah"], h["zona"], h["arah_alasan"] = arah(h, min_nilai)
    hitung = {g: sum(1 for h in semua if h["arah_k"] == g) for g in KELOMPOK}
    rinci_e = {}
    for h in semua:
        if h["arah_k"] == "E":
            rinci_e[h["arah"]] = rinci_e.get(h["arah"], 0) + 1
    teks_e = ", ".join(f"{k.lower()} {v}" for k, v in sorted(rinci_e.items(), key=lambda x: -x[1]))
    bagian_arah = []
    for g in "ABCD":
        judul, warna, ket = KELOMPOK[g]
        xs = sorted((h for h in semua if h["arah_k"] == g),
                    key=lambda h: (h["total"], h["nilai20"]), reverse=True)
        baris = "".join(
            f'<tr><td><b>{h["kode"]}</b></td><td class="kiri">{html.escape(h["nama"][:30])}</td>'
            f'<td>{svg_mini(h)}</td><td>{h["harga"]:,.0f}</td>'
            f'<td class="kiri"><span class="label" style="background:{warna}">{html.escape(h["arah"])}</span></td>'
            f'<td class="kiri">{html.escape(h["zona"])}</td><td>{h["total"]:+d}</td>'
            f'<td class="kiri kecilteks">{html.escape("; ".join(h["arah_alasan"][:2]))}</td></tr>'
            for h in xs[:25])
        lebih = f'<p class="kecilteks">+{len(xs) - 25} saham lain di kelompok ini (lihat laporan harian).</p>' if len(xs) > 25 else ""
        bagian_arah.append(
            f'<div class="kartu" style="border-left:5px solid {warna}"><h3 style="border:0;margin-top:0">'
            f'{judul} · {len(xs)} saham</h3><p>{ket}</p>'
            f'<div class="tabel"><table><thead><tr><th class="kiri">Kode</th><th class="kiri">Nama</th>'
            f'<th>6 bulan</th><th>Harga</th><th class="kiri">Arah</th><th class="kiri">Zona / stop</th>'
            f'<th>Total</th><th class="kiri">Alasan</th></tr></thead><tbody>{baris or "<tr><td colspan=8>Tidak ada</td></tr>"}'
            f'</tbody></table></div>{lebih}</div>')

    kartu_pantau = []
    for kd in pantau_kode:
        h = next((x for x in semua if x["kode"] == kd), None)
        if not h:
            continue
        judul, warna, ket = KELOMPOK[h["arah_k"]]
        langkah = [
            ("Layak?", "ya" if h["arah_k"] != "E" else "tidak: " + "; ".join(h["arah_alasan"])),
            ("Karakter", f'{h["karakter"]} ({h["karakter_ket"]})'),
            ("Fundamental", f'{fmt(h["f_skor"])} · PBV {h["pbv"] or 0:.2f}x'
             + (f' · nilai buku {h["g_buku"]:+.0f}%/th (PER/ROE diabaikan: laba holding naik-turun karena revaluasi)'
                if h["profil"] == "investasi" and h.get("g_buku") is not None else
                f' · PER {h["per"] or 0:.1f}x · ROE {h["roe"] or 0:.0f}%')),
            ("Sejarah harga", (f'{h["cagr"]:+.1f}%/th selama {h["th_cagr"]:.0f} th' if h["cagr"] is not None else "-")
             + f' · {100 * (h["harga"] / h["puncak_semua"] - 1):.0f}% dari puncak tertinggi'),
            ("Tren 200 hari", ("naik" if h["ma200"] and h["ma200_lalu"] and h["harga"] > h["ma200"] > h["ma200_lalu"]
                               else "belum naik") + (f' (MA200 {h["ma200"]:,.0f})' if h["ma200"] else "")),
            ("Posisi 52 minggu", f'{100 * (h["harga"] / h["tinggi52"] - 1):.0f}% dari puncak 52 minggu'),
            ("Kelompok", judul),
            ("Arah", f'<b>{html.escape(h["arah"])}</b> · zona/stop: {html.escape(h["zona"])}'),
        ]
        kartu_pantau.append(
            f'<div class="kartu" style="border-left:5px solid {warna}"><div class="judul"><b>{h["kode"]}</b>'
            f'<span class="nama">{html.escape(h["nama"])}</span><span class="harga">{h["harga"]:,.0f}</span></div>'
            f'<table class="langkah">{"".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in langkah)}</table>'
            f'<p class="kecilteks">{ket}</p></div>')

    saran_fase = {
        "Naik": "Cicilan inti jalan normal; jangan menambah besar sekaligus di harga puncak.",
        "Koreksi dalam tren naik": "Masa yang dulu sering baik untuk menambah saham inti (kelompok A).",
        "Turun (bear market)": "Cicilan inti tetap jalan (harga murah), tetapi siklikal dan momentum dikurangi; simpan kas.",
        "Pemulihan": "Inti dicicil; siklikal boleh mulai dilihat bila trennya sendiri sudah naik.",
        "Mendatar / ragu": "Cicilan inti jalan normal; porsi trading kecil.",
    }[fase["fase"]]

    tgl = tahun_akhir
    isi = f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Panduan Investasi IHSG {tgl}</title><style>
body{{font:15px/1.55 system-ui,sans-serif;margin:0;background:#f6f7f9;color:#1f2328}}
main{{max-width:960px;margin:auto;padding:16px}} h1{{font-size:26px;margin:8px 0}}
h2{{margin-top:36px;padding-top:10px;border-top:2px solid #d8dee4}} h3{{font-size:16px;margin:18px 0 4px}}
nav{{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}} nav a{{background:#fff;border:1px solid #d0d7de;border-radius:14px;padding:3px 12px;color:#0969da;text-decoration:none;font-size:14px}}
.peringatan{{background:#fff4e5;border-left:4px solid #e8834a;padding:10px 14px;border-radius:6px}}
.kartu{{background:#fff;border:1px solid #d8dee4;border-radius:10px;padding:12px 14px;margin:14px 0}}
.grafik{{width:100%;height:auto;background:#fff;border-radius:8px;margin:6px 0}}
.kisi{{stroke:#eef1f4}} .lbl{{font-size:11px;fill:#656d76}} .merah{{fill:#cf222e;font-weight:600}} .tebal{{fill:#1f2328;font-weight:700}}
table{{border-collapse:collapse;width:100%;background:#fff;font-size:13px}}
th,td{{padding:4px 7px;border-bottom:1px solid #eaeef2;text-align:right;white-space:nowrap}}
th{{background:#eef1f4}} .kiri{{text-align:left;white-space:normal}} td.pos{{color:#1a7f37;font-weight:600}} td.neg{{color:#cf222e;font-weight:600}}
.tabel{{overflow:auto}} .mini{{width:110px;height:24px}} .kecilteks{{font-size:12px;color:#656d76}}
.label{{color:#fff;border-radius:10px;padding:1px 8px;font-size:12px;white-space:nowrap}}
.fase{{display:flex;flex-wrap:wrap;gap:14px;align-items:center}} .fase .besar{{font-size:24px;font-weight:700}}
.angka{{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px;margin:10px 0}}
.angka div{{background:#fff;border:1px solid #d8dee4;border-radius:8px;padding:8px 10px}} .angka b{{display:block;font-size:20px}}
.langkah th{{text-align:left;width:150px;background:#f6f8fa}} .langkah td{{text-align:left;white-space:normal}}
ol.pel li{{margin:8px 0}} .judul{{display:flex;gap:10px;align-items:baseline}} .judul b{{font-size:20px}} .nama{{flex:1;color:#656d76}} .harga{{font-weight:600;font-size:18px}}
.aturan li{{margin:5px 0}}
</style></head><body><main>
<h1>Panduan Investasi IHSG</h1>
<p>Data sampai {tgl:%d %B %Y} · gambaran sejarah {lama:.0f} tahun · laporan harian: <a href="{laporan_nama}">{laporan_nama}</a> · <a href="skenario_{date.today().isoformat()}.html">skenario arah harga</a></p>
<p class="peringatan"><b>Alat belajar, bukan nasihat investasi.</b> Semua angka berasal dari sejarah harga
(Yahoo Finance, belum termasuk dividen) dan aturan tertulis yang bisa Anda periksa. Sejarah tidak menjamin
masa depan. Hanya saham yang masih tercatat yang ikut dihitung (saham yang sudah delisting hilang), jadi
gambaran sejarah sedikit lebih bagus dari kenyataan. Keputusan dan risikonya tetap milik Anda.</p>
<nav><a href="#b1">1. Sejarah pasar</a><a href="#b2">2. Sektor &amp; karakter</a><a href="#b3">3. Pelajaran</a>
<a href="#b4">4. Arah per saham</a><a href="#b5">5. Aturan portofolio</a></nav>

<h2 id="b1">1. Sejarah pasar: IHSG {tahun_awal.year}–{tahun_akhir.year}</h2>
<div class="angka"><div>Pertumbuhan per tahun<b>{cagr_ihsg:+.1f}%</b><span class="kecilteks">harga saja, tanpa dividen</span></div>
<div>Tahun naik<b>{sum(1 for x in penuh if x > 0)} dari {len(penuh)}</b></div>
<div>Tahun terbaik / terburuk<b>{max(penuh):+.0f}% / {min(penuh):+.0f}%</b></div>
<div>Kejatuhan ≥ 20%<b>{len(eps)} kali</b></div></div>
{svg_ihsg(b, eps)}
<p class="kecilteks">Garis hitam: IHSG (skala log, jadi kenaikan yang sama dalam persen terlihat sama tinggi).
Area merah muda: masa dari puncak sampai pulih kembali ke puncak itu. Panel bawah: seberapa jauh IHSG di bawah puncak tertinggi sebelumnya.</p>

<h3>Kinerja per tahun</h3>
{svg_batang([(x["tahun"], x["r"], x["jalan"]) for x in th])}
<p class="kecilteks">Batang pucat = tahun berjalan.</p>

<h3>Setiap kejatuhan ≥ 20%</h3>
<div class="tabel"><table><thead><tr><th>Puncak</th><th>Dasar</th><th>Turun</th><th>Lama turun</th><th>Lama pulih</th><th>Kembali ke puncak</th></tr></thead>
<tbody>{baris_ep or '<tr><td colspan=6>Tidak ada</td></tr>'}</tbody></table></div>

<h3>Peluang untung menurut lama menyimpan</h3>
<p>Seandainya membeli IHSG di hari mana saja dalam sejarah ini, lalu menyimpannya:</p>
{svg_batang([(f"{x['tahun']} th", x['untung'], False) for x in tahan], "{:.0f}%", 160, 900)}
<div class="tabel"><table><thead><tr><th>Disimpan</th><th>Kali untung</th><th>Median hasil</th><th>Terburuk</th><th>Terbaik</th></tr></thead>
<tbody>{baris_tahan}</tbody></table></div>

<h3>Menabung rutin Rp 1 juta/bulan selama 5 tahun (DCA)</h3>
<div class="tabel"><table><thead><tr><th>Periode</th><th>Total setor</th><th>Nilai akhir</th><th>Hasil cicil</th><th>Bila sekaligus di awal</th></tr></thead>
<tbody>{baris_dca}</tbody></table></div>

<h3>Fase pasar sekarang</h3>
<div class="kartu fase"><span class="besar">{fase['fase']}</span><span>{fase['ket']} IHSG {fase['harga']:,.0f},
{fase['dd']:.0f}% dari puncak {fase['puncak']:,.0f} ({bln(fase['puncak_t'])}); rata-rata 200 hari {fase['ma200']:,.0f}.{teks_kor}</span>
<p style="margin:0"><b>Artinya untuk rencana:</b> {saran_fase}</p></div>

<h2 id="b2">2. Sejarah per sektor dan karakter saham</h2>
<p>Pertumbuhan harga per tahun (median) dari saham yang punya data ≥ 10 tahun. Angka dalam kurung = jumlah saham.</p>
<h3>Per sektor</h3>
{svg_horizontal(sek + kel)}
<h3>Per karakter saham</h3>
{svg_horizontal(kar)}
<p class="kecilteks">Karakter ditentukan dari sejarah harga masing-masing saham (lihat Handbook bab 5): tumbuh stabil = naik di ≥ 65%
tahun dengan naik-turun tahunan &lt; ±30%; siklikal = naik-turun tahunan besar; spekulatif = harga &lt; 200, transaksi tipis atau gerak harian liar.</p>

<h2 id="b3">3. Pelajaran dari sejarah (dihitung, bukan pendapat)</h2>
<ol class="pel">{''.join(f'<li>{p}</li>' for p in pel)}</ol>

<h2 id="b4">4. Arah per saham menurut aturan</h2>
<p>Setiap saham melewati pohon keputusan yang sama, dari atas ke bawah. Saham berhenti di kotak pertama yang
cocok. Hasil hari ini: {' · '.join(f'{KELOMPOK[g][0]} <b>{hitung[g]}</b>' for g in KELOMPOK)}. Rincian kelompok E: {teks_e}. Sebagian besar saham BEI memang jarang diperdagangkan atau berharga sangat rendah.</p>
{svg_alur()}
<p class="kecilteks">Likuid = nilai transaksi rata-rata 20 hari ≥ {min_nilai / 1e9:.0f} miliar rupiah. Tren 200 hari naik = harga di atas
rata-rata 200 hari dan rata-rata itu lebih tinggi dari 20 hari lalu. Total = skor total di laporan harian.</p>
{('<h3>Saham pantauan Anda</h3>' + ''.join(kartu_pantau)) if kartu_pantau else ''}
{''.join(bagian_arah)}

<h2 id="b5">5. Aturan portofolio (sistem yang dipakai panduan ini)</h2>
<div class="kartu"><h3 style="margin-top:0">Pembagian dana (contoh untuk tujuan ≥ 5 tahun)</h3>
<ul class="aturan">
<li><b>Dana darurat dulu</b> (3–6 bulan pengeluaran) di tabungan/deposito, bukan di saham. Uang yang dipakai &lt; 3 tahun lagi jangan di saham.</li>
<li><b>60–70% kelompok A (inti)</b>, dicicil tiap bulan pada tanggal yang sama, minimal 5–8 saham dari ≥ 3 sektor berbeda.</li>
<li><b>≤ 20% kelompok B/C</b> (siklikal, holding), hanya saat aturannya terpenuhi.</li>
<li><b>≤ 10% kelompok D</b> (momentum pendek), selalu dengan stop.</li>
<li><b>10–20% kas</b> untuk menambah saat koreksi besar (kejatuhan ≥ 20% terjadi {len(eps)} kali dalam {lama:.0f} tahun).</li>
<li>Maksimal <b>10% per saham</b> dan <b>30% per sektor</b> dari total dana saham.</li>
</ul>
<h3>Kapan menjual</h3>
<ul class="aturan">
<li><b>A (inti)</b>: bukan karena harga turun, tetapi karena alasan membeli hilang: laba turun 2 tahun berturut-turut, ROE jauh menurun, utang melonjak, atau masuk kelompok E. Juga saat porsinya &gt; 15% (ambil sebagian, rebalancing).</li>
<li><b>B dan D</b>: saat harga menembus stop, atau tren 200 hari patah (B). Stop tidak digeser turun.</li>
<li><b>C</b>: saat diskon ke nilai buku tertutup (PBV ≥ 1) atau nilai buku berhenti tumbuh.</li>
</ul>
<h3>Jadwal tinjauan</h3>
<ul class="aturan">
<li><b>Harian</b> (otomatis 16:30): laporan dan panduan ini dibuat ulang. Cukup lihat kelompok E (ada yang masuk?) dan stop B/D.</li>
<li><b>Bulanan</b>: cicilan kelompok A; tambah lebih pada saham berlabel "Zona cicil lebih".</li>
<li><b>Tahunan</b> (setelah laporan keuangan tahunan, April): periksa ulang alasan tiap saham, rebalancing ke pembagian di atas.</li>
</ul>
<h3>Daftar periksa sebelum membeli</h3>
<ol class="aturan"><li>Saham ini masuk kelompok apa, dan berapa porsi kelompok itu sekarang?</li>
<li>Saya bisa menjelaskan usaha perusahaan ini dalam dua kalimat?</li>
<li>Bila harganya turun 30–50% (pernah terjadi pada IHSG sendiri), saya tetap menyimpan atau menjual? Tuliskan sekarang.</li>
<li>Untuk B/D: di mana stop-nya, dan berapa rupiah rugi bila kena stop (sebaiknya ≤ 1–2% total dana)?</li>
<li>Sudah dicocokkan dengan aplikasi sekuritas dan pengumuman resmi di idx.co.id?</li></ol></div>
<p class="kecilteks">Dibuat {date.today()} oleh panduan.py. Aturan lengkap dan alasannya ada di Handbook Analisa Saham IHSG.</p>
</main></body></html>"""
    with open(berkas, "w", encoding="utf-8") as f:
        f.write(isi)
    return hitung, fase
