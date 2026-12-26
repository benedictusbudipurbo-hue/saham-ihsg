"""
Ringkasan emiten: satu kartu per saham, hanya sorotan yang informatif dan
menunjukkan arah pertumbuhan (hasil/ringkasan_<tgl>.html).

Isi tiap kartu:
1. Kesimpulan satu kalimat (dirakit dari aturan, bukan pendapat).
2. Enam angka kunci, disesuaikan profil industri (holding: harga/kas bersih dan
   P/BV; bank: PER, PBV, ROE; lainnya: PER, ROE).
3. Pertumbuhan per kuartal: pendapatan, laba usaha, laba bersih (Yahoo
   fundamentals-timeseries kuartalan, biasanya 5 kuartal terakhir).
4. Karakter dari sejarah harga sendiri (tumbuh stabil / siklikal / investasi /
   spekulatif / campuran) + apa yang terjadi dulu setiap kali harga turun
   sedalam sekarang.
5. Pembanding sejenis: bank vs bank, holding vs holding, sisanya per sektor;
   kekuatan kelompok vs IHSG 3 bulan.
6. Naik / Mendatar / Turun dari skenario.py, dan hal yang perlu dipantau.

Alat belajar, bukan rekomendasi beli/jual.
"""
import html
import json
import os
import statistics
import time
from datetime import date

import fundamental as F
import sektor as K

FOLDER = os.path.dirname(os.path.abspath(__file__))
JENIS_Q = ["quarterlyOperatingRevenue", "quarterlyNetIncomeCommonStockholders",
           "quarterlyOperatingIncome", "quarterlyCashAndCashEquivalents",
           "quarterlyTotalDebt", "quarterlyStockholdersEquity", "quarterlyMinorityInterest",
           "quarterlyOrdinarySharesNumber", "quarterlyGrossProfit", "quarterlyNetInterestIncome",
           "quarterlyPretaxIncome", "quarterlyTaxProvision", "quarterlyMinorityInterests",
           "quarterlyCostOfRevenue"]
KARAKTER_WARNA = {"tumbuh stabil": "#3fb950", "siklikal": "#d29922", "investasi": "#58a6ff",
                  "spekulatif": "#f85149", "campuran": "#a371f7", "baru": "#8b949e"}


# ---------------------------------------------------------------- data kuartalan
def ambil_kuartal(kode):
    """{jenis: [(tanggal, nilai rupiah)]}, disimpan di cache harian."""
    folder = os.path.join(FOLDER, "cache", date.today().isoformat())
    os.makedirs(folder, exist_ok=True)
    berkas = os.path.join(folder, f"{kode}_kuartal2.json")
    if os.path.exists(berkas):
        with open(berkas, encoding="utf-8") as f:
            return gabung_arsip(kode, json.load(f))
    url = ("https://query2.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/"
           f"timeseries/{kode}.JK?type={','.join(JENIS_Q)}&period1=1609459200"
           f"&period2={int(time.time()) + 86400}")
    d = F._ambil_json(url)
    out = {}
    for hasil in d["timeseries"]["result"] or []:
        j = hasil["meta"]["type"][0]
        seri = []
        for x in hasil.get(j) or []:
            if x and x.get("reportedValue"):
                v = x["reportedValue"]["raw"]
                if j != "quarterlyOrdinarySharesNumber":
                    v *= F.kurs(x.get("currencyCode") or "IDR")
                seri.append((x["asOfDate"], v))
        out[j.replace("quarterly", "")] = sorted(seri)
    with open(berkas, "w", encoding="utf-8") as f:
        json.dump(out, f)
    return gabung_arsip(kode, out)


def kuartal_bersih(ni):
    """Yahoo kadang memberi laba KUMULATIF (mis. 9 bulan) untuk satu kuartal. Bila satu nilai jauh di atas
    kuartal lain dan kira-kira sama dengan jumlah kuartal sebelumnya di tahun yang sama + satu kuartal biasa,
    kurangi kuartal-kuartal sebelumnya itu. ni = [(tanggal iso, nilai)] urut."""
    out = []
    for i, (d, v) in enumerate(ni):
        lain = [abs(x) for j, (_, x) in enumerate(ni) if j != i]
        med = statistics.median(lain) if lain else 0
        if med and v > 2 * med:
            sebelum = [x for d2, x in ni[:i] if d2[:4] == d[:4]]
            # hanya bila SEMUA kuartal sebelumnya di tahun itu ada (mis. Sep butuh Mar + Jun)
            if sebelum and len(sebelum) == int(d[5:7]) // 3 - 1:
                v2 = v - sum(sebelum)
                if 0.5 * med <= v2 <= 1.6 * med:      # sempit: laba luar biasa yang asli tidak ikut "dibetulkan"
                    v = v2
        out.append((d, v))
    return out



ARUS = {"OperatingRevenue", "NetIncomeCommonStockholders", "OperatingIncome", "PretaxIncome", "GrossProfit",
        "CostOfRevenue", "MinorityInterests", "TotalRevenue", "NetIncome", "TaxProvision"}


def gabung_arsip(kode, baru):
    """Yahoo hanya memberi ±5 kuartal terakhir. Setiap kuartal yang pernah diambil
    disimpan permanen di arsip_kuartal/<KODE>.json, jadi riwayat makin panjang
    setiap kali laporan dijalankan (di awan, folder ini ikut disimpan ke repo)."""
    folder = os.path.join(FOLDER, "arsip_kuartal")
    os.makedirs(folder, exist_ok=True)
    berkas = os.path.join(folder, f"{kode}.json")
    arsip = {}
    if os.path.exists(berkas):
        with open(berkas, encoding="utf-8") as f:
            arsip = json.load(f)
    for j, seri in baru.items():
        arsip.setdefault(j, {}).update({t: v for t, v in seri})
    with open(berkas, "w", encoding="utf-8") as f:
        json.dump(arsip, f, sort_keys=True)
    # angka arus (laba, pendapatan) yang ternyata kumulatif diperbaiki saat dibaca; arsip tetap mentah
    return {j: (kuartal_bersih(sorted(d.items())) if j in ARUS else sorted(d.items())) for j, d in arsip.items()}


def label_q(tgl):
    return f"Q{(int(tgl[5:7]) - 1) // 3 + 1}'{tgl[2:4]}"


def tumbuh_q(seri):
    """Kuartal terakhir dibanding kuartal yang sama tahun lalu (YoY); bila tidak
    ada, dibanding kuartal paling awal yang tersedia. -> (persen, teks) / None."""
    if len(seri) < 2:
        return None
    t1, v1 = seri[-1]
    lalu = f"{int(t1[:4]) - 1}{t1[4:]}"
    pas = next((x for x in seri if x[0] == lalu), None)
    t0, v0 = pas or seri[-2]
    if v0 is None or v0 <= 0 or v1 is None:
        return None
    return 100 * (v1 / v0 - 1), f"{label_q(t1)} vs {label_q(t0)} {'YoY' if pas else 'QoQ'}"


def terakhir(q, j):
    s = q.get(j) or []
    return s[-1][1] if s else None


# ---------------------------------------------------------------- format
def rp_t(v):
    if v is None:
        return "–"
    a = abs(v)
    if a >= 1e12:
        return f"Rp{v / 1e12:,.1f}T".replace(",", "#").replace(".", ",").replace("#", ".")
    return f"Rp{ribu(v / 1e9)}M".replace(",", ".")


def pct(v, tanda=True):
    if v is None:
        return "–"
    return (f"{v:+.1f}%" if tanda else f"{v:.1f}%").replace(".", ",")


def x_(v, d=2):
    return "–" if v is None else f"{v:.{d}f}x".replace(".", ",")


def ribu(v):
    return f"{v:,.0f}".replace(",", ".")


def e(s):
    return html.escape(str(s))


# ---------------------------------------------------------------- isi kartu
def angka_kunci(h, q):
    harga = h["harga"]
    saham = terakhir(q, "OrdinarySharesNumber")
    mcap = harga * saham if saham else h.get("mcap")
    kas, utang = terakhir(q, "CashAndCashEquivalents"), terakhir(q, "TotalDebt") or 0
    kas_bersih = kas - utang if kas is not None else None
    ekuitas = terakhir(q, "StockholdersEquity")
    pbv_q = mcap / ekuitas if mcap and ekuitas and ekuitas > 0 else h.get("pbv")
    laba4 = [v for _, v in (q.get("NetIncomeCommonStockholders") or [])[-4:]]
    laba_ttm = sum(laba4) if len(laba4) == 4 else None
    per_ttm = mcap / laba_ttm if mcap and laba_ttm and laba_ttm > 0 else None
    g_pend = tumbuh_q(q.get("OperatingRevenue") or [])
    g_laba = tumbuh_q(q.get("NetIncomeCommonStockholders") or [])
    g_usaha = tumbuh_q(q.get("OperatingIncome") or [])
    return {"mcap": mcap, "kas_bersih": kas_bersih, "pbv": pbv_q, "per": per_ttm,
            "laba_ttm": laba_ttm, "g_pend": g_pend, "g_laba": g_laba, "g_usaha": g_usaha,
            "minoritas": terakhir(q, "MinorityInterest"), "ekuitas": ekuitas}


def ubin(h, a):
    """Enam angka sesuai profil."""
    p = h["profil"]
    t = [("Market cap", rp_t(a["mcap"]), "")]
    if p == "investasi":
        hk = a["mcap"] / a["kas_bersih"] if a["mcap"] and a["kas_bersih"] and a["kas_bersih"] > 0 else None
        t += [("Kas bersih", rp_t(a["kas_bersih"]), "biru"),
              ("Harga / kas bersih", x_(hk), "hijau" if hk and hk < 1 else ""),
              ("P/BV", x_(a["pbv"]), "hijau" if a["pbv"] and a["pbv"] < 1 else ""),
              ("Nilai buku / th", pct(h.get("g_buku")), ""),
              ("Dividend yield", pct(h.get("yield"), False), "")]
    else:
        t += [("PER (4 kuartal)", x_(a["per"], 1), ""),
              ("P/BV", x_(a["pbv"]), ""),
              ("ROE", pct(h.get("roe"), False), "hijau" if (h.get("roe") or 0) >= 15 else ""),
              ("Laba 4 kuartal", rp_t(a["laba_ttm"]), "merah" if a["laba_ttm"] is not None and a["laba_ttm"] <= 0 else ""),
              ("Dividend yield", pct(h.get("yield"), False), "")]
    return "".join(f'<div class="ubin"><span>{e(n)}</span><b class="{w}">{e(v)}</b></div>' for n, v, w in t)


def kesimpulan(h, a, rs, sk):
    """Judul satu kalimat + kalimat penjelas, dirakit dari aturan."""
    p = h["profil"]
    gp = a["g_pend"][0] if a["g_pend"] else None
    gl = a["g_laba"][0] if a["g_laba"] else None
    laba_akhir = terakhir_seri(h, "laba")
    # bagian tumbuh
    gu = a["g_usaha"][0] if a["g_usaha"] else None
    q = h.get("_q") or {}
    oi_akhir = terakhir(q, "OperatingIncome")
    if laba_akhir is not None and laba_akhir < 0:
        tumbuh = "masih rugi di kuartal terakhir"
    elif gu is not None and gu >= 15 and oi_akhir and laba_akhir is not None and laba_akhir < 0.4 * oi_akhir:
        tumbuh = "laba usaha membaik, tapi belum sampai ke laba bersih"
    elif gp is not None and gl is not None and gp >= 8 and gl >= 8:
        tumbuh = "pendapatan dan laba sama-sama tumbuh"
    elif gp is not None and gp >= 8 and (gl is None or gl < 0):
        tumbuh = "pendapatan naik, laba belum ikut"
    elif gp is not None and gp <= -8:
        tumbuh = "pendapatan menyusut"
    elif gl is not None and gl >= 15:
        tumbuh = "laba tumbuh lebih cepat dari pendapatan"
    elif gp is not None and gl is not None and gp >= 3 and gl >= 3:
        tumbuh = "pendapatan dan laba tumbuh moderat"
    else:
        tumbuh = "pertumbuhan datar"
    # bagian harga
    if p == "investasi" and a["pbv"] and a["pbv"] < 1:
        harga = f"Diskon {100 * (1 - a['pbv']):.0f}% dari nilai buku"
    elif a["per"] and rs and rs.get("per"):
        r = a["per"] / rs["per"]
        harga = ("Lebih murah dari rekan sejenis" if r < 0.8 else
                 "Lebih mahal dari rekan sejenis" if r > 1.25 else "Harga setara rekan sejenis")
    elif a["pbv"] and rs and rs.get("pbv"):
        harga = "P/BV di bawah rekan sejenis" if a["pbv"] < 0.8 * rs["pbv"] else "Valuasi sekelas rekan sejenis"
    else:
        harga = "Valuasi sulit dibandingkan"
    sambung = ", tapi " if ("rugi" in tumbuh or ("belum" in tumbuh and "tapi" not in tumbuh) or "menyusut" in tumbuh or "datar" in tumbuh) \
        and ("murah" in harga.lower() or "diskon" in harga.lower()) else "; " if "tapi" in tumbuh else ", "
    judul = f"{harga}{sambung}{tumbuh}."
    bagian = []
    if a["g_pend"]:
        bagian.append(f"Pendapatan {pct(a['g_pend'][0])} ({a['g_pend'][1]})")
    if a["g_usaha"]:
        bagian.append(f"laba usaha {pct(a['g_usaha'][0])}")
    if a["g_laba"]:
        bagian.append(f"laba bersih {pct(a['g_laba'][0])}")
    kalimat = ", ".join(bagian) + "." if bagian else "Data kuartalan tidak tersedia di Yahoo."
    if p == "investasi" and a["minoritas"] and a["ekuitas"]:
        kalimat += (f" Angka konsolidasi: kepentingan minoritas {rp_t(a['minoritas'])}, jadi sebagian kas "
                    "milik anak usaha dan diskon riilnya lebih kecil dari yang terlihat.")
    if sk:
        kalimat += f" Arah harga 3 bulan: {sk['arah']}."
    return judul[0].upper() + judul[1:], kalimat


