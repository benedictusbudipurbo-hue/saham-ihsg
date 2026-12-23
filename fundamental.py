"""
Analisa fundamental + siklus harga tahunan untuk laporan_ihsg.py.

Fundamental: laporan keuangan tahunan (sampai 4 tahun) dari Yahoo Finance
"fundamentals-timeseries" + dividen 12 bulan terakhir. Dari situ dihitung
PER, PBV, ROE, DER, pertumbuhan pendapatan/laba, konsistensi laba, dan yield.
Data Yahoo untuk saham kecil sering kosong atau terlambat: cocokkan dengan
laporan keuangan resmi di idx.co.id sebelum dipakai.

Siklus: kinerja per tahun kalender, rata-rata per bulan (musiman), dan bulan
tempat harga terendah / tertinggi tahunan paling sering terjadi.
"""
import json
import os
import time
import urllib.request
from collections import Counter
from datetime import date, datetime

FOLDER = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
JENIS = ["annualTotalRevenue", "annualNetIncome", "annualStockholdersEquity",
         "annualTotalDebt", "annualOrdinarySharesNumber", "annualOperatingCashFlow",
         # neraca untuk kas.py (23 Des 2026), tidak dipakai skor
         "annualCashAndCashEquivalents", "annualCashCashEquivalentsAndShortTermInvestments", "annualTotalAssets", "annualCurrentAssets",
         "annualCurrentLiabilities", "annualTotalLiabilitiesNetMinorityInterest", "annualCurrentDebt", "annualInterestExpense", "annualEBIT",
         "annualInventory", "annualOperatingRevenue"]
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def _ambil_json(url):
    for coba in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                return json.load(r)
        except Exception:
            if coba == 2:
                raise
            time.sleep(2 + 3 * coba)


def ambil_fundamental(kode):
    folder = os.path.join(FOLDER, "cache", date.today().isoformat())
    os.makedirs(folder, exist_ok=True)
    berkas = os.path.join(folder, f"{kode}_fund.json")
    if os.path.exists(berkas):
        with open(berkas, encoding="utf-8") as f:
            d = json.load(f)
        if "mu" in d:                      # cache lama tanpa mata uang -> ambil ulang
            return d
    url = ("https://query2.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/"
           f"timeseries/{kode}.JK?type={','.join(JENIS)}&period1=1420070400"
           f"&period2={int(time.time()) + 86400}")
    d = _ambil_json(url)
    lap, mu = {}, "IDR"                        # {tahun: {jenis: nilai}}
    for hasil in d["timeseries"]["result"] or []:
        j = hasil["meta"]["type"][0]
        for x in hasil.get(j) or []:
            if x and x.get("reportedValue"):
                th = x["asOfDate"][:4]
                lap.setdefault(th, {})[j.replace("annual", "")] = x["reportedValue"]["raw"]
                if j != "annualOrdinarySharesNumber" and x.get("currencyCode"):
                    mu = x["currencyCode"]
    # dividen 12 bulan terakhir dari data harga bulanan
    dv = _ambil_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{kode}.JK"
                     "?range=2y&interval=1mo&events=div")
    batas = time.time() - 365 * 86400
    ev = ((dv["chart"]["result"] or [{}])[0].get("events") or {}).get("dividends") or {}
    div12 = sum(x["amount"] for x in ev.values() if x["date"] >= batas)
    out = {"lap": lap, "div12": div12, "mu": mu}
    with open(berkas, "w", encoding="utf-8") as f:
        json.dump(out, f)
    return out


_KURS = {"IDR": 1.0}


def kurs(mu):
    """Kurs mata uang laporan ke rupiah (beberapa emiten lapor dalam USD)."""
    if mu not in _KURS:
        d = _ambil_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{mu}IDR=X"
                        "?range=5d&interval=1d")
        _KURS[mu] = [x for x in d["chart"]["result"][0]["indicators"]["quote"][0]["close"] if x][-1]
    return _KURS[mu]


def _tumbuh(a, b):
    return None if a is None or b is None or b <= 0 else 100 * (a / b - 1)