def terakhir_seri(h, jenis):
    q = h.get("_q") or {}
    s = q.get("NetIncomeCommonStockholders") or []
    return s[-1][1] if s else None


def svg_kuartal(q):
    pend = q.get("OperatingRevenue") or []
    laba = dict(q.get("NetIncomeCommonStockholders") or [])
    usaha = dict(q.get("OperatingIncome") or [])
    tgl = [t for t, _ in pend] or sorted(laba)
    tgl = tgl[-8:]
    if len(tgl) < 2:
        return '<p class="redup">Data kuartalan tidak tersedia.</p>'
    pd_ = dict(pend)
    W, H1, H2, kiri = 640, 120, 90, 8
    lebar = (W - 2 * kiri) / len(tgl)
    bw = lebar * 0.62
    mp = max([pd_.get(t) or 0 for t in tgl] + [1])
    ml = max([abs(laba.get(t) or 0) for t in tgl] + [abs(usaha.get(t) or 0) for t in tgl] + [1])
    o = [f'<svg viewBox="0 0 {W} {H1 + H2 + 60}" class="grafik">']
    nol = H1 + 30 + H2 * 0.75                                   # garis nol laba
    for i, t in enumerate(tgl):
        x = kiri + i * lebar + (lebar - bw) / 2
        v = pd_.get(t)
        if v:
            hh = (H1 - 18) * v / mp
            o.append(f'<rect x="{x:.1f}" y="{H1 - hh:.1f}" width="{bw:.1f}" height="{hh:.1f}" rx="3" fill="#58a6ff"/>'
                     f'<text x="{x + bw / 2:.1f}" y="{H1 - hh - 4:.1f}" class="t" text-anchor="middle">{ribu(v / 1e9)}</text>'.replace(",", "."))
        v = laba.get(t)
        if v is not None:
            hh = (H2 * 0.7) * abs(v) / ml
            y = nol - hh if v >= 0 else nol
            o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw * 0.48:.1f}" height="{max(hh, 1.5):.1f}" rx="2" '
                     f'fill="{"#e6edf3" if v >= 0 else "#f0883e"}"/>'
                     f'<text x="{x + bw * 0.24:.1f}" y="{(y - 4) if v >= 0 else (y + hh + 12):.1f}" class="t" '
                     f'text-anchor="middle">{ribu(v / 1e9)}</text>'.replace(",", "."))
        v = usaha.get(t)
        if v is not None:
            hh = (H2 * 0.7) * abs(v) / ml
            y = nol - hh if v >= 0 else nol
            o.append(f'<rect x="{x + bw * 0.52:.1f}" y="{y:.1f}" width="{bw * 0.48:.1f}" height="{max(hh, 1.5):.1f}" rx="2" '
                     f'fill="#3fb950" opacity=".85"/>')
        o.append(f'<text x="{x + bw / 2:.1f}" y="{H1 + H2 + 52}" class="t" text-anchor="middle">{label_q(t)}</text>')
    o.append(f'<line x1="0" x2="{W}" y1="{nol:.1f}" y2="{nol:.1f}" stroke="#30363d"/>')
    o.append("</svg>")
    return "".join(o)


def blok_karakter(h):
    kar = h["karakter"]
    w = KARAKTER_WARNA.get(kar, "#8b949e")
    baris = [f'<span class="pil" style="background:{w}22;color:{w};border-color:{w}">{e(kar)}</span> '
             f'<span class="redup">{e(h["karakter_ket"])}</span>']
    k = h.get("koreksi")
    if k and k.get("n", 0) >= 3:
        kuat = h["karakter"] == "tumbuh stabil"
        baris.append(f'<p{" class=sorot" if kuat else ""}>Sekarang {-k["kini"]:.0f}% di bawah puncak 52 minggu. '
                     f'Dulu, pada <b>{k["n"]} episode</b> turun sedalam ini, setahun kemudian harga naik '
                     f'<b>{k["naik"]:.0f}%</b> kali (median {pct(k["median"])}).'
                     + (" Untuk tipe tumbuh stabil, koreksi seperti ini dulu lebih sering pulih (bukan jaminan)."
                        if kuat and k["naik"] >= 70 else "") + '</p>')
    elif k and k.get("kini", 0) <= -10:
        baris.append(f'<p>Sekarang {-k["kini"]:.0f}% di bawah puncak 52 minggu; kejadian serupa terlalu jarang untuk disimpulkan.</p>')
    elif k:
        baris.append(f'<p>Harga hanya {k["kini"]:.0f}% dari puncak 52 minggu (belum koreksi dalam).</p>')
    if h.get("cagr") is not None:
        baris.append(f'<p class="redup">Rata-rata {pct(h["cagr"])}/tahun selama {h["th_cagr"]:.0f} tahun; '
                     f'naik di {h["naik_th_pct"]:.0f}% tahun kalender.</p>' if h.get("naik_th_pct") is not None else "")
    return "".join(baris)


def blok_pembanding(h, rekan, rs, ihsg_r3m, a):
    kel = K.kelompok(h)
    lik = sorted([x for x in rekan if x["kode"] != h["kode"]], key=lambda x: -x["nilai20"])[:4]
    abaikan = K.PROFIL[h["profil"]].get("abaikan_laba")
    kolom = ([] if abaikan else [("PER", "per", 1)]) + [("P/BV", "pbv", 2)] + ([] if abaikan else [("ROE", "roe", None)]) + [("3 bln", "r3m", None)]

    def sel(x, kunci, d):
        v = x.get(kunci)
        if v is None:
            return "–"
        if kunci == "per" and abaikan:
            return "–"
        return x_(v, d) if d else pct(v, kunci == "r3m")
    kepala = "".join(f"<th>{n}</th>" for n, _, _ in kolom)
    sini = {**h, "per": a["per"] or h.get("per"), "pbv": a["pbv"]}
    baris = [f'<tr class="ini"><td>{e(h["kode"])}</td>' + "".join(f"<td>{sel(sini, k, d)}</td>" for _, k, d in kolom) + "</tr>"]
    baris += [f'<tr><td>{e(x["kode"])}</td>' + "".join(f"<td>{sel(x, k, d)}</td>" for _, k, d in kolom) + "</tr>" for x in lik]
    if rs:
        baris.append(f'<tr class="med"><td>median {rs["jumlah"]}</td>'
                     + "".join(f"<td>{sel(rs, k, d)}</td>" for _, k, d in kolom) + "</tr>")
    kuat = ""
    if rs and rs.get("r3m") is not None and ihsg_r3m is not None:
        m = max(abs(rs["r3m"]), abs(ihsg_r3m), abs(h.get("r3m") or 0), 1)
        def bar(nm, v, w):
            lb = 45 * abs(v) / m
            return (f'<div class="bar"><span>{e(nm)}</span><div class="jalur"><i style="left:{50 if v >= 0 else 50 - lb:.1f}%;'
                    f'width:{lb:.1f}%;background:{w}"></i></div><b>{pct(v)}</b></div>')
        beda = rs["r3m"] - ihsg_r3m
        kuat = (bar(h["kode"], h.get("r3m") or 0, "#e6edf3") + bar(f"Kelompok {kel}", rs["r3m"], "#58a6ff")
                + bar("IHSG", ihsg_r3m, "#8b949e")
                + f'<p class="redup">Kelompok {e(kel)} {"lebih kuat" if beda > 0 else "lebih lemah"} '
                  f'{pct(abs(beda), False).rstrip("%")} poin dari IHSG dalam 3 bulan.</p>')
    return (f'<h4>Pembanding sejenis: {e(kel)}</h4><table><tr><th></th>{kepala}</tr>{"".join(baris)}</table>'
            f'<h4>Kekuatan 3 bulan</h4>{kuat}')


def angka_id(t):
    """'5,600' -> '5.600' dan '2.0 bulan' -> '2,0 bulan' untuk teks dari skenario.py."""
    import re
    t = re.sub(r"(\d)\.(\d)", r"\1§\2", t)
    t = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", ".", t)
    return t.replace("§", ",")


def blok_skenario(sk, h=None):
    if not sk:
        return ""
    nama = {"Naik": ("Bull", "naik"), "Mendatar": ("Base", "datar"), "Turun": ("Bear", "turun")}
    out = []
    for s in sk["skenario"]:
        n, kls = nama[s["nama"]]
        out.append(f'<div class="sken {kls}"><b>{n} · {s["p"]:.0f}%</b><p>' + angka_id(
            f'{e(s["syarat"])}. Target {e(s["target"])}, {e(s["waktu"].split(" (")[0])}. Batal: {e(s["batal"].lower())}.')
            + '</p></div>')
    al, wk = alasan_harga(h or {}, sk)
    kepala = (f'<div class="kotak"><h4>Arah harga 3 bulan: {e(sk["arah"])}</h4><p>{e(al)}</p>'
              f'<p class="redup">⏱ {e(wk)}</p></div>') if al else ""
    return kepala + '<div class="tiga">' + "".join(out) + "</div>"


def pantau(h, a, sk):
    t = []
    q = h.get("_q") or {}
    s = q.get("OperatingRevenue") or q.get("NetIncomeCommonStockholders") or []
    if s:
        akhir = s[-1][0]
        th, bl = int(akhir[:4]), int(akhir[5:7])
        bl_next, th_next = (bl + 3, th) if bl < 12 else (3, th + 1)
        t.append(f"Laporan Q{(bl_next - 1) // 3 + 1} {th_next}: apakah {('laba kembali tumbuh' if a['g_laba'] and a['g_laba'][0] < 0 else 'pertumbuhan berlanjut')}"
                 + (", laba usaha bukan sekali-saja" if h["profil"] == "investasi" else ""))
    if sk:
        atas_ = sk["atas"][0][0] if sk["atas"] else sk["naik_t"]
        bawah_ = sk["bawah"][0][0] if sk["bawah"] else sk["turun_t"]
        t.append(f"Batas harga: tembus {ribu(atas_)} dengan volume = tanda naik; tutup di bawah {ribu(bawah_)} = tanda turun")
        if sk.get("broker") and sk["broker"].get("ada"):
            t.append("Broker summary terbaru: siapa mengumpulkan vs melepas")
        else:
            t.append("Ekspor broker summary ke folder broker/ untuk melihat siapa yang memegang (jejak volume OBV/CMF tidak berguna di uji mundur)")
    if h["profil"] == "investasi":
        t.append("Nilai pasar anak usaha yang tercatat × % kepemilikan vs market cap (sum-of-the-parts)")
    if h["profil"] == "bank":
        t.append("Kualitas kredit (NPL) dan pertumbuhan kredit di laporan berikut")
    if h.get("b_skor", 0) < 0:
        t.append("Ada berita bernada negatif: baca di laporan harian")
    return "".join(f"<li>{e(x)}</li>" for x in t[:4])


# ---------------------------------------------------------------- KPI: arah, perkiraan, akar masalah
def tgl_berikut(tgl):
    """Akhir kuartal berikutnya dari 'YYYY-MM-DD'."""
    th, bl = int(tgl[:4]), int(tgl[5:7])
    bl, th = (bl + 3, th) if bl < 12 else (3, th + 1)
    return f"{th}-{bl:02d}-{30 if bl in (6, 9) else 31}"


def kapan_rilis(tgl_q):
    """Batas rilis laporan di BEI: Q1 akhir Apr, Q2 akhir Jul, Q3 akhir Okt,
    tahunan (Q4) akhir Mar tahun berikutnya. Banyak emiten rilis menjelang batas."""
    th, bl = int(tgl_q[:4]), int(tgl_q[5:7])
    return {3: f"akhir Apr {th}", 6: f"akhir Jul {th}", 9: f"akhir Okt {th}",
            12: f"akhir Mar {th + 1}"}[bl]


def satu_tahun_lalu(tgl):
    return f"{int(tgl[:4]) - 1}{tgl[4:]}"


def rp_m(v):
    return "–" if v is None else f"{ribu(v / 1e9)}".replace(",", ".").replace("-", "−")


def kpi_seri(q, h):
    """Daftar (nama, seri) sesuai profil."""
    out = [("Pendapatan", q.get("OperatingRevenue") or [])]
    if h["profil"] == "bank" and q.get("NetInterestIncome"):
        out.append(("Pendapatan bunga bersih", q["NetInterestIncome"]))
    rev = dict(q.get("OperatingRevenue") or [])
    gp = q.get("GrossProfit") or []
    if gp and rev:
        out.append(("Margin kotor", [(t, 100 * v / rev[t]) for t, v in gp if rev.get(t)]))
    if q.get("OperatingIncome"):
        out.append(("Laba usaha", q["OperatingIncome"]))
    elif q.get("PretaxIncome"):
        out.append(("Laba sebelum pajak", q["PretaxIncome"]))
    out.append(("Laba bersih", q.get("NetIncomeCommonStockholders") or []))
    return [(n, s) for n, s in out if len(s) >= 3]


def arah_kpi(nama, seri):
    """Status sekarang + perkiraan kuartal depan (kasar, tidak diuji)."""
    persen = nama.startswith("Margin")
    nilai = [v for _, v in seri]
    akhir_t, akhir = seri[-1]
    d = dict(seri)
    beda = [b - a for a, b in zip(nilai[:-1], nilai[1:])]
    skala = max(abs(akhir), statistics.mean(abs(x) for x in nilai) or 1)
    if persen:
        tren = statistics.mean(beda[-2:])
        status = "naik" if tren > 1 else "turun" if tren < -1 else "stabil"
    else:
        tren = statistics.mean(beda[-2:]) / skala
        status = "naik" if tren > 0.05 else "turun" if tren < -0.05 else "stabil"
    t_dep = tgl_berikut(akhir_t)
    lalu_dep, lalu_kini = d.get(satu_tahun_lalu(t_dep)), d.get(satu_tahun_lalu(akhir_t))
    if not persen and lalu_dep is not None and lalu_kini and lalu_kini > 0 and akhir > 0:
        g = max(-0.5, min(1.0, akhir / lalu_kini - 1))          # pola musiman x pertumbuhan YoY
        perk, cara = lalu_dep * (1 + g), f"{label_q(satu_tahun_lalu(t_dep))} × pertumbuhan YoY {pct(100 * g)}"
    else:
        perk, cara = akhir + statistics.mean(beda[-2:]), "kelanjutan tren 2 kuartal terakhir"
    lebar = max(statistics.mean(abs(x) for x in beda), (1 if persen else 0.05 * abs(perk)))
    if persen:
        arah_dep = "naik" if perk - akhir > 1 else "turun" if perk - akhir < -1 else "stabil"
    else:
        r = (perk - akhir) / (abs(akhir) or 1)
        arah_dep = "naik" if r > 0.05 else "turun" if r < -0.05 else "stabil"
    balik = (status == "turun" and arah_dep == "naik") or (status == "naik" and arah_dep == "turun")
    return {"nama": nama, "persen": persen, "akhir": akhir, "akhir_t": akhir_t, "status": status,
            "perk": perk, "lebar": lebar, "cara": cara, "arah_dep": arah_dep, "balik": balik,
            "t_dep": t_dep, "rilis": kapan_rilis(t_dep)}


def pembanding(seri):
    """(tanggal kini, tanggal pembanding, label): YoY bila ada, kalau tidak QoQ."""
    d = dict(seri)
    t1 = seri[-1][0]
    t0 = satu_tahun_lalu(t1) if satu_tahun_lalu(t1) in d else seri[-2][0]
    return t1, t0, ("YoY" if t0 == satu_tahun_lalu(t1) else "QoQ")


def akar_masalah(q, h):
    """Asal-usul perubahan, dihitung dari laporan: [(kpi, teks)]."""
    out = []
    rev = dict(q.get("OperatingRevenue") or [])
    oi = dict(q.get("OperatingIncome") or [])
    pt = dict(q.get("PretaxIncome") or [])
    tax = dict(q.get("TaxProvision") or [])
    mino = dict(q.get("MinorityInterests") or [])
    ni = dict(q.get("NetIncomeCommonStockholders") or [])
    nii = dict(q.get("NetInterestIncome") or [])
    gp = dict(q.get("GrossProfit") or [])
    # 1. pendapatan
    if len(rev) >= 2:
        t1, t0, jenis = pembanding(sorted(rev.items()))
        g = 100 * (rev[t1] / rev[t0] - 1) if rev[t0] else None
        teks = f"{label_q(t1)} Rp{rp_m(rev[t1])} M, {pct(g)} {jenis} (vs {label_q(t0)})."
        if h["profil"] == "bank" and nii.get(t1) and nii.get(t0):
            teks += (f" Pendapatan bunga bersih {pct(100 * (nii[t1] / nii[t0] - 1))} dan menyumbang "
                     f"{100 * nii[t1] / rev[t1]:.0f}% pendapatan: arahnya ikut volume kredit dan suku bunga.")
        elif h["profil"] == "siklikal":
            teks += " Untuk saham komoditas, pendapatan terutama ikut harga jual komoditas dan volume produksi."
        if gp.get(t1) and gp.get(t0) and rev[t0]:
            m1, m0 = 100 * gp[t1] / rev[t1], 100 * gp[t0] / rev[t0]
            teks += f" Margin kotor {pct(m0, False)} → {pct(m1, False)} ({'biaya pokok naik lebih cepat dari harga jual' if m1 < m0 - 1 else 'harga jual/efisiensi membaik' if m1 > m0 + 1 else 'relatif sama'})."
        out.append(("Pendapatan", teks))
    # 2. laba usaha: efek volume vs efek margin
    if len(oi) >= 2 and len(rev) >= 2:
        sama = sorted(t for t in oi if t in rev)
        if len(sama) >= 2:
            t1, t0, jenis = pembanding([(t, oi[t]) for t in sama])
            m0, m1 = oi[t0] / rev[t0], oi[t1] / rev[t1]
            ef_vol = (rev[t1] - rev[t0]) * m0
            ef_mar = rev[t1] * (m1 - m0)
            utama = "margin (efisiensi/biaya)" if abs(ef_mar) > abs(ef_vol) else "volume pendapatan"
            out.append(("Laba usaha",
                        f"{label_q(t1)} Rp{rp_m(oi[t1])} M vs {label_q(t0)} Rp{rp_m(oi[t0])} M ({jenis}). "
                        f"Dari perubahan Rp{rp_m(oi[t1] - oi[t0])} M: efek volume pendapatan Rp{rp_m(ef_vol)} M, "
                        f"efek margin Rp{rp_m(ef_mar)} M (margin usaha {pct(100 * m0, False)} → {pct(100 * m1, False)}). "
                        f"Penggerak utama: {utama}."))
    # 3. laba bersih: jembatan laba usaha -> di luar usaha -> pajak -> minoritas
    tgl = sorted(t for t in ni if t in pt)
    if tgl:
        t1 = tgl[-1]
        dasar = oi.get(t1)
        luar = pt[t1] - dasar if dasar is not None else None
        jembatan = ([("Laba usaha", dasar)] if dasar is not None else [("Laba sebelum pajak", pt[t1])])
        if luar is not None:
            jembatan.append(("Di luar usaha (bunga, investasi, kurs, lain-lain)", luar))
        jembatan += [("Pajak", -(tax.get(t1) or 0)), ("Minoritas", mino.get(t1) or 0)]
        sisa = ni[t1] - sum(v for _, v in jembatan)
        if abs(sisa) > 0.02 * max(abs(ni[t1]), 1e9):
            jembatan.append(("Lain-lain (operasi dihentikan, dsb.)", sisa))
        jembatan.append(("Laba bersih", ni[t1]))
        teks = ""
        if len(tgl) >= 2:
            t1_, t0, jenis = pembanding([(t, ni[t]) for t in tgl])
            def pos(t):
                o = oi.get(t)
                return {"usaha": o if o is not None else pt[t],
                        "di luar usaha": (pt[t] - o) if o is not None else 0,
                        "pajak": -(tax.get(t) or 0), "minoritas": mino.get(t) or 0}
            p1, p0 = pos(t1_), pos(t0)
            sumb = sorted(((k, p1[k] - p0[k]) for k in p1), key=lambda x: -abs(x[1]))
            k, v = sumb[0]
            teks = (f"Laba bersih {label_q(t1_)} Rp{rp_m(ni[t1_])} M vs {label_q(t0)} Rp{rp_m(ni[t0])} M ({jenis}). "
                    f"Akar perubahan terbesar: pos <b>{k}</b> ({'+' if v >= 0 else ''}Rp{rp_m(v)} M). "
                    + "; ".join(f"{kk} {'+' if vv >= 0 else ''}{rp_m(vv)}" for kk, vv in sumb[1:]) + ".")
            if k == "di luar usaha":
                teks += (" Artinya perubahan laba datang dari luar usaha inti (bagian laba/rugi perusahaan "
                         "asosiasi, revaluasi investasi, bunga atau kurs), bukan dari jualan.")
            elif k == "minoritas":
                teks += " Sebagian besar laba/rugi milik pemegang saham minoritas anak usaha."
        out.append(("Laba bersih", (teks, jembatan, label_q(t1))))
    return out


NAMA_PENDEK = {"Di luar usaha (bunga, investasi, kurs, lain-lain)": "Di luar usaha",
               "Lain-lain (operasi dihentikan, dsb.)": "Lain-lain", "Laba sebelum pajak": "Laba sblm pajak"}


def svg_jembatan(jem, lq):
    """Grafik air terjun: mulai dari laba usaha, tiap pos naik/turun bertahap,
    berakhir di laba bersih. Plus kalimat 'dari setiap Rp100 laba usaha ...'."""
    W, H, atas, bawah = 640, 230, 26, 46
    n = len(jem)
    lebar = (W - 20) / n
    bw = lebar * 0.6
    # posisi kumulatif
    langkah, jalan = [], 0
    for i, (nm, v) in enumerate(jem):
        if i == 0:
            a0, a1 = 0, v
            jalan = v
        elif i == n - 1:
            a0, a1 = 0, v
        else:
            a0, a1 = jalan, jalan + v
            jalan += v
        langkah.append((nm, v, a0, a1))
    vmax = max(max(a0, a1) for _, _, a0, a1 in langkah)
    vmin = min(min(a0, a1, 0) for _, _, a0, a1 in langkah)
    rentang = (vmax - vmin) or 1
    y = lambda v: atas + (H - atas - bawah) * (vmax - v) / rentang
    o = [f'<svg viewBox="0 0 {W} {H}" class="grafik">',
         f'<line x1="10" x2="{W - 10}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="#30363d"/>']
    for i, (nm, v, a0, a1) in enumerate(langkah):
        x = 10 + i * lebar + (lebar - bw) / 2
        ujung = i in (0, n - 1)
        warna = ("#58a6ff" if i == 0 else "#e6edf3" if i == n - 1 else "#3fb950" if v >= 0 else "#f0883e")
        y0, y1 = sorted((y(a0), y(a1)))
        o.append(f'<rect x="{x:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{max(y1 - y0, 1.5):.1f}" rx="3" fill="{warna}"/>')
        tanda = "" if ujung or v < 0 else "+"
        ty = y0 - 6 if (v >= 0 or ujung) else y1 + 15
        o.append(f'<text x="{x + bw / 2:.1f}" y="{ty:.1f}" text-anchor="middle" class="t" '
                 f'style="font-size:13px;font-weight:600">{tanda}{rp_m(v)}</text>')
        if i < n - 1:                                  # garis sambung ke batang berikutnya
            o.append(f'<line x1="{x + bw:.1f}" x2="{x + lebar:.1f}" y1="{y(a1):.1f}" y2="{y(a1):.1f}" '
                     f'stroke="#8b949e" stroke-dasharray="3 3"/>')
        nama = NAMA_PENDEK.get(nm, nm)
        o.append(f'<text x="{x + bw / 2:.1f}" y="{H - 26}" text-anchor="middle" class="t">{e(nama)}</text>')
    o.append(f'<text x="10" y="14" class="t" style="fill:#8b949e">Jembatan laba {lq} (Rp miliar)</text></svg>')
    awal, akhir = jem[0][1], jem[-1][1]
    kalimat = ""
    if awal and awal > 0:
        frasa = {"Di luar usaha": "pos di luar usaha (investasi, bunga, kurs)", "Pajak": "pajak",
                 "Minoritas": "jatah pemegang saham minoritas anak usaha", "Lain-lain": "pos lain-lain"}
        bagian = [f"Rp{abs(100 * v / awal):.0f} {'terpakai untuk' if v < 0 else 'tambahan dari'} "
                  f"{frasa.get(NAMA_PENDEK.get(nm, nm), nm.lower())}" for nm, v in jem[1:-1] if abs(100 * v / awal) >= 1]
        sisa = 100 * akhir / awal
        kalimat = (f'<p class="mudah">Dari setiap <b>Rp100</b> {e(jem[0][0].lower())}: ' + e(", ".join(bagian))
                   + f'. Sisa untuk pemegang saham: <b>Rp{sisa:.0f}</b>.</p>')
    return "".join(o) + kalimat