def nilai_fundamental(f, harga, sektor, profil="umum"):
    """Rasio + skor fundamental -5..+5 + alasan, memakai aturan sesuai profil
    industri (lihat sektor.PROFIL). None bila data terlalu sedikit."""
    from sektor import PROFIL
    P = PROFIL[profil]
    k = kurs(f.get("mu", "IDR"))
    lap = {t: {j: (v if j == "OrdinarySharesNumber" else v * k) for j, v in x.items()}
           for t, x in f["lap"].items()}
    for x in lap.values():                 # Yahoo mengosongkan TotalRevenue tahunan emiten BEI (temuan 23 Des 2026); yang terisi OperatingRevenue
        if x.get("TotalRevenue") is None and x.get("OperatingRevenue") is not None:
            x["TotalRevenue"] = x["OperatingRevenue"]
    th = sorted(t for t in lap if lap[t].get("NetIncome") is not None)
    if not th:
        return None
    akhir = lap[th[-1]]
    sebelum = lap[th[-2]] if len(th) > 1 else {}
    laba, ekuitas = akhir.get("NetIncome"), akhir.get("StockholdersEquity")
    saham = akhir.get("OrdinarySharesNumber")
    if not saham:
        saham = next((lap[t].get("OrdinarySharesNumber") for t in reversed(th)
                      if lap[t].get("OrdinarySharesNumber")), None)
    mcap = harga * saham if saham else None
    per = mcap / laba if mcap and laba and laba > 0 else None
    pbv = mcap / ekuitas if mcap and ekuitas and ekuitas > 0 else None
    roe = 100 * laba / ekuitas if laba is not None and ekuitas and ekuitas > 0 else None
    utang = akhir.get("TotalDebt")
    der = utang / ekuitas if utang is not None and ekuitas and ekuitas > 0 else None
    g_pend = _tumbuh(akhir.get("TotalRevenue"), sebelum.get("TotalRevenue"))
    g_laba = _tumbuh(laba, sebelum.get("NetIncome"))
    untung = sum(1 for t in th if lap[t]["NetIncome"] > 0)
    laba_naik = sum(1 for t0, t1 in zip(th[:-1], th[1:])
                    if lap[t1]["NetIncome"] > lap[t0]["NetIncome"])
    ek = [(t, lap[t].get("StockholdersEquity")) for t in th if lap[t].get("StockholdersEquity")]
    g_buku = (100 * ((ek[-1][1] / ek[0][1]) ** (1 / (len(ek) - 1)) - 1)
              if len(ek) >= 2 and ek[0][1] > 0 and ek[-1][1] > 0 else None)
    yld = 100 * f["div12"] / harga if harga else 0
    curiga = (per is not None and per > 1000) or (pbv is not None and (pbv > 100 or pbv < 0.02))
    if curiga:                         # satuan / jumlah saham di data Yahoo tidak cocok
        per = pbv = None
    if yld > 40:
        yld = 0

    s, a, poin = 0, [], []          # poin[i] = sumbangan alasan a[i] ke skor (dasbor kartu, 22 Des 2026)

    def catat(teks, p=0):
        nonlocal s
        s += p
        a.append(teks)
        poin.append(p)
    if f.get("mu", "IDR") != "IDR":
        catat(f"Laporan keuangan dalam {f['mu']}, dikonversi ke rupiah (kurs {k:,.0f})")
    if curiga:
        catat("PER/PBV dari data Yahoo tidak wajar (satuan/jumlah saham), tidak dipakai")
    sekali = g_laba is not None and g_laba > 100
    abaikan_laba = P.get("abaikan_laba")

    # 1. untung/rugi dan konsistensi
    if laba is not None and laba <= 0:
        if P.get("rugi_wajar") and g_pend is not None and g_pend > 15:
            catat(f"Masih rugi di {th[-1]}, tapi pendapatan tumbuh {g_pend:+.0f}% (umum di teknologi)", -1)
        elif abaikan_laba:
            catat(f"Rugi bersih di {th[-1]} (untuk perusahaan investasi bisa karena penurunan nilai investasi)", -1)
        else:
            catat(f"Rugi bersih di tahun buku {th[-1]}", -2)
    elif untung == len(th) and len(th) >= 3:
        catat(f"Selalu untung {len(th)} tahun terakhir", 1)
        if laba_naik == len(th) - 1 and not abaikan_laba:
            catat(f"Laba naik setiap tahun ({th[0]}-{th[-1]}), pola tumbuh stabil", 1)

    # 2. ROE
    if roe is not None and not abaikan_laba:
        if roe >= 15 and sekali:
            catat(f"ROE {roe:.0f}% (terangkat lonjakan laba)")
        elif roe >= 15:
            catat(f"ROE {roe:.0f}% tinggi (modal dipakai efisien)", 1)
        elif roe < 5:
            catat(f"ROE {roe:.1f}% rendah", -1)
        else:
            catat(f"ROE {roe:.0f}% sedang")

    # 3. pertumbuhan laba / nilai buku
    if abaikan_laba:
        if g_buku is not None:
            catat(f"Nilai buku tumbuh {g_buku:+.0f}%/tahun ({ek[0][0]}-{ek[-1][0]})", 1 if g_buku > 8 else -1 if g_buku < 0 else 0)
        if sekali:
            catat(f"Laba {th[-1]} melonjak {g_laba:+.0f}%: untuk holding biasanya karena "
                     "revaluasi/penjualan investasi, tidak dipakai sebagai ukuran")
    elif sekali:
        catat(f"PERHATIAN: laba melonjak {g_laba:+.0f}%. Bisa karena keuntungan sekali "
                 "(jual aset, revaluasi), jadi PER/ROE tahun ini belum tentu berulang")
    elif g_laba is not None:
        if g_laba > 10:
            catat(f"Laba tumbuh {g_laba:+.0f}% dari tahun sebelumnya", 1)
        elif g_laba < -10:
            catat(f"Laba turun {g_laba:+.0f}% dari tahun sebelumnya", -1)
            if P.get("siklikal"):
                catat("Untuk saham komoditas, laba turun sering ikut harga komoditas")
    if g_pend is not None and not abaikan_laba:
        catat(f"Pendapatan {g_pend:+.0f}% dari tahun sebelumnya", -1 if g_pend < -10 and not P.get("siklikal") else 0)

    # 4. PER sesuai profil
    if per is not None:
        if abaikan_laba:
            catat(f"PER {per:.1f}x tidak dipakai untuk perusahaan investasi")
        elif sekali:
            catat(f"PER {per:.1f}x (dari laba yang melonjak, jangan langsung dianggap murah)")
        elif P.get("siklikal") and per < P["per_murah"]:
            catat(f"PER {per:.1f}x sangat rendah: di saham komoditas bisa tanda laba di "
                     "puncak siklus, tidak diberi nilai plus")
        elif per < P["per_murah"]:
            catat(f"PER {per:.1f}x relatif murah untuk {P['nama'].lower()}", 1)
        elif per > 40:
            catat(f"PER {per:.0f}x mahal", -1)
        else:
            catat(f"PER {per:.1f}x wajar")

    # 5. PBV sesuai profil
    if pbv is not None:
        if pbv < 1 and abaikan_laba:
            catat(f"PBV {pbv:.2f}x: harga diskon {100 * (1 - pbv):.0f}% dari nilai buku", 1)
        elif pbv < 1 and P.get("pbv_rendah_biasa"):
            catat(f"PBV {pbv:.2f}x (di bawah 1 sudah umum di properti)")
        elif pbv < 1 and (roe or 0) > 5:
            catat(f"PBV {pbv:.2f}x di bawah nilai buku", 1)
        elif pbv > P["pbv_maks"] and not (profil == "bank" and (roe or 0) >= 18):
            catat(f"PBV {pbv:.1f}x tinggi untuk {P['nama'].lower()}", -1)
        else:
            catat(f"PBV {pbv:.2f}x")

    # 6. utang sesuai profil
    if der is not None and P["der"] is not None:
        if der > P["der"]:
            catat(f"Utang besar (DER {der:.1f}x, batas profil {P['der']}x)", -1)
        elif der < 0.5:
            catat(f"Utang kecil (DER {der:.2f}x)")
    elif profil == "bank":
        catat("DER tidak dipakai untuk bank")

    # 7. dividen
    batas_div = 4 if profil == "defensif" or profil == "bank" else 3
    if yld >= batas_div:
        catat(f"Dividen 12 bulan {yld:.1f}% dari harga", 1)
    elif yld > 0:
        catat(f"Dividen 12 bulan {yld:.1f}%")
    catat(f"(laporan tahun buku {th[-1]}; sumber Yahoo, cocokkan dengan idx.co.id)")
    s = max(-5, min(5, s))
    riwayat = [(t, lap[t].get("TotalRevenue"), lap[t].get("NetIncome")) for t in th]
    return {"f_skor": s, "f_alasan": a, "f_poin": poin, "per": per, "pbv": pbv, "roe": roe, "der": der,
            "g_laba": g_laba, "g_pend": g_pend, "g_buku": g_buku, "yield": yld, "mcap": mcap,
            "f_tahun": th[-1], "riwayat": riwayat}