def blok_kpi(h, q):
    seri = kpi_seri(q, h)
    if not seri:
        return ""
    warna = {"naik": "#3fb950", "turun": "#f85149", "stabil": "#8b949e"}
    baris = []
    for nama, s in seri:
        k = arah_kpi(nama, s)
        f = (lambda v: f"{v:.1f}%") if k["persen"] else (lambda v: rp_m(v))
        baris.append(
            f'<tr><td>{e(nama)}</td><td>{f(k["akhir"])}<span class="redup"> {label_q(k["akhir_t"])}</span></td>'
            f'<td style="color:{warna[k["status"]]}">{k["status"]}</td>'
            f'<td><b style="color:{warna[k["arah_dep"]]}">{k["arah_dep"]}</b> {f(k["perk"] - k["lebar"])}–{f(k["perk"] + k["lebar"])}'
            f'{" <span class=balik>berbalik?</span>" if k["balik"] else ""}<div class="redup">{e(k["cara"])}</div></td>'
            f'<td>{label_q(k["t_dep"])}<div class="redup">{k["rilis"]}</div></td></tr>')
    akar = []
    for nama, isi in akar_masalah(q, h):
        if nama == "Laba bersih":
            teks, jem, lq = isi
            bar = svg_jembatan(jem, lq)
            akar.append(f'<li><b>Laba bersih</b>: {teks}<div class="jembatan">{bar}</div></li>')
        else:
            akar.append(f"<li><b>{e(nama)}</b>: {e(isi)}</li>")
    return (f'<div class="kotak"><h4>Arah KPI: sekarang, kuartal depan, dan kapan terlihat</h4>'
            f'<table class="kpi"><tr><th>KPI (Rp M)</th><th>Terakhir</th><th>Tren</th><th>Perkiraan kuartal depan</th><th>Kapan terlihat</th></tr>'
            f'{"".join(baris)}</table>'
            f'<p class="redup">Perkiraan kasar dari pola kuartal yang sama tahun lalu dikali pertumbuhan terbaru (atau kelanjutan tren). '
            f'Belum diuji ketepatannya dan tidak tahu kejadian baru; "berbalik?" = perkiraan berlawanan dengan tren sekarang. '
            f'Tanggal = batas rilis laporan di BEI.</p>'
            f'<h4>Asal-usul dan akar perubahan</h4><ul class="akar">{"".join(akar)}</ul></div>')


# ---------------------------------------------------------------- jejak panjang
def blok_jejak(h):
    """Rasa jangka panjang: harga per kuartal 15 tahun, pola Q1-Q4, dan
    pendapatan/laba tahunan yang tersedia."""
    hq = h.get("harga_q") or []
    if len(hq) < 8:
        return ""
    ret = [((y, qq), 100 * (c / hq[i - 1][1] - 1)) for i, ((y, qq), c) in enumerate(hq) if i > 0]
    W, H = 640, 150
    n = len(ret)
    lb = (W - 10) / n
    m = max(min(max(abs(v) for _, v in ret), 80), 10)
    o = [f'<svg viewBox="0 0 {W} {H + 18}" class="grafik">',
         f'<line x1="0" x2="{W}" y1="{H / 2}" y2="{H / 2}" stroke="#30363d"/>']
    for i, ((y, qq), v) in enumerate(ret):
        hh = (H / 2 - 6) * min(abs(v), m) / m
        x = 5 + i * lb
        o.append(f'<rect x="{x:.1f}" y="{H / 2 - hh if v >= 0 else H / 2:.1f}" width="{lb * 0.75:.1f}" height="{max(hh, 0.8):.1f}" '
                 f'fill="{"#3fb950" if v >= 0 else "#f85149"}"><title>Q{qq} {y}: {pct(v)}</title></rect>')
        if qq == 1 and (y % 2 == 0 or n < 30):
            o.append(f'<text x="{x:.1f}" y="{H + 14}" class="t">{y}</text>')
    o.append("</svg>")
    # pola per kuartal kalender
    per_q = {q_: [v for (y, qq), v in ret if qq == q_] for q_ in (1, 2, 3, 4)}
    pola = "".join(
        f'<td>{pct(statistics.mean(xs))}<div class="redup">naik {100 * sum(1 for x in xs if x > 0) / len(xs):.0f}% · {len(xs)}x</div></td>'
        if xs else "<td>–</td>" for xs in per_q.values())
    kini_q = (h["tanggal"].month - 1) // 3 + 1
    dep = kini_q % 4 + 1
    xs = per_q[dep]
    catatan = (f"Kuartal berikutnya (Q{dep}) dulu naik {100 * sum(1 for x in xs if x > 0) / len(xs):.0f}% dari "
               f"{len(xs)} tahun, rata-rata {pct(statistics.mean(xs))}." if len(xs) >= 5 else "")
    # tahunan
    th = [(t, r, l) for t, r, l in (h.get("riwayat") or []) if r or l]
    tahunan = ""
    if th:
        sel = []
        for i, (t, r, l) in enumerate(th):
            gr = f' <span class="redup">({pct(100 * (r / th[i - 1][1] - 1))})</span>' if i and r and th[i - 1][1] else ""
            gl = f' <span class="redup">({pct(100 * (l / th[i - 1][2] - 1))})</span>' if i and l and th[i - 1][2] and th[i - 1][2] > 0 else ""
            sel.append(f"<tr><td>{t}</td><td>{rp_t(r)}{gr}</td><td>{rp_t(l)}{gl}</td></tr>")
        tahunan = ('<h4 style="margin-top:10px">Tahunan (laporan tersedia)</h4><table><tr><th>Tahun</th><th>Pendapatan</th>'
                   f'<th>Laba bersih</th></tr>{"".join(sel)}</table>')
    jml_q = len((h.get("_q") or {}).get("NetIncomeCommonStockholders") or [])
    return (f'<div class="kotak"><h4>Jejak panjang: harga per kuartal {ret[0][0][0]}–{ret[-1][0][0]}</h4>{"".join(o)}'
            f'<table><tr><th></th><th>Q1</th><th>Q2</th><th>Q3</th><th>Q4</th></tr><tr><td>Rata-rata harga</td>{pola}</tr></table>'
            f'<p class="redup">{catatan} Pola kuartal ini lemah sebagai ramalan (lihat uji 15 tahun di Handbook), tapi memberi rasa '
            f'kapan saham ini biasanya bergerak.</p>{tahunan}'
            f'<p class="redup">Laporan kuartalan tersimpan: {jml_q} kuartal. Yahoo hanya memberi ±5 kuartal terakhir; '
            f'arsip_kuartal/ menambah satu kuartal tiap ada laporan baru, jadi grafik kuartal makin panjang dari waktu ke waktu.</p></div>')


# ---------------------------------------------------------------- anak usaha: upside / downside
def baca_anak():
    """anak_usaha.csv: induk,anak,persen,per_tanggal,sumber,catatan (isi sendiri;
    angka kepemilikan bisa berubah, cek keterbukaan informasi BEI/KSEI)."""
    import csv
    berkas = os.path.join(FOLDER, "anak_usaha.csv")
    if not os.path.exists(berkas):
        return {}
    out = {}
    with open(berkas, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["induk"].strip().upper(), []).append(r)
    return out


def blok_anak(h, a, anak_list, per_kode):
    if not anak_list:
        return ""
    baris, total, laba_bagian = [], 0, 0
    for r in anak_list:
        kode, persen = r["anak"].strip().upper(), float(r["persen"]) / 100
        x = per_kode.get(kode)
        try:
            q = ambil_kuartal(kode)
        except Exception:
            q = {}
        saham = terakhir(q, "OrdinarySharesNumber")
        mcap = (x["harga"] * saham if x and saham else (x or {}).get("mcap"))
        bagian = mcap * persen if mcap else None
        total += bagian or 0
        laba = q.get("NetIncomeCommonStockholders") or []
        k = arah_kpi("Laba bersih", laba) if len(laba) >= 3 else None
        laba4 = [v for _, v in laba[-4:]]
        if len(laba4) == 4:
            laba_bagian += sum(laba4) * persen
        r3 = x.get("r3m") if x else None
        poin = 0
        if k:
            poin += 1 if k["status"] == "naik" else -1 if k["status"] == "turun" else 0
            poin += -1 if k["akhir"] < 0 else 0
        if r3 is not None:
            poin += 1 if r3 > 5 else -1 if r3 < -5 else 0
        label = ("upside" if poin >= 1 else "downside" if poin <= -1 else "netral")
        warna = {"upside": "#3fb950", "downside": "#f85149", "netral": "#8b949e"}[label]
        alasan = []
        if k:
            alasan.append(f"laba {label_q(k['akhir_t'])} Rp{rp_m(k['akhir'])} M, tren {k['status']}, "
                          f"kuartal depan perkiraan {k['arah_dep']}")
        if r3 is not None:
            alasan.append(f"harga 3 bln {pct(r3)}")
        if x and x.get("karakter"):
            alasan.append(f"karakter {x['karakter']}")
        h.setdefault("_anak_ringkas", []).append((kode, label, persen))
        baris.append(
            f'<tr><td>{e(kode)}<div class="redup">{e(r.get("catatan", ""))}</div></td><td>{pct(persen * 100, False)}'
            f'<div class="redup">{e(r.get("per_tanggal", ""))}</div></td><td>{rp_t(bagian)}</td>'
            f'<td><b style="color:{warna}">{label}</b><div class="redup">{e("; ".join(alasan))}</div></td></tr>')
    ket = ""
    if a.get("mcap") and total:
        h["_sotp"] = total / a["mcap"]
        ket = (f"<p>Nilai pasar bagian {e(h['kode'])} di anak usaha tercatat: <b>{rp_t(total)}</b> = "
               f"<b>{100 * total / a['mcap']:.0f}%</b> dari market cap {e(h['kode'])} ({rp_t(a['mcap'])}). "
               + ("Di atas 100% berarti pasar memberi diskon holding: anak usaha dihargai lebih tinggi daripada induknya. "
                  if total > a["mcap"] else "")
               + "</p>")
    if laba_bagian and a.get("laba_ttm") is not None:
        ket += (f"<p>Bagian laba anak tercatat 4 kuartal: Rp{rp_m(laba_bagian)} M vs laba bersih induk "
                f"Rp{rp_m(a['laba_ttm'])} M. Selisihnya berasal dari usaha lain, biaya induk, dan bagian "
                f"laba/rugi investasi yang tidak tercatat di bursa.</p>")
    return (f'<div class="kotak"><h4>Anak usaha: sumber upside / downside</h4>'
            f'<table class="kpi"><tr><th>Anak</th><th>Milik</th><th>Nilai bagian</th><th>Arah</th></tr>{"".join(baris)}</table>'
            f'{ket}<p class="redup">Kepemilikan dari anak_usaha.csv (sumber berita/KSEI, bisa berubah: perbarui sendiri). '
            f'Label: upside bila laba anak naik dan/atau harganya menguat 3 bulan; downside bila rugi, laba turun atau harga melemah.</p></div>')


# ---------------------------------------------------------------- analisa sendiri
def analisa_sendiri(h, a, rs, ihsg_r3m, sk):
    """Menimbang bukti dari data sendiri (bukan pendapat analis lain):
    daftar pendukung, penahan, timbangan, dan pemicu yang mengubah pandangan."""
    q = h.get("_q") or {}
    plus, minus, ubah = [], [], []
    kpi = {n: arah_kpi(n, s) for n, s in kpi_seri(q, h)}
    pend, usaha = kpi.get("Pendapatan"), kpi.get("Laba usaha") or kpi.get("Laba sebelum pajak")
    bersih, margin = kpi.get("Laba bersih"), kpi.get("Margin kotor")
    # 1. mesin usaha
    if usaha and usaha["status"] == "naik":
        plus.append((2, f"Laba usaha inti sedang naik (terakhir Rp{rp_m(usaha['akhir'])} M): mesin bisnisnya membaik"))
    elif usaha and usaha["status"] == "turun":
        minus.append((2, "Laba usaha inti sedang turun: masalah ada di bisnis utama, bukan sekadar pos sekali-saja"))
    if pend and pend["status"] == "turun":
        minus.append((1, "Pendapatan melemah (rata-rata perubahan 2 kuartal terakhir negatif)"))
    elif pend and pend["status"] == "naik":
        plus.append((1, "Pendapatan masih tumbuh"))
    if margin and margin["status"] != "stabil":
        (plus if margin["status"] == "naik" else minus).append(
            (1, f"Margin kotor {margin['status']} ({pct(margin['akhir'], False)}): "
                + ("efisiensi/harga jual membaik" if margin["status"] == "naik" else "biaya menekan")))
    # 2. kualitas laba: laba usaha vs laba bersih
    if usaha and bersih and usaha["akhir"] > 0:
        rasio = bersih["akhir"] / usaha["akhir"]
        if rasio < 0.4:
            minus.append((2, f"Hanya {max(rasio, 0) * 100:.0f}% laba usaha yang sampai ke pemegang saham induk "
                             "(tergerus pos di luar usaha, pajak atau minoritas)"))
            ubah.append("Pos di luar usaha / minoritas berhenti menggerus: laba bersih akan melompat mengejar laba usaha")
        elif rasio > 1.3:
            minus.append((1, "Laba bersih lebih besar dari laba usaha: ditopang pos di luar usaha yang belum tentu berulang"))
    if bersih and bersih["akhir"] < 0:
        minus.append((2, "Masih rugi bersih di kuartal terakhir"))
    if bersih and bersih["balik"]:
        ubah.append(f"Laporan {label_q(bersih['t_dep'])} ({bersih['rilis']}) mengonfirmasi laba berbalik {bersih['arah_dep']}")
    # 3. harga vs nilai
    if h["profil"] == "investasi":
        if a.get("pbv") and a["pbv"] < 0.6:
            plus.append((1, f"Harga hanya {x_(a['pbv'])} nilai buku"))
        sotp = h.get("_sotp")
        if sotp and sotp > 1:
            plus.append((2, f"Bagian di anak usaha tercatat saja bernilai {sotp * 100:.0f}% market cap: induk diberi diskon holding"))
        elif sotp:
            plus.append((1, f"Anak usaha tercatat = {sotp * 100:.0f}% market cap; sisanya kas dan investasi lain"))
        ubah.append("Diskon holding baru menyempit bila ada katalis: buyback, dividen naik, atau anak usaha dimonetisasi")
    elif a.get("per") and rs and rs.get("per"):
        r = a["per"] / rs["per"]
        if r < 0.8:
            plus.append((1, f"PER {x_(a['per'], 1)} di bawah median kelompok {x_(rs['per'], 1)}"))
        elif r > 1.4:
            minus.append((1, f"PER {x_(a['per'], 1)} di atas median kelompok {x_(rs['per'], 1)}: pertumbuhan harus terus terbukti"))
    for kode, lbl, _ in h.get("_anak_ringkas", []):
        if lbl == "upside":
            plus.append((1, f"Anak usaha {kode} sedang menjadi pendorong"))
        elif lbl == "downside":
            minus.append((1, f"Anak usaha {kode} sedang menjadi beban"))
    # 4. karakter + sejarah koreksi
    k = h.get("koreksi")
    if h["karakter"] == "tumbuh stabil" and k and k.get("n", 0) >= 3:
        (plus if k["naik"] >= 70 else minus).append(
            (2, f"Tipe tumbuh stabil: dulu {k['naik']:.0f}% episode turun sedalam ini pulih dalam setahun"))
    if h["karakter"] == "spekulatif":
        minus.append((2, "Karakter spekulatif: gerak harga liar atau transaksi tipis"))
    # 5. pasar & kelompok
    if rs and rs.get("r3m") is not None and ihsg_r3m is not None:
        beda = rs["r3m"] - ihsg_r3m
        if beda > 3:
            plus.append((1, "Kelompoknya lebih kuat dari IHSG"))
        elif beda < -3:
            minus.append((1, "Kelompoknya lebih lemah dari IHSG"))
    if sk:
        if sk["ma200"] and h["harga"] < sk["ma200"]:
            minus.append((1, "Harga masih di bawah MA200 (tren besar belum berbalik)"))
            ubah.append(f"Harga kembali di atas MA200 ({ribu(sk['ma200'])}) dan bertahan")
    sp, sm = sum(w for w, _ in plus), sum(w for w, _ in minus)
    if sp - sm >= 3:
        vonis = "Bukti condong positif"
    elif sm - sp >= 3:
        vonis = "Bukti condong negatif"
    else:
        vonis = "Bukti seimbang"
    h["_vonis"] = vonis
    nilai_murah = any("nilai buku" in t or "market cap" in t or "di bawah median" in t for _, t in plus)
    mesin = usaha["status"] if usaha else None
    if nilai_murah and mesin == "naik" and bersih and bersih["akhir"] < 0.4 * max(usaha["akhir"], 1):
        inti = ("Murah dan bisnis intinya membaik, tapi perbaikan itu belum sampai ke laba bersih. "
                "Kuncinya bukan jualan, melainkan pos di bawah laba usaha.")
    elif nilai_murah and mesin == "turun":
        inti = "Murah, tapi bisnis intinya sedang melemah: murah bisa bertahan lama (value trap)."
    elif mesin == "naik" and not nilai_murah:
        inti = "Bisnis tumbuh dan pasar sudah menghargainya; yang dibayar adalah kelanjutan pertumbuhan."
    elif mesin == "turun":
        inti = "Bisnis inti melemah dan harga belum murah: risiko lebih besar dari peluang."
    else:
        inti = "Tidak ada perubahan besar di bisnis inti; harga lebih ditentukan sentimen pasar."
    li = lambda xs: "".join(f"<li>{e(t)}</li>" for _, t in sorted(xs, key=lambda x: -x[0]))
    return (f'<div class="kotak analisa"><h4>Analisa alat ini (dari data sendiri)</h4>'
            f'<p><b>{vonis}</b> ({sp} poin pendukung vs {sm} poin penahan). {e(inti)}</p>'
            f'<div class="dua"><div><div class="kecil hijau">MENDUKUNG</div><ul>{li(plus) or "<li>–</li>"}</ul></div>'
            f'<div><div class="kecil merah">MENAHAN</div><ul>{li(minus) or "<li>–</li>"}</ul></div></div>'
            f'<div class="kecil">YANG AKAN MENGUBAH PANDANGAN</div><ul>{"".join(f"<li>{e(x)}</li>" for x in ubah[:4]) or "<li>–</li>"}</ul>'
            f'<p class="redup">Poin: bukti utama (bisnis inti, kualitas laba, sejarah) bobot 2, lainnya 1. '
            f'Timbangan ini aturan tetap yang sama untuk semua saham, tidak mengambil target/rekomendasi analis lain.</p></div>')


def blok_sinyal(h, sk):
    d = dua_potensi(h, sk)
    w = {"BELI bertahap": "#3fb950", "TAHAN / tunggu": "#d29922", "JUAL / hindari": "#f85149"}[d["sg"]]
    return f"""<div class="kotak" style="border-left:4px solid {w}"><div class="kecil">PENILAIAN BISNIS MENURUT ATURAN ALAT (bukan nasihat)</div>
<h3 style="color:{w}">{e(d['sg'])}</h3><p>Karena {e(d['sa'])}. Fundamental: <b>{e(d['fl'])}</b>{'' if d['fp'] is None else f" (skor {d['fp']:+g})"}
· Harga 3 bulan: <b>{e(d['ha'])}</b>.</p>
<!--UJI_SINYAL--><p class="redup">Bisnis kuat = skor fundamental ≥ 4; risiko tinggi = skor &lt; 0; sisanya biasa. Ini menilai <b>seberapa besar risiko jatuh dalam</b>, bukan perintah beli atau jual: belum terbukti menghasilkan untung lebih besar
daripada saham acak (<a href="../pembanding.html#gabungan">hasil uji</a>). Saya bukan penasihat berlisensi:
ini keluaran aturan yang sama untuk semua saham, bukan saran untuk keadaan keuanganmu.</p></div>"""


def penanda_grafik(sk):
    """Penanda untuk puncak.py: grafik + kotak Sekilas diisi sesudah laporan. Data skenario disimpan sebagai JSON."""
    if not sk:
        return "<!--GRAFIK-->"
    d = {"atas": [[v, k] for v, k, _ in sk["atas"]], "bawah": [[v, k] for v, k, _ in sk["bawah"]],
         "naik_t": sk["naik_t"], "turun_t": sk["turun_t"], "arah": sk["arah"].split(" /")[0],
         "rentang": {k: {"10": v[10], "25": v[25], "75": v[75], "90": v[90]} for k, v in sk["rentang"].items()},
         "p": {x["nama"]: round(x["p"]) for x in sk["skenario"]}}
    return "<!--SK:" + json.dumps(d, ensure_ascii=True).replace("--", "- -") + "--><!--GRAFIK-->"


def kartu(h, a, rs, rekan, ihsg_r3m, sk, anak=""):
    b = h["b"]
    ubah = b[-1]["c"] - b[-2]["c"] if len(b) > 1 else 0
    judul, kalimat = kesimpulan(h, a, rs, sk)
    tgl = h["tanggal"]
    return f"""<section class="kartu" id="{e(h['kode'])}">
<div class="kepala"><div><div class="kecil">RINGKASAN EMITEN · {tgl:%d-%m-%Y}</div><h2>{e(h['kode'])}</h2>
<div class="redup">{e(h['nama'])} · {e(K.PROFIL[h['profil']]['nama'])}</div><!--LENCANA--></div>
<div class="kanan"><div class="harga">Rp{ribu(h['harga'])}</div><div class="{'naik' if ubah >= 0 else 'turun'}">{ubah:+,.0f} ({pct(100 * ubah / (b[-2]['c'] or 1))})</div></div></div>
<!--DASBOR-->
<div class="kotak"><div class="kecil">KESIMPULAN</div><h3>{e(judul)}</h3><p>{e(kalimat)}</p></div>
{penanda_grafik(sk)}
<div class="ubin6">{ubin(h, a)}</div>
{blok_sinyal(h, sk)}
{analisa_sendiri(h, a, rs, ihsg_r3m, sk)}
<div class="kotak"><h4>Pertumbuhan per kuartal (Rp miliar)</h4>
<div class="legenda"><i style="background:#58a6ff"></i>Pendapatan <i style="background:#3fb950"></i>Laba usaha <i style="background:#e6edf3"></i>Laba bersih <i style="background:#f0883e"></i>Rugi</div>
{svg_kuartal(h.get('_q') or {})}
<p class="redup">{' · '.join(x for x in [
        f"Pendapatan {pct(a['g_pend'][0])} ({a['g_pend'][1]})" if a['g_pend'] else '',
        f"Laba usaha {pct(a['g_usaha'][0])}" if a['g_usaha'] else '',
        f"Laba bersih {pct(a['g_laba'][0])}" if a['g_laba'] else ''] if x)}</p></div>
{blok_kpi(h, h.get('_q') or {})}
{blok_jejak(h)}
{anak}
<div class="dua"><div class="kotak"><h4>Karakter dari sejarah harganya</h4>{blok_karakter(h)}</div>
<div class="kotak">{blok_pembanding(h, rekan, rs, ihsg_r3m, a)}</div></div>
{blok_skenario(sk, h)}
<!--BATAS--><!--NAIKTURUN-->
<!--PUNCAK-->
<!--TEMBUS-->
<!--SUASANA_KOTAK-->
<!--DIVIDEN-->
<!--SIKLUS-->
<!--VOLUME-->
<!--KELUAR-->
<!--KAS-->
<!--REBOUND-->
<!--MAKRO-->
<!--RENCANA-->
<!--ELLIOTT-->
<!--UJI_MUNDUR-->
<div class="kotak"><h4>Yang perlu dipantau</h4><ol>{pantau(h, a, sk)}</ol></div>
<p class="kaki">Sumber: Yahoo Finance (laporan kuartal & harga), dihitung otomatis {date.today():%d-%m-%Y}. Cocokkan dengan laporan resmi di idx.co.id. Alat belajar, bukan rekomendasi beli/jual.</p>
</section>"""


GAYA = """
:root{--bg:#0d1117;--kartu:#161b22;--kotak:#1c2330;--garis:#30363d;--teks:#e6edf3;--redup:#8b949e}
body{margin:0;background:var(--bg);color:var(--teks);font:14px/1.5 system-ui,-apple-system,sans-serif}
main{max-width:760px;margin:auto;padding:12px}
nav{position:sticky;top:0;background:var(--bg);padding:8px 0;z-index:2;overflow-x:auto;white-space:nowrap}
@media print{
 nav,details summary{display:none}
 html,body{-webkit-print-color-adjust:exact;print-color-adjust:exact}
 .kotak,table,svg,.kepala{break-inside:avoid;page-break-inside:avoid}
 h3,h4{break-after:avoid}
 main{max-width:none;padding:0}
 details{display:block} details>*{display:block}
}
@page{size:A4;margin:10mm}
a{color:#58a6ff}
nav a{color:var(--teks);background:var(--kotak);border:1px solid var(--garis);border-radius:14px;padding:3px 10px;margin-right:6px;text-decoration:none;font-size:13px}
.peringatan{background:#2d2210;border-left:4px solid #d29922;padding:8px 12px;border-radius:6px;font-size:13px}
.kartu{background:var(--kartu);border:1px solid var(--garis);border-radius:14px;padding:16px;margin:18px 0}
.kepala{display:flex;justify-content:space-between;gap:10px;border-bottom:1px solid var(--garis);padding-bottom:10px}
.kepala h2{font-size:38px;margin:0;line-height:1.1;letter-spacing:1px} .kanan{text-align:right} .harga{font-size:30px;font-weight:700}
.kecil{font-size:11px;letter-spacing:1.5px;color:var(--redup)} .redup{color:var(--redup);font-size:13px}
.naik{color:#58a6ff} .turun{color:#f85149}
.kotak{background:var(--kotak);border:1px solid var(--garis);border-radius:10px;padding:12px 14px;margin:12px 0}
.kotak h3{font-size:20px;margin:4px 0} .kotak h4{margin:0 0 8px;font-size:15px} .kotak p{margin:6px 0}
.ubin6{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.ubin{background:var(--kotak);border:1px solid var(--garis);border-radius:10px;padding:8px 10px}
.ubin span{font-size:11px;color:var(--redup);display:block} .ubin b{font-size:20px}
b.biru{color:#58a6ff} b.hijau{color:#3fb950} b.merah{color:#f85149}
.grafik{width:100%;height:auto} .t{font-size:11px;fill:#c9d1d9}
.legenda{font-size:11px;color:var(--redup)} .legenda i{display:inline-block;width:9px;height:9px;border-radius:2px;margin:0 3px 0 8px}
.dua{display:grid;grid-template-columns:1fr 1fr;gap:10px} .dua .kotak{margin:0}
.pil{border:1px solid;border-radius:10px;padding:1px 9px;font-size:12px;font-weight:600}
p.sorot{background:#12261a;border-left:3px solid #3fb950;padding:6px 8px;border-radius:4px}
table{width:100%;border-collapse:collapse;font-size:12.5px} th,td{padding:3px 5px;text-align:right;border-bottom:1px solid var(--garis)}
th{color:var(--redup);font-weight:500} td:first-child{text-align:left} tr.ini td{color:#58a6ff;font-weight:700} tr.med td{color:var(--redup);font-style:italic}
.bar{display:grid;grid-template-columns:120px 1fr 56px;gap:6px;align-items:center;font-size:12px;margin:3px 0}
.bar span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis} .bar b{text-align:right}
.jalur{position:relative;height:10px;background:#0d1117;border-radius:5px} .jalur i{position:absolute;top:0;bottom:0;border-radius:5px}
.jalur::after{content:"";position:absolute;left:50%;top:-2px;bottom:-2px;border-left:1px solid var(--garis)}
.tiga{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.sken{background:var(--kotak);border:1px solid var(--garis);border-top:3px solid;border-radius:10px;padding:8px 10px;font-size:12.5px}
.sken p{margin:4px 0 0;color:#c9d1d9} .sken.naik{border-top-color:#58a6ff} .sken.naik b{color:#58a6ff}
.sken.datar{border-top-color:#8b949e} .sken.turun{border-top-color:#f0883e} .sken.turun b{color:#f0883e}
table.kpi td{vertical-align:top} table.kpi td:first-child{font-weight:600} .balik{background:#3a2a10;color:#d29922;border-radius:6px;padding:0 5px;font-size:11px}
ul.akar{margin:0;padding-left:18px;font-size:13px} ul.akar li{margin:6px 0} .jembatan{margin-top:6px} .jembatan .bar{grid-template-columns:200px 1fr 60px}
.mudah{background:#0d1117;border-radius:8px;padding:8px 10px;font-size:14px}
.analisa{border-color:#1f6feb} .analisa ul{margin:4px 0;padding-left:18px;font-size:13px} .kecil.hijau{color:#3fb950} .kecil.merah{color:#f85149}
ol{margin:0;padding-left:20px;font-size:13px} .kaki{font-size:11px;color:var(--redup);margin:10px 0 0}
@media (max-width:560px){.dua,.tiga{grid-template-columns:1fr} .ubin6{grid-template-columns:repeat(2,1fr)} .kepala h2{font-size:30px} .harga{font-size:24px}}
.gulir{overflow-x:auto} .pos{color:#3fb950} .neg{color:#f85149} .kun{color:#d29922}
"""