# ---------------------------------------------------------------- siklus
def siklus(b):
    """b = data harian lengkap (dict t,c,h,l). Kinerja tahunan, musiman bulanan,
    bulan terendah/tertinggi tahunan, dan posisi harga sekarang dalam siklus."""
    akhir_bulan, per_tahun = {}, {}
    for r in b:
        akhir_bulan[(r["t"].year, r["t"].month)] = r["c"]
        per_tahun.setdefault(r["t"].year, []).append(r)
    kb = sorted(akhir_bulan)
    bulanan = {}
    for k1, k0 in zip(kb[1:], kb[:-1]):
        bulanan.setdefault(k1[1], []).append(akhir_bulan[k1] / akhir_bulan[k0] - 1)
    musim = [{"bulan": m, "rata": 100 * sum(x) / len(x),
              "naik": 100 * sum(1 for v in x if v > 0) / len(x), "n": len(x)}
             if (x := bulanan.get(m)) else None for m in range(1, 13)]

    tahunan, bulan_rendah, bulan_tinggi = [], Counter(), Counter()
    tahun = sorted(per_tahun)
    for y in tahun:
        rs = per_tahun[y]
        awal = per_tahun[y - 1][-1]["c"] if y - 1 in per_tahun else rs[0]["c"]
        tahunan.append((y, 100 * (rs[-1]["c"] / awal - 1), y == b[-1]["t"].year))
        if len(rs) > 200:                                   # hanya tahun penuh
            bulan_rendah[min(rs, key=lambda r: r["l"])["t"].month] += 1
            bulan_tinggi[max(rs, key=lambda r: r["h"])["t"].month] += 1

    penuh = [t for t in tahunan if not t[2]]
    naik = sum(1 for t in penuh if t[1] > 0)
    # setelah tahun turun, seberapa sering tahun berikutnya naik?
    pasangan = list(zip(penuh[:-1], penuh[1:]))
    stl_turun = [b2[1] > 0 for b1, b2 in pasangan if b1[1] < 0]
    tertinggi = max(r["h"] for r in b)
    c = b[-1]["c"]
    bln_kini, bln_depan = b[-1]["t"].month, b[-1]["t"].month % 12 + 1
    a = []
    if penuh:
        a.append(f"Naik di {naik} dari {len(penuh)} tahun penuh; rata-rata "
                 f"{sum(t[1] for t in penuh) / len(penuh):+.0f}%/tahun")
    if stl_turun:
        a.append(f"Setelah tahun turun, tahun berikutnya naik {sum(stl_turun)} dari "
                 f"{len(stl_turun)} kali")
    if bulan_rendah:
        m, n = bulan_rendah.most_common(1)[0]
        a.append(f"Titik terendah tahunan paling sering di bulan {BULAN[m - 1]} "
                 f"({n} dari {sum(bulan_rendah.values())} tahun)")
    if bulan_tinggi:
        m, n = bulan_tinggi.most_common(1)[0]
        a.append(f"Titik tertinggi tahunan paling sering di bulan {BULAN[m - 1]} "
                 f"({n} dari {sum(bulan_tinggi.values())} tahun)")
    for m in (bln_kini, bln_depan):
        x = musim[m - 1]
        if x and x["n"] >= 5:
            a.append(f"Bulan {BULAN[m - 1]}: naik {x['naik']:.0f}% dari {x['n']} tahun, "
                     f"rata-rata {x['rata']:+.1f}%")
    a.append(f"Harga sekarang {100 * (c / tertinggi - 1):+.0f}% dari puncak sejak {tahun[0]} "
             f"({tertinggi:,.0f})")
    # skor siklus -2..+2: musim bulan ini+depan dan pola setelah tahun turun
    s = 0
    for m in (bln_kini, bln_depan):
        x = musim[m - 1]
        if x and x["n"] >= 8:
            s += 1 if x["naik"] >= 65 and x["rata"] > 0 else -1 if x["naik"] <= 35 else 0
    s = max(-2, min(2, s))
    return {"c_skor": s, "c_alasan": a, "tahunan": tahunan, "musim": musim,
            "bulan_rendah": dict(bulan_rendah), "bulan_tinggi": dict(bulan_tinggi)}