PERINGATAN = ('<p class="peringatan"><b>Alat belajar, bukan nasihat investasi.</b> Kesimpulan dan analisa '
              'dirakit otomatis dari aturan yang sama untuk semua saham (lihat Handbook); angka dari Yahoo '
              'Finance yang bisa terlambat atau salah. Cocokkan dengan laporan resmi.</p>')


def halaman(judul, isi):
    return (f'<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(judul)}</title>'
            f'<style>{GAYA}</style></head><body><main>{PERINGATAN}{isi}</main></body></html>')


def siapkan(semua):
    per_kel = {}
    for x in semua:
        per_kel.setdefault(K.kelompok(x), []).append(x)
    return per_kel, baca_anak(), {x["kode"]: x for x in semua}


def buat_kartu(h, semua_siap, kel_rs, ihsg_r3m, sk):
    per_kel, anak_semua, per_kode = semua_siap
    if "_q" not in h:
        try:
            h["_q"] = ambil_kuartal(h["kode"])
        except Exception:
            h["_q"] = {}
    h.pop("_anak_ringkas", None)
    a = angka_kunci(h, h["_q"])
    h["_a"] = a
    kel = K.kelompok(h)
    return kartu(h, a, kel_rs.get(kel), per_kel.get(kel, []), ihsg_r3m, sk,
                 blok_anak(h, a, anak_semua.get(h["kode"]), per_kode))


def tulis_halaman(daftar, semua, kel_rs, ihsg_r3m, skenario_per_kode, berkas):
    """Halaman sorotan: pantauan + kandidat dalam satu halaman."""
    siap = siapkan(semua)
    kartu_html = [buat_kartu(h, siap, kel_rs, ihsg_r3m, skenario_per_kode.get(h["kode"])) for h in daftar]
    nav = "".join(f'<a href="#{e(h["kode"])}">{e(h["kode"])}</a>' for h in daftar)
    isi = (f'<nav>{nav}<a href="emiten/index.html">semua saham &#8594;</a></nav>' + "".join(kartu_html))
    with open(berkas, "w", encoding="utf-8") as f:
        f.write(halaman(f"Ringkasan Emiten {date.today():%d-%m-%Y}", isi))


JELAJAH_HTML = """
<div class="kotak saring">
<input id="cari" placeholder="cari kode / nama..." autocomplete="off">
<div class="baris3">
<select id="fg"><option value="">Semua kelompok</option></select>
<select id="fc"><option value="">Semua karakter</option></select>
<select id="fv"><option value="">Semua analisa</option><option>condong positif</option><option>seimbang</option><option>condong negatif</option></select>
</div>
<div class="dua2">
<div><div class="kecil">POTENSI FUNDAMENTAL (bisnis)</div>
<select id="ff"><option value="">Semua</option><option value="kuat">kuat</option><option value="baik+">baik atau kuat</option><option value="netral">netral</option><option value="lemah">lemah</option></select></div>
<div><div class="kecil">SINYAL ATURAN</div>
<select id="fs"><option value="">Semua</option><option>BELI bertahap</option><option>TAHAN / tunggu</option><option>JUAL / hindari</option></select></div>
<div><div class="kecil">POTENSI HARGA (3 bulan)</div>
<select id="fh"><option value="">Semua</option><option value="cenderung naik">cenderung naik</option><option value="mendatar">mendatar</option><option value="cenderung turun">cenderung turun</option></select></div>
<div><div class="kecil">MERCY HARGA BEMO (bermutu + murah)</div>
<select id="fm"><option value="">Semua</option><option value="bemokuat">⭐ Gabungan: bemo + fundamental kuat</option><option value="bemo">🏷 Mercy harga bemo</option><option value="mutu">bermutu (murah atau tidak)</option><option value="mercy">bermutu tapi tidak murah</option><option value="murah">murah tanpa mutu (awas jebakan)</option></select></div>
<div><div class="kecil">FASE HARGA (gelombang vs MA200)</div>
<select id="ft"><option value="">Semua</option><option value="koreksi">sedang terkoreksi (di bawah MA200)</option><option value="naik">tren naik (di atas MA200)</option></select></div>
<div><div class="kecil">TEMBUS MA50 (tren ±2 bulan)</div>
<select id="m50"><option value="">Semua</option><option value="N9999">di atas garis</option><option value="T9999">di bawah garis</option><optgroup label="Sudah tembus"><option value="N0">tembus naik pada penutupan terakhir</option><option value="N3">tembus naik, 3 hari terakhir</option><option value="N5">tembus naik, 5 hari terakhir</option><option value="T0">tembus turun pada penutupan terakhir</option><option value="T3">tembus turun, 3 hari terakhir</option><option value="T5">tembus turun, 5 hari terakhir</option></optgroup><optgroup label="Belum tembus"><option value="hN1">bisa tembus naik ±1 hari</option><option value="hN2">bisa tembus naik ±1-2 hari</option><option value="hND">dekat, masih di bawah</option><option value="hT1">bisa tembus turun ±1 hari</option><option value="hT2">bisa tembus turun ±1-2 hari</option><option value="hTD">dekat, masih di atas</option></optgroup></select></div>
<div><div class="kecil">TEMBUS MA200 (tren ±10 bulan)</div>
<select id="m200"><option value="">Semua</option><option value="N9999">di atas garis</option><option value="T9999">di bawah garis</option><optgroup label="Sudah tembus"><option value="N0">tembus naik pada penutupan terakhir</option><option value="N3">tembus naik, 3 hari terakhir</option><option value="N5">tembus naik, 5 hari terakhir</option><option value="T0">tembus turun pada penutupan terakhir</option><option value="T3">tembus turun, 3 hari terakhir</option><option value="T5">tembus turun, 5 hari terakhir</option></optgroup><optgroup label="Belum tembus"><option value="hN1">bisa tembus naik ±1 hari</option><option value="hN2">bisa tembus naik ±1-2 hari</option><option value="hND">dekat, masih di bawah</option><option value="hT1">bisa tembus turun ±1 hari</option><option value="hT2">bisa tembus turun ±1-2 hari</option><option value="hTD">dekat, masih di atas</option></optgroup></select></div>
<div><div class="kecil">BOLLINGER (menyempit lalu tembus)</div>
<select id="fb"><option value="">Semua</option><option value="sempit">sedang menyempit</option><option value="atas">menyempit lalu tembus atas (5 hari)</option><option value="bawah">menyempit lalu tembus bawah (5 hari)</option><option value="tembus">tembus atas atau bawah</option></select></div>
<div><div class="kecil">KELINCAHAN KEUANGAN vs industri</div>
<select id="fk"><option value="">Semua</option><option value="sehat">ruang gerak lebih luas</option><option value="tengah">rata-rata</option><option value="rapuh">ruang gerak lebih sempit</option><option value="kaya">kas bersih ≥ 30% nilai pasar</option></select></div>
<div><div class="kecil">FREE FLOAT (data sebagian)</div>
<select id="fw"><option value="">Semua</option><option value="kecil">tercatat di bawah 15%</option><option value="tanpa">sembunyikan yang di bawah 15%</option></select></div>
<div><div class="kecil">PEGANG 3 TAHUN (risiko rugi besar)</div>
<select id="f3"><option value="">Semua</option><option value="dt">🛡 dividen dan tenang</option><option value="d">dividen, tetapi liar</option><option value="t">tenang, tanpa dividen</option><option value="x">tanpa dividen dan liar</option></select></div>
<div><div class="kecil">BENDERA MERAH (risiko jatuh separuh)</div>
<select id="f4"><option value="">Semua</option><option value="0">tanpa bendera</option><option value="1">paling banyak 1</option><option value="2">2 atau lebih</option><option value="3">🚩 3 atau lebih</option></select></div>
<div><div class="kecil">TANDA BAIK (lebih sering untung)</div>
<select id="f5"><option value="">Semua</option><option value="4">✅ 4 tanda</option><option value="3">3 atau lebih</option><option value="2">2 atau lebih</option><option value="1">paling banyak 1</option></select></div>
<div><div class="kecil">REBOUND TEKNIKAL (1-4 minggu)</div>
<select id="fr"><option value="">Semua</option><option value="terbaik">↺ jenuh jual kuat + skor pendukung 2-3 (lolos uji)</option><option value="kuat">jenuh jual kuat (semua fase)</option><option value="jual">semua jenuh jual</option><option value="beli">jenuh beli jangka pendek</option></select></div>
</div>
<details id="lanjut"><summary>Filter angka</summary>
<div class="angka4">
<label>PER maks<input id="per" type="number" inputmode="decimal" step="any"></label>
<label>P/BV maks<input id="pbv" type="number" inputmode="decimal" step="any"></label>
<label>ROE min %<input id="roe" type="number" inputmode="decimal" step="any"></label>
<label>Dividen min %<input id="y" type="number" inputmode="decimal" step="any"></label>
<label>Turun dari puncak 52 mg ≥ %<input id="dp" type="number" inputmode="decimal" step="any"></label>
<label>3 bln min %<input id="r3" type="number" inputmode="decimal" step="any"></label>
<label>Transaksi min Rp M/hari<input id="t" type="number" inputmode="decimal" step="any"></label>
<label>Peluang naik min %<input id="pn" type="number" inputmode="decimal" step="any"></label>
<label>Mudah keluar min Rp jt<input id="kl" type="number" inputmode="decimal" step="any"></label>
</div></details>
<div class="chip"><button id="cepatF" type="button" class="f">Naik secara fundamental</button>
<button id="cepatH" type="button" class="h">Potensi naik secara harga</button><button id="cepatFH" type="button">Keduanya</button><button id="cepatM" type="button" class="m">🏷 Mercy harga bemo</button><button id="cepatG" type="button" class="g">⭐ Gabungan terbaik</button><button id="cepatGK" type="button" class="g">⭐ Gabungan + sedang terkoreksi</button><button id="cepatR" type="button">↺ Rebound teknikal</button><button id="cepat50" type="button">↗ Baru tembus MA50</button><button id="cepat200" type="button">↗ Baru tembus MA200</button><button id="cepatBB" type="button">BB Menyempit lalu tembus</button></div>
<div class="chip"><label><input type="checkbox" id="fa" checked> Tampilkan alasan & jangka waktu</label>
<label><input type="checkbox" id="fx"> Pantauan & kandidat saja</label>
<button id="cepat1" type="button">PER rendah + ROE tinggi</button><button id="cepat2" type="button">Tumbuh stabil terkoreksi</button>
<button id="cepat3" type="button">Dividen tinggi</button><button id="cepatT" type="button">🛡 Dividen dan tenang</button><button id="cepatB" type="button">Tanpa bendera merah</button><button id="cepatK" type="button">✅ 4 tanda baik</button><button id="nol" type="button">Hapus filter</button></div>
<div class="ket"><b class="tagf">Fundamental</b> = bisnisnya membaik/sehat (laporan keuangan per industri + arah laba usaha). <b class="tagh">Harga</b> = harga cenderung naik 3 bulan (tren MA200, sebaran sejarah; % = peluang skenario Naik, ↑ = jarak ke target). Keduanya bisa berlawanan: bisnis bagus belum tentu harganya sedang naik.</div>
<div id="jml" class="redup"></div>
</div>
<div class="gulir"><table id="tbl"><thead><tr>
<th data-k="k" class="kiri">Saham</th><th data-k="sg">Sinyal</th><th data-k="fp">Fundamental</th><th data-k="pn">Harga 3 bln</th><th data-k="v">Analisa</th><th data-k="h">Harga</th><th data-k="r3">3 bln</th>
<th data-k="dp">Dr puncak</th><th data-k="m5">MA50</th><th data-k="m2">MA200</th><th data-k="per">PER</th><th data-k="pbv">P/BV</th><th data-k="roe">ROE</th>
<th data-k="y">Div</th><th data-k="ma">Mrg aman</th><th data-k="s">Skor</th><th data-k="t">Rp M/hr</th></tr></thead><tbody></tbody></table></div>
<style>
.saring input,.saring select{width:100%;padding:9px;font-size:15px;border-radius:8px;border:1px solid #30363d;background:#0d1117;color:#e6edf3;box-sizing:border-box}
.baris3{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:6px 0}
.angka4{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:6px 0}
.angka4 label{font-size:11px;color:#8b949e}
details summary{cursor:pointer;color:#58a6ff;font-size:13px;margin:4px 0}
.chip{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:13px;margin:6px 0}
.chip label{display:flex;gap:4px;align-items:center;margin-right:6px} .chip input{width:auto}
.chip button{background:#1c2330;color:#e6edf3;border:1px solid #30363d;border-radius:14px;padding:4px 10px;font-size:12px;cursor:pointer}
.chip button:hover{border-color:#58a6ff}
.gulir{overflow-x:auto} #tbl th{cursor:pointer;white-space:nowrap;user-select:none} #tbl th.aktif{color:#58a6ff}
#tbl td{white-space:nowrap} #tbl td.nm div{font-size:11px;color:#8b949e;max-width:150px;overflow:hidden;text-overflow:ellipsis}
#tbl a{color:#e6edf3;text-decoration:none} .pos{color:#3fb950} .neg{color:#f85149} .bintang{color:#d29922}
.dua2{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:6px 0} .dua2 .kecil{font-size:10px;margin-bottom:2px}
.chip button.g{border-color:#d29922;color:#f2cc60;background:#3a2f12} .chip button.m{border-color:#2ea043;color:#7ee787;background:#1f3d2b} .bemo{color:#7ee787}
.chip button.f{border-color:#3fb950;color:#3fb950} .chip button.h{border-color:#58a6ff;color:#58a6ff}
.kun{color:#d29922} .tagf{color:#3fb950} .tagh{color:#58a6ff} td .kecil2{font-size:11px;color:#8b949e}
.ket{font-size:12px;color:#8b949e;margin:6px 0}
#tbl tr.alasan td{white-space:normal;font-size:12px;color:#c9d1d9;text-align:left;border-bottom:1px solid #30363d;padding:2px 6px 8px;max-width:600px}
#tbl tr.alasan .wk{color:#8b949e}
#tbl tr.alasan .isi{position:sticky;left:0;width:min(640px,calc(100vw - 56px));white-space:normal} #tbl tbody tr:not(.alasan) td{border-bottom:none}
@media (max-width:560px){.baris3{grid-template-columns:1fr}.angka4{grid-template-columns:repeat(2,1fr)}}
</style>
"""

JELAJAH_JS = r"""
(function(){
var $=function(i){return document.getElementById(i)};
var NUM=['per','pbv','roe','y','dp','r3','t','pn','kl'];
var urut={k:'s',arah:-1};
function isi(sel,kunci){var u={};DATA.forEach(function(d){u[d[kunci]]=(u[d[kunci]]||0)+1});
 Object.keys(u).sort().forEach(function(v){var o=document.createElement('option');o.value=v;o.textContent=v+' ('+u[v]+')';sel.appendChild(o)})}
isi($('fg'),'g');isi($('fc'),'c');
function f(v,d){if(v===null||v===undefined)return '–';return v.toLocaleString('id-ID',{minimumFractionDigits:d||0,maximumFractionDigits:d||0})}
function pc(v){if(v===null||v===undefined)return '–';return '<span class="'+(v>=0?'pos':'neg')+'">'+(v>0?'+':'')+f(v,1)+'%</span>'}
function baca(){var q={};['cari','fg','fc','fv','ff','fh','fs','fm','ft','fr','m50','m200','fb','fk','fw','f3','f4','f5'].concat(NUM).forEach(function(i){if($(i).value!=='')q[i]=$(i).value});
 if($('fx').checked)q.fx=1;q.u=urut.k+(urut.arah>0?'+':'-');return q}
function tulisHash(q){var s=Object.keys(q).map(function(k){return k+'='+encodeURIComponent(q[k])}).join('&');history.replaceState(null,'','#'+s)}
function muatHash(){var h=location.hash.slice(1);if(!h)return;h.split('&').forEach(function(p){var kv=p.split('=');var k=kv[0],v=decodeURIComponent(kv[1]||'');
 if(k==='fx')$('fx').checked=true;else if(k==='u'){urut.k=v.slice(0,-1);urut.arah=v.slice(-1)==='+'?1:-1}else if($(k))$(k).value=v});
 if(NUM.some(function(i){return $(i).value!==''}))$('lanjut').open=true}
function cocokMA(m,a,n,v){a=a||'';if(!v)return true;if(m===null||m===undefined)return false;
 if(v[0]==='h')return a[0]===v[1]&&(v[2]==='D'?true:v[2]==='2'?(a[1]==='1'||a[1]==='2'):a[1]==='1');
 if(v.slice(1)==='9999')return (m>0)===(v[0]==='N');return n!==null&&n!==undefined&&n<=+v.slice(1)&&(m>0)===(v[0]==='N')}
var BL='Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des'.split(' ');
function selMA(m,a,t,n){if(m===null||m===undefined)return '<td>–</td>';var u=m>0,p=t?t.split('-'):null,s='';
 if(p)s=(n<=5?'<b class="'+(u?'pos':'neg')+'">'+(u?'↗ naik ':'↘ turun ')+'</b>':'sejak ')+(+p[2])+' '+BL[p[1]-1]+' '+p[0].slice(2);else s='sudah lama';
 if(a)s+='<br><span class="kun">'+(a[1]==='D'?'dekat':'±'+a[1]+' hari '+(u?'turun':'naik'))+'</span>';
 return '<td>'+pc(m)+'<div class="kecil2">'+s+'</div></td>'}
function lolos(d,q){
 if(q.cari){var s=q.cari.toLowerCase();if((d.k+' '+d.n).toLowerCase().indexOf(s)<0)return false}
 if(q.fg&&d.g!==q.fg)return false; if(q.fc&&d.c!==q.fc)return false; if(q.fv&&d.v!==q.fv)return false;
 if(q.fx&&!d.x)return false;
 if(q.ff){if(q.ff==='baik+'){if(d.fl!=='baik'&&d.fl!=='kuat')return false}else if(d.fl!==q.ff)return false}
 if(q.fh&&d.ha!==q.fh)return false;
 if(q.fm){if(q.fm==='mutu'){if(d.mk!=='bemo'&&d.mk!=='mercy')return false}else if(q.fm==='bemokuat'){if(d.mk!=='bemo'||d.fl!=='kuat')return false}else if(d.mk!==q.fm)return false}
 if(q.ft){if(d.tr===null||d.tr===undefined)return false;if(q.ft==='koreksi'?d.tr>0:d.tr<=0)return false}
 if(q.fr){var rb=d.rb;if(q.fr==='terbaik'){if(rb!=='kuat'||!(d.rs>=2))return false}else if(q.fr==='kuat'){if(rb!=='kuat')return false}else if(q.fr==='jual'){if(rb!=='kuat'&&rb!=='jenuh')return false}else if(rb!=='beli')return false}
 if(q.fs&&d.sg!==q.fs)return false; if(q.f3&&d.t3!==q.f3)return false;
 if(q.f5){if(d.tb===null||d.tb===undefined)return false;if(q.f5==='1'?d.tb>1:d.tb<+q.f5)return false}
 if(q.f4){if(d.bm===null||d.bm===undefined)return false;if(q.f4<'2'?d.bm>+q.f4:d.bm<+q.f4)return false}
 if(q.fk&&(q.fk==="kaya"?!(d.kp>=30):d.kd!==q.fk))return false;
 if(q.fw){var kc=d.ff!=null&&d.ff<15;if(q.fw==='kecil'?!kc:kc)return false}
 if(q.fb&&!(q.fb==='tembus'?(d.bq==='atas'||d.bq==='bawah'):d.bq===q.fb))return false;
 if(!cocokMA(d.m5,d.a5,d.n5,q.m50)||!cocokMA(d.m2,d.a2,d.n2,q.m200))return false;
 var n=function(k){return parseFloat(String(q[k]).replace(',','.'))};
 if(q.pn!==undefined&&!(d.pn!==null&&d.pn>=n('pn')))return false;
 if(q.per!==undefined&&!(d.per!==null&&d.per<=n('per')))return false;
 if(q.pbv!==undefined&&!(d.pbv!==null&&d.pbv<=n('pbv')))return false;
 if(q.roe!==undefined&&!(d.roe!==null&&d.roe>=n('roe')))return false;
 if(q.y!==undefined&&!(d.y!==null&&d.y>=n('y')))return false;
 if(q.dp!==undefined&&!(d.dp!==null&&-d.dp>=n('dp')))return false;
 if(q.r3!==undefined&&!(d.r3!==null&&d.r3>=n('r3')))return false;
 if(q.t!==undefined&&!(d.t!==null&&d.t>=n('t')))return false;
 if(q.kl!==undefined&&!(d.kl!==null&&d.kl!==undefined&&d.kl>=n('kl')))return false;
 return true}
var WV={'condong positif':'pos','condong negatif':'neg'};
function gambar(){var q=baca();tulisHash(q);
 var xs=DATA.filter(function(d){return lolos(d,q)});
 var k=urut.k;xs.sort(function(a,b){var x=a[k],y=b[k];if(x===null||x===undefined)return 1;if(y===null||y===undefined)return -1;
  return (typeof x==='string'?x.localeCompare(y):x-y)*urut.arah});
 $('jml').textContent=xs.length+' dari '+DATA.length+' saham';
 document.querySelectorAll('#tbl th').forEach(function(th){th.classList.toggle('aktif',th.dataset.k===k);
  th.textContent=th.textContent.replace(/ [▲▼]$/,'')+(th.dataset.k===k?(urut.arah>0?' ▲':' ▼'):'')});
 $('tbl').tBodies[0].innerHTML=xs.map(function(d){return '<tr><td class="kiri nm"><a href="'+d.k+'.html"><b>'+d.k+'</b>'+(d.x?' <span class="bintang">★</span>':'')+(d.mk==='bemo'?' <span class="bemo" title="Mercy harga bemo">🏷</span>':'')+(d.mk==='bemo'&&d.fl==='kuat'?' <span title="Gabungan: bemo + fundamental kuat">⭐</span>':'')+(d.t3==='dt'?' <span title="Dividen dan tenang: lebih jarang rugi besar dalam 3 tahun menurut uji">🛡</span>':'')+(d.bm>=3?' <span title="'+d.bm+' bendera merah: lebih sering jatuh separuh menurut uji; risiko, bukan arah">🚩</span>':'')+(d.tb===4?' <span title="4 tanda baik: lebih sering untung menurut uji, tetapi 46 dari 100 tetap rugi">✅</span>':'')+(d.bq?' <span class="kun" title="Bollinger '+(d.bq==='sempit'?'sedang menyempit':'menyempit lalu tembus '+d.bq+(d.bh?' '+d.bh+' hari lalu':' hari ini'))+'">'+(d.bq==='sempit'?'BB=':d.bq==='atas'?'BB↑':'BB↓')+'</span>':'')+(d.rb==='kuat'||d.rb==='jenuh'?' <span title="'+(d.rb==='kuat'?'Jenuh jual kuat, skor '+d.rs+'/3':'Jenuh jual')+' ('+d.rz+' sigma dari MA20): lihat kotak Rebound teknikal">↺</span>':'')+
  '<div>'+d.n.replace(/</g,'&lt;')+'</div><div>'+d.g+' · '+d.c+'</div></a></td>'+
  '<td class="'+(d.sg[0]==='B'?'pos':d.sg[0]==='J'?'neg':'kun')+'"><b>'+({'BELI bertahap':'Bisnis kuat','TAHAN / tunggu':'Bisnis biasa','JUAL / hindari':'Risiko tinggi'}[d.sg]||d.sg)+'</b></td>'+
  '<td class="'+(d.fl==='kuat'||d.fl==='baik'?'pos':d.fl==='lemah'?'neg':'redup')+'">'+d.fl+(d.fp===null?'':'<div class="kecil2">skor '+(d.fp>0?'+':'')+d.fp+'</div>')+'</td>'+
  '<td class="'+(d.ha==='cenderung naik'?'tagh':d.ha==='cenderung turun'?'neg':'redup')+'">'+d.ha+(d.pn===null?'':'<div class="kecil2">naik '+d.pn+'% · ↑'+f(d.up,0)+'%</div>')+'</td>'+
  '<td class="'+(WV[d.v]||'redup')+'">'+d.v+'</td><td>'+f(d.h)+'</td><td>'+pc(d.r3)+'</td><td>'+pc(d.dp)+'</td>'+selMA(d.m5,d.a5,d.t5,d.n5)+selMA(d.m2,d.a2,d.t2,d.n2)+
  '<td>'+(d.per===null?'–':f(d.per,1)+'x')+'</td><td>'+(d.pbv===null?'–':f(d.pbv,2)+'x')+'</td>'+
  '<td>'+(d.roe===null?'–':f(d.roe,0)+'%')+'</td><td>'+(d.y===null||d.y===0?'–':f(d.y,1)+'%')+'</td>'+
  '<td>'+(d.ma===null||d.ma===undefined?'–':'<span class="'+(d.mk==='bemo'?'bemo':d.ma>=0?'pos':'neg')+'">'+(d.ma>0?'+':'')+f(d.ma,0)+'%</span><div class="kecil2">wajar '+f(d.mw)+'</div>')+'</td>'+
  '<td>'+(d.s===null||d.s===undefined?'–':(d.s>0?'+':'')+d.s)+'</td><td>'+f(d.t,0)+(d.kl===null||d.kl===undefined?'':'<div class="kecil2" title="posisi yang bisa dijual habis dalam 3 hari tanpa merusak harga">keluar ≤ '+(d.kl>=1000?f(d.kl/1000,1)+' M':f(d.kl)+' jt')+'</div>')+'</td></tr>'+
  ($('fa').checked&&d.al?'<tr class="alasan"><td colspan="17"><div class="isi"><b>'+({'BELI bertahap':'Bisnis kuat','TAHAN / tunggu':'Bisnis biasa','JUAL / hindari':'Risiko tinggi'}[d.sg]||d.sg)+'</b>: '+d.sa+'. '+d.al+'<br><span class="wk">⏱ '+d.wk+'</span></div></td></tr>':'')}).join('')}
function kosong(){['cari','fg','fc','fv','ff','fh','fs','fm','ft','fr','m50','m200','fb','fk','fw','f3','f4','f5'].concat(NUM).forEach(function(i){$(i).value=''});$('fx').checked=false}
document.querySelectorAll('#tbl th').forEach(function(th){th.onclick=function(){var k=th.dataset.k;
 if(urut.k===k)urut.arah=-urut.arah;else{urut.k=k;urut.arah=(k==='k'||k==='per'||k==='pbv'||k==='dp')?1:-1}gambar()}});
['cari','fg','fc','fv','ff','fh','fs','fm','ft','fr','m50','m200','fb','fk','fw','f3','f4','f5','fx','fa'].concat(NUM).forEach(function(i){$(i).addEventListener('input',gambar);$(i).addEventListener('change',gambar)});
$('cepatF').onclick=function(){kosong();$('ff').value='baik+';urut={k:'fp',arah:-1};gambar()};
$('cepatH').onclick=function(){kosong();$('fh').value='cenderung naik';urut={k:'pn',arah:-1};gambar()};
$('cepatFH').onclick=function(){kosong();$('ff').value='baik+';$('fh').value='cenderung naik';urut={k:'fp',arah:-1};gambar()};
$('cepatM').onclick=function(){kosong();$('fm').value='bemo';urut={k:'ma',arah:-1};gambar()};
$('cepatG').onclick=function(){kosong();$('fm').value='bemokuat';urut={k:'ma',arah:-1};gambar()};
$('cepatGK').onclick=function(){kosong();$('fm').value='bemokuat';$('ft').value='koreksi';urut={k:'ma',arah:-1};gambar()};
$('cepatR').onclick=function(){kosong();$('fr').value='jual';urut={k:'rz',arah:1};gambar()};
$('cepat50').onclick=function(){kosong();$('m50').value='N5';urut={k:'n5',arah:1};gambar()};
$('cepat200').onclick=function(){kosong();$('m200').value='N5';urut={k:'n2',arah:1};gambar()};
$('cepatBB').onclick=function(){kosong();$('fb').value='tembus';urut={k:'t',arah:-1};gambar()};
$('cepatK').onclick=function(){kosong();$('f5').value='4';urut={k:'t',arah:-1};gambar()};
$('cepatB').onclick=function(){kosong();$('f4').value='0';urut={k:'t',arah:-1};gambar()};
$('cepatT').onclick=function(){kosong();$('f3').value='dt';urut={k:'t',arah:-1};gambar()};
$('nol').onclick=function(){kosong();gambar()};
$('cepat1').onclick=function(){kosong();$('per').value=12;$('roe').value=12;$('lanjut').open=true;urut={k:'per',arah:1};gambar()};
$('cepat2').onclick=function(){kosong();$('fc').value='tumbuh stabil';$('dp').value=15;urut={k:'dp',arah:1};gambar()};
$('cepat3').onclick=function(){kosong();$('y').value=5;$('lanjut').open=true;urut={k:'y',arah:-1};gambar()};
muatHash();gambar();
})();
"""