# ---------------------------------------------------------------- grafik
def grafik_tahunan(tahunan):
    if not tahunan:
        return ""
    W, H, T = 330, 150, 60
    m = max(abs(t[1]) for t in tahunan) or 1
    m = min(m, 300)
    lb = (W - 20) / len(tahunan)
    out = [f'<svg viewBox="0 0 {W} {H + 20}" class="kecil"><text x="4" y="12" class="lbl">'
           'Kinerja per tahun</text>'
           f'<line x1="10" x2="{W - 10}" y1="{T + 20}" y2="{T + 20}" class="kisi"/>']
    for i, (y, r, jalan) in enumerate(tahunan):
        tinggi = min(abs(r), 300) / m * T
        x = 10 + i * lb
        yy = T + 20 - tinggi if r >= 0 else T + 20
        kelas = "vn2" if r >= 0 else "vt2"
        out.append(f'<rect x="{x + 1:.1f}" y="{yy:.1f}" width="{lb - 2:.1f}" height="{tinggi:.1f}" '
                   f'class="{kelas}{" jalan" if jalan else ""}"><title>{y}: {r:+.0f}%</title></rect>')
        if len(tahunan) <= 16:
            out.append(f'<text x="{x + lb / 2:.1f}" y="{H + 14}" class="lbl" text-anchor="middle">'
                       f'{str(y)[2:]}</text>')
    out.append("</svg>")
    return "".join(out)


def grafik_musim(musim, bulan_kini):
    W, H, T = 330, 150, 55
    nilai = [abs(x["rata"]) for x in musim if x]
    m = max(nilai) if nilai else 1
    lb = (W - 20) / 12
    out = [f'<svg viewBox="0 0 {W} {H + 20}" class="kecil"><text x="4" y="12" class="lbl">'
           'Rata-rata per bulan (% tahun naik)</text>'
           f'<line x1="10" x2="{W - 10}" y1="{T + 25}" y2="{T + 25}" class="kisi"/>']
    for i, x in enumerate(musim):
        px = 10 + i * lb
        if x:
            tinggi = abs(x["rata"]) / m * T
            yy = T + 25 - tinggi if x["rata"] >= 0 else T + 25
            out.append(f'<rect x="{px + 2:.1f}" y="{yy:.1f}" width="{lb - 4:.1f}" '
                       f'height="{tinggi:.1f}" class="{"vn2" if x["rata"] >= 0 else "vt2"}'
                       f'{" jalan" if i + 1 == bulan_kini else ""}">'
                       f'<title>{BULAN[i]}: {x["rata"]:+.1f}%, naik {x["naik"]:.0f}%</title></rect>'
                       f'<text x="{px + lb / 2:.1f}" y="{H}" class="lbl" text-anchor="middle">'
                       f'{x["naik"]:.0f}</text>')
        out.append(f'<text x="{px + lb / 2:.1f}" y="{H + 14}" class="lbl{" tebal" if i + 1 == bulan_kini else ""}" '
                   f'text-anchor="middle">{BULAN[i][0]}</text>')
    out.append("</svg>")
    return "".join(out)


def tabel_keuangan(riwayat):
    if not riwayat:
        return ""
    t = lambda v: "-" if v is None else f"{v / 1e12:,.2f} T" if abs(v) >= 1e12 else f"{v / 1e9:,.0f} M"
    baris = "".join(f"<tr><td>{y}</td><td>{t(p)}</td><td>{t(l)}</td></tr>" for y, p, l in riwayat)
    return (f'<table class="keu"><tr><th>Tahun</th><th>Pendapatan</th><th>Laba bersih</th></tr>'
            f"{baris}</table>")