def alasan_harga(h, sk):
    """Alasan arah harga 3 bulan + jangka waktu, dalam kalimat pendek.
    -> (alasan, waktu) atau (None, None)."""
    if not sk:
        return None, None
    c, ma200 = sk["harga"], sk["ma200"]
    a = []
    if ma200:
        kd = sk["st"].get("keadaan")
        tren_naik = bool(kd and kd[1])
        a.append(f"harga {'di atas' if c > ma200 else 'di bawah'} MA200 ({ribu(ma200)}) yang "
                 f"{'menanjak' if tren_naik else 'menurun'}")
    r3 = sk["st"]["ret"][63]
    if r3:
        naik3 = 100 * sum(1 for x in r3 if x > 0) / len(r3)
        a.append(f"dulu dalam keadaan serupa harga naik dalam 3 bulan di {naik3:.0f}% kejadian")
    sken = {x["nama"]: x for x in sk["skenario"]}
    hari = lambda xs: statistics.median(xs) if xs else None
    def jangka(hr):
        if hr is None:
            return "jarang terjadi"
        return f"±{hr / 5:.0f} minggu" if hr < 40 else f"±{hr / 21:.1f} bulan".replace(".", ",")
    ha, hb = hari(sk["st"]["hari_atas"]), hari(sk["st"]["hari_bawah"])
    waktu = (f"Naik ke {ribu(sk['naik_t'])} ({sken['Naik']['p']:.0f}%, {jangka(ha)}) · "
             f"datar {ribu(sk['turun_t'])}–{ribu(sk['naik_t'])} ({sken['Mendatar']['p']:.0f}%, 3 bln) · "
             f"turun ke {ribu(sk['turun_t'])} ({sken['Turun']['p']:.0f}%, {jangka(hb)})")
    arah = sk["arah"].split(" /")[0]
    return f"{arah[0].upper() + arah[1:]} karena " + "; ".join(a) + ".", waktu


SINYAL = ("BELI bertahap", "TAHAN / tunggu", "JUAL / hindari")


def sinyal_aturan(fl, ha):
    """Sinyal menurut aturan alat (BUKAN nasihat). Disusun dari uji mundur 18 Des 2026:
    - fundamental KUAT konsisten mengalahkan saham biasa (+11% s.d. +15% median 12 bln, dua uji);
      "baik" justru kalah (-6%), jadi hanya "kuat" yang diberi BELI;
    - fundamental LEMAH: median kadang tinggi (reli saham spekulatif) tetapi 1 dari 10 ambruk ~-80%,
      jadi sinyalnya soal RISIKO, bukan perkiraan hasil;
    - arah harga 3 bln hampir setara tebakan: hanya dipakai untuk cara masuk (bertahap).
    -> (sinyal, alasan)"""
    if fl == "kuat":
        if ha == "cenderung turun":
            return SINYAL[0], "bisnis kuat, tetapi harganya sedang cenderung turun; dalam uji kelompok ini lebih jarang jatuh dalam, bukan pasti untung"
        return SINYAL[0], "bisnis kuat; dalam uji kelompok ini lebih jarang jatuh dalam, bukan pasti untung"
    if fl == "lemah":
        return SINYAL[2], ("bisnis lemah: di uji mundur 1 dari 10 saham kelompok ini ambruk sekitar 80% dalam setahun; "
                           "kenaikan besarnya ada, tetapi seperti undian")
    if fl in ("baik", "netral"):
        return SINYAL[1], (f"bisnis {fl}: di uji mundur kelompok ini tidak lebih baik dari saham biasa, "
                           "jadi penilaian ini tidak memberi petunjuk apa pun")
    return SINYAL[1], "data fundamental tidak cukup untuk menilai"


def dua_potensi(h, sk):
    """Dua penilaian TERPISAH untuk halaman jelajah:
    - fundamental (fp/fl): skor laporan keuangan per industri (-5..+5) + arah laba usaha
      kuartalan (+1 naik, -1 turun). Menjawab: apakah bisnisnya membaik/sehat?
    - harga (ha/pn/up): arah 3 bulan dari skenario.py (tren MA200, sebaran sejarah,
      tanpa jejak volume sejak 18 Des 2026), peluang skenario Naik, dan jarak ke target naik. Menjawab: apakah
      harganya cenderung naik dalam 3 bulan? Keduanya bisa berbeda arah."""
    fp = h.get("f_skor")
    q = h.get("_q") or {}
    seri = q.get("OperatingIncome") or q.get("PretaxIncome") or []
    # rincian poin untuk dasbor kartu (22 Des 2026): [poin, alasan], tidak mengubah skor
    fr = [[p, t] for p, t in zip(h.get("f_poin") or [], h.get("f_alasan") or [])]
    if fr and sum(p for p, _ in fr) != h.get("f_skor"):
        fr.append([h["f_skor"] - sum(p for p, _ in fr), "Dibatasi: skor laporan paling rendah -5 dan paling tinggi +5"])
    if fp is not None and len(seri) >= 3:
        st = arah_kpi("Laba usaha", seri)["status"]
        d = 1 if st == "naik" else -1 if st == "turun" else 0
        fp += d
        fr.append([d, f"Laba usaha per kuartal {st}" if st in ("naik", "turun") else "Laba usaha per kuartal datar"])
    fl = (None if fp is None else "kuat" if fp >= 4 else "baik" if fp >= 2 else
          "netral" if fp >= 0 else "lemah")
    ha = pn = up = None
    if sk:
        ha = sk["arah"].split(" /")[0]
        pn = round(next(x["p"] for x in sk["skenario"] if x["nama"] == "Naik"))
        up = round(100 * (sk["naik_t"] / sk["harga"] - 1), 1)
    alasan, waktu = alasan_harga(h, sk)
    sg, sa = sinyal_aturan(fl, ha or "-")
    return {"fp": fp, "fl": fl or "-", "ha": ha or "-", "pn": pn, "up": up, "al": alasan, "wk": waktu,
            "sg": sg, "sa": sa, "fr": fr}


def tulis_semua(target, semua, kel_rs, ihsg_r3m, sk_map, folder, paralel=8, sorot=()):
    """Satu halaman per saham (hasil/emiten/KODE.html) + indeks dengan pencarian."""
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(folder, exist_ok=True)
    def q(h):
        try:
            h["_q"] = ambil_kuartal(h["kode"])
        except Exception:
            h["_q"] = {}
    with ThreadPoolExecutor(paralel) as ex:
        list(ex.map(q, target))
    siap = siapkan(semua)
    baris = []
    for h in target:
        try:
            k = buat_kartu(h, siap, kel_rs, ihsg_r3m, sk_map.get(h["kode"]))
        except Exception as ex:
            print(f"  kartu {h['kode']} gagal: {ex}")
            continue
        with open(os.path.join(folder, f"{h['kode']}.html"), "w", encoding="utf-8") as f:
            f.write(halaman(f"{h['kode']} · Ringkasan",
                            '<nav><a href="../index.html">&#8962; beranda</a> · <a href="index.html">semua saham</a> · '
                            '<a href="#" onclick="window.print();return false">&#11015; Simpan PDF</a></nav>' + k))
        baris.append(h)
    def bulat(v, d=1):
        return None if v is None else round(v, d)
    data, rincian = [], {}
    for h in sorted(baris, key=lambda h: h["kode"]):
        dp_ = dua_potensi(h, sk_map.get(h["kode"]))
        rincian[h["kode"]] = dp_.pop("fr")
        data.append({
            "k": h["kode"], "n": h["nama"][:40], "g": K.kelompok(h), "c": h["karakter"],
            "v": (h.get("_vonis") or "-").replace("Bukti ", ""), "h": h["harga"],
            "r3": bulat(h.get("r3m")), "r1": bulat(h.get("r1m")),
            "per": None if h["profil"] == "investasi" else bulat((h.get("_a") or {}).get("per")),
            "pbv": bulat((h.get("_a") or {}).get("pbv") or h.get("pbv"), 2), "roe": bulat(h.get("roe")),
            "y": bulat(h.get("yield")), "dp": bulat(100 * (h["harga"] / h["tinggi52"] - 1)) if h.get("tinggi52") else None,
            "t": bulat(h.get("nilai20", 0) / 1e9), "s": h.get("total"),
            "x": 1 if h["kode"] in (sorot or ()) else 0, **dp_})
    isi = (f'<nav><a href="../index.html">&#8592; beranda</a> · <a href="../petunjuk.html">cara pakai</a></nav>'
           f'<h2 style="font-size:24px;margin:8px 0">Jelajah saham · {date.today():%d-%m-%Y}</h2>'
           f'<p class="redup">{len(baris)} saham (likuid + pantauan + kandidat + tambahan). Filter tersimpan di alamat '
           f'halaman, jadi bisa dijadikan bookmark.</p>' + JELAJAH_HTML
           + '<script>var DATA=' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + ';</script>'
           + '<script>' + JELAJAH_JS + '</script>')
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(halaman("Semua saham · Ringkasan", isi))
    with open(os.path.join(folder, "_rincian_fundamental.json"), "w", encoding="utf-8") as f:   # untuk dasbor.py
        json.dump(rincian, f, ensure_ascii=False)
    return len(baris)
