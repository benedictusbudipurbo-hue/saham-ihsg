"""
Laporan seluruh saham IHSG: skor teknikal, alasan, peluang historis, backtest
dan grafik, dalam satu halaman HTML (hasil/laporan_YYYY-MM-DD.html).

PENTING: alat BELAJAR, bukan nasihat investasi. "Kandidat" = saham yang sinyal
teknikalnya paling kuat hari ini DAN di masa lalu sinyal serupa paling sering
diikuti kenaikan. Itu tetap statistik masa lalu, bukan jaminan.

Cara pakai:
  python laporan_ihsg.py              -> semua emiten di daftar_emiten.csv
  python laporan_ihsg.py --top 40     -> 40 kandidat dengan grafik
  python laporan_ihsg.py --min-nilai 2   -> batas likuiditas Rp 2 miliar/hari

Daftar emiten diambil dari Wikipedia (Daftar perusahaan yang tercatat di BEI);
perbarui daftar_emiten.csv bila ada IPO baru / delisting.
"""
import argparse
import csv
import html
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import berita as B
import fundamental as F
import panduan as P
import saham_ihsg as S
import sektor as K

FOLDER = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- data
def ambil_dengan_cache(kode, tahun):
    """Data harian disimpan per hari, supaya laporan bisa dibuat ulang cepat."""
    folder = os.path.join(FOLDER, "cache", date.today().isoformat())
    os.makedirs(folder, exist_ok=True)
    berkas = os.path.join(folder, f"{kode}_{tahun}th.json")
    if os.path.exists(berkas):
        with open(berkas, encoding="utf-8") as f:
            b = json.load(f)
        for r in b:
            r["t"] = date.fromisoformat(r["t"])
        return b
    for coba in range(3):
        try:
            b = S.ambil_data(kode, tahun)
            break
        except Exception as e:
            if "terlalu sedikit" in str(e) or "tidak ditemukan" in str(e) or coba == 2:
                raise
            time.sleep(2 + 3 * coba)
    with open(berkas, "w", encoding="utf-8") as f:
        json.dump([{**r, "t": r["t"].isoformat()} for r in b], f)
    return b


def analisa_satu(emiten, tahun, hari):
    kode = emiten["kode"]
    b = S.hitung_indikator(ambil_dengan_cache(kode, tahun))
    i = len(b) - 1
    r = b[i]
    s, alasan = S.skor(b, i)
    if s is None:
        raise ValueError("indikator belum lengkap")
    if (date.today() - r["t"]).days > 10:
        raise ValueError(f"tidak diperdagangkan sejak {r['t']}")
    p = S.peluang_historis(b, hari, s)
    bt = S.backtest(b)
    c = r["c"]
    nilai20 = sum(x["c"] * x["v"] for x in b[-20:]) / 20       # rupiah/hari
    th = b[-250:]
    tinggi52, rendah52 = max(x["h"] for x in th), min(x["l"] for x in th)
    ret = lambda n: 100 * (c / b[-1 - n]["c"] - 1) if len(b) > n else None
    (p_lama, n_lama), (p_baru, n_baru) = (
        uji_pola(b, hari, s) if tahun >= 6 else ((None, 0), (None, 0)))
    terulang = (p_lama is not None and p_baru is not None and n_lama >= 30
                and n_baru >= 20 and p_lama >= 55 and p_baru >= 55)
    profil = K.profil_untuk(kode, emiten.get("nama"), emiten.get("sektor"))
    try:
        fund = F.nilai_fundamental(F.ambil_fundamental(kode), c, emiten.get("sektor"), profil)
    except Exception:
        fund = None
    fund = fund or {"f_skor": None, "f_alasan": ["Data laporan keuangan tidak tersedia"],
                    "per": None, "pbv": None, "roe": None, "der": None, "yield": None,
                    "riwayat": [], "g_buku": None}
    sik = F.siklus(b)
    th_penuh = [r for _, r, jalan in sik["tahunan"] if not jalan]
    nilai20_ = sum(x["c"] * x["v"] for x in b[-20:]) / 20
    kar, kar_ket = K.karakter(sik["tahunan"], 100 * r["atr"] / c, nilai20_, c, profil)
    # ukuran jangka panjang untuk panduan.py (dihitung sebelum b dipotong 130 hari)
    tutup = [x["c"] for x in b]
    ma200 = sum(tutup[-200:]) / 200 if len(tutup) >= 200 else None
    ma200_lalu = sum(tutup[-220:-20]) / 200 if len(tutup) >= 220 else None
    lima = tutup[-1250:]
    lo5, hi5 = min(lima), max(lima)
    tahun_data = (b[-1]["t"] - b[0]["t"]).days / 365.25
    awal = next((x for x in b if (b[-1]["t"] - x["t"]).days <= 3653), b[0])
    th_cagr = (b[-1]["t"] - awal["t"]).days / 365.25
    cagr = 100 * ((c / awal["c"]) ** (1 / th_cagr) - 1) if th_cagr >= 3 else None
    harga_q = {}                       # penutupan akhir tiap kuartal (untuk jejak panjang)
    for x in b:
        harga_q[(x["t"].year, (x["t"].month - 1) // 3 + 1)] = x["c"]
    return {
        **fund, **sik, "profil": profil, "karakter": kar, "karakter_ket": kar_ket,
        "ma200": ma200, "ma200_lalu": ma200_lalu, "lo5": lo5, "hi5": hi5,
        "pos5": (c - lo5) / (hi5 - lo5) if hi5 > lo5 else None,
        "puncak_semua": max(x["h"] for x in b), "tahun_data": tahun_data,
        "cagr": cagr, "th_cagr": th_cagr, "harga_q": sorted(harga_q.items())[-61:],
        "koreksi": K.statistik_koreksi(b),
        "naik_th_pct": 100 * sum(1 for x in th_penuh if x > 0) / len(th_penuh) if th_penuh else None,
        "p_lama": p_lama, "n_lama": n_lama, "p_baru": p_baru, "n_baru": n_baru,
        "terulang": terulang, "tahun": tahun,
        **emiten, "b": b[-130:], "tanggal": r["t"], "harga": c, "skor": s,
        "alasan": alasan, "label": label_skor(s),
        "peluang": p["naik_pct"] if p else None, "n": p["n"] if p else 0,
        "rata": p["rata_pct"] if p else None,
        "bt": bt["strategi_pct"], "tahan": bt["tahan_pct"], "bt_n": bt["jumlah"],
        "bt_menang": bt["menang_pct"], "nilai20": nilai20,
        "r1m": ret(21), "r3m": ret(63), "tinggi52": tinggi52, "rendah52": rendah52,
        "atr_pct": 100 * r["atr"] / c, "stop": S.fraksi(c - 2 * r["atr"]),
        "rsi": r["rsi"],
    }


def uji_pola(b, hari, skor_kini, tahun_baru=3):
    """Uji apakah pola 'skor X -> naik' terulang: peluang dihitung terpisah untuk
    periode LAMA (dipakai mencari pola) dan periode BARU (3 tahun terakhir, ujian).
    Pola yang hanya bagus di periode lama kemungkinan kebetulan."""
    batas = b[-1]["t"].replace(year=b[-1]["t"].year - tahun_baru)
    lama, baru = [], []
    for i in range(len(b) - hari):
        s, _ = S.skor(b, i)
        if s != skor_kini:
            continue
        ret = b[i + hari]["c"] / b[i]["c"] - 1
        (lama if b[i]["t"] < batas else baru).append(ret)
    f = lambda x: (100 * sum(1 for r in x if r > 0) / len(x), len(x)) if x else (None, 0)
    return f(lama), f(baru)


def musiman(b):
    """Pola bulanan: bulan berjalan naik di berapa tahun dari semua tahun data."""
    akhir_bulan = {}
    for r in b:
        akhir_bulan[(r["t"].year, r["t"].month)] = r["c"]
    kunci = sorted(akhir_bulan)
    hasil = {}
    for (y, m), (y0, m0) in zip(kunci[1:], kunci[:-1]):
        hasil.setdefault(m, []).append(akhir_bulan[(y, m)] / akhir_bulan[(y0, m0)] - 1)
    bln = b[-1]["t"].month
    x = hasil.get(bln, [])
    if len(x) < 4:
        return None
    return {"bulan": bln, "naik": sum(1 for r in x if r > 0), "dari": len(x),
            "rata": 100 * sum(x) / len(x)}


NB = {"A": "unggul", "B": "tertinggal", "-": "tengah"}      # skor baru, 5 hari


def label_skor(s):
    return ("KUAT NAIK" if s >= 3 else "CENDERUNG NAIK" if s >= 1 else
            "NETRAL" if s == 0 else "CENDERUNG TURUN" if s >= -2 else "KUAT TURUN")


# ---------------------------------------------------------------- grafik SVG
def grafik(h):
    b = h["b"][-120:]
    W, P1, P2, P3, KIRI, KANAN = 680, 200, 50, 60, 8, 52
    lebar = W - KIRI - KANAN
    harga = [x["c"] for x in b]
    nilai = harga + [x["s20"] for x in b if x["s20"]] + [x["s50"] for x in b if x["s50"]]
    hi, lo = max(nilai), min(nilai)
    lo, hi = lo - (hi - lo) * 0.05, hi + (hi - lo) * 0.05
    X = lambda i: KIRI + lebar * i / (len(b) - 1)
    Y = lambda v: 10 + (P1 - 10) * (1 - (v - lo) / (hi - lo or 1))

    def garis(kunci, warna, tebal):
        titik = [f"{X(i):.1f},{Y(x[kunci]):.1f}" for i, x in enumerate(b) if x[kunci]]
        return (f'<polyline points="{" ".join(titik)}" fill="none" stroke="{warna}" '
                f'stroke-width="{tebal}" stroke-linejoin="round"/>')

    out = [f'<svg viewBox="0 0 {W} {P1 + P2 + P3 + 30}" class="grafik" role="img" '
           f'aria-label="Grafik {h["kode"]}">']
    # sumbu harga
    for k in range(5):
        v = lo + (hi - lo) * k / 4
        y = Y(v)
        out.append(f'<line x1="{KIRI}" x2="{W - KANAN}" y1="{y:.1f}" y2="{y:.1f}" class="kisi"/>'
                   f'<text x="{W - KANAN + 4}" y="{y + 4:.1f}" class="lbl">{v:,.0f}</text>')
    # area stop-loss
    if lo < h["stop"] < hi:
        y = Y(h["stop"])
        out.append(f'<line x1="{KIRI}" x2="{W - KANAN}" y1="{y:.1f}" y2="{y:.1f}" '
                   f'class="stop"/><text x="{KIRI + 4}" y="{y - 4:.1f}" class="lbl merah">'
                   f'stop-loss {h["stop"]:,.0f}</text>')
    out.append(garis("s50", "#e8834a", 1.5))
    out.append(garis("s20", "#8a6bd1", 1.5))
    out.append(garis("c", "#1f6feb", 2))
    # volume
    vmax = max(x["v"] for x in b) or 1
    y0 = P1 + 10 + P2
    for i, x in enumerate(b):
        tinggi = (P2 - 6) * x["v"] / vmax
        naik = i == 0 or x["c"] >= b[i - 1]["c"]
        out.append(f'<rect x="{X(i) - 1.6:.1f}" y="{y0 - tinggi:.1f}" width="3.2" '
                   f'height="{tinggi:.1f}" class="{"vn" if naik else "vt"}"/>')
    out.append(f'<text x="{W - KANAN + 4}" y="{y0 - P2 + 12}" class="lbl">volume</text>')
    # RSI
    r0 = y0 + 10
    YR = lambda v: r0 + P3 * (1 - v / 100)
    for v in (30, 70):
        out.append(f'<line x1="{KIRI}" x2="{W - KANAN}" y1="{YR(v):.1f}" y2="{YR(v):.1f}" '
                   f'class="kisi"/><text x="{W - KANAN + 4}" y="{YR(v) + 4:.1f}" class="lbl">{v}</text>')
    titik = [f"{X(i):.1f},{YR(x['rsi']):.1f}" for i, x in enumerate(b) if x["rsi"] is not None]
    out.append(f'<polyline points="{" ".join(titik)}" fill="none" stroke="#2a9d8f" stroke-width="1.4"/>')
    out.append(f'<text x="{W - KANAN + 4}" y="{r0 + P3 / 2 + 4}" class="lbl">RSI</text>')
    # tanggal
    for i in (0, len(b) // 2, len(b) - 1):
        anchor = "start" if i == 0 else "end" if i == len(b) - 1 else "middle"
        out.append(f'<text x="{X(i):.1f}" y="{r0 + P3 + 16}" class="lbl" text-anchor="{anchor}">'
                   f'{b[i]["t"].strftime("%d %b %y")}</text>')
    out.append("</svg>")
    return "".join(out)


def mini(h):
    harga = [x["c"] for x in h["b"][-60:]]
    hi, lo = max(harga), min(harga)
    t = " ".join(f"{90 * i / (len(harga) - 1):.1f},{22 - 20 * (v - lo) / (hi - lo or 1):.1f}"
                 for i, v in enumerate(harga))
    warna = "#1a7f37" if harga[-1] >= harga[0] else "#cf222e"
    return (f'<svg viewBox="0 0 90 24" class="mini"><polyline points="{t}" fill="none" '
            f'stroke="{warna}" stroke-width="1.5"/></svg>')


# ---------------------------------------------------------------- HTML
def fmt_skor(v):
    return "-" if v is None else f"{v:+d}"


def angka(v, satuan, desimal=1):
    return "-" if v is None else f"{v:,.{desimal}f}{satuan}"


def rp(v):
    return f"Rp {v / 1e9:,.1f} M" if v >= 1e9 else f"Rp {v / 1e6:,.0f} jt"


def persen(v, tanda=True):
    return "-" if v is None else (f"{v:+.1f}%" if tanda else f"{v:.0f}%")


def alasan_tambahan(h):
    a = []
    jarak = 100 * (h["harga"] / h["tinggi52"] - 1)
    a.append(f"Harga {abs(jarak):.0f}% di bawah tertinggi 52 minggu ({h['tinggi52']:,.0f})"
             if jarak < -1 else "Harga dekat/di tertinggi 52 minggu (breakout?)")
    a.append(f"Kinerja 1 bulan {persen(h['r1m'])}, 3 bulan {persen(h['r3m'])}")
    a.append(f"Nilai transaksi rata-rata {rp(h['nilai20'])}/hari; gerak harian ±{h['atr_pct']:.1f}%")
    if h["peluang"] is not None:
        a.append(f"Sejarah {h['tahun']} tahun: dari {h['n']} hari dengan skor {h['skor']:+d}, "
                 f"{h['peluang']:.0f}% naik 5 hari kemudian (rata-rata {persen(h['rata'])})")
    if h["p_lama"] is not None or h["p_baru"] is not None:
        a.append(f"Uji pola terulang: periode lama {persen(h['p_lama'], False)} naik "
                 f"(n={h['n_lama']}) → 3 tahun terakhir {persen(h['p_baru'], False)} "
                 f"(n={h['n_baru']}) → "
                 + ("POLA TERULANG (lolos di kedua periode)" if h["terulang"]
                    else "belum terbukti terulang"))
    a.append(f"Backtest aturan skor: {persen(h['bt'])} vs beli-dan-tahan {persen(h['tahan'])} "
             f"({h['bt_n']} transaksi, {h['bt_menang']:.0f}% untung)")
    if h["papan"] and "Pemantauan" in h["papan"]:
        a.append("PERHATIAN: papan Pemantauan Khusus (risiko tinggi)")
    return a


def tabel_sektor(sektor_rs, ihsg_r3m, ihsg_r1m):
    baris = []
    for sk, x in sorted(sektor_rs.items(), key=lambda kv: -(kv[1]["r3m"] or -99)):
        if sk in ("`", "}"):
            continue
        musim = [(m, v) for m, v in enumerate(x["musim"]) if v is not None]
        terbaik = max(musim, key=lambda mv: mv[1])[0] if musim else None
        terburuk = min(musim, key=lambda mv: mv[1])[0] if musim else None
        baris.append(
            f'<tr><td class="kiri"><b>{html.escape(sk)}</b></td><td>{x["jumlah"]} / {x["likuid"]}</td>'
            f'<td>{persen(x["r1m"])}</td><td>{persen(x["r3m"])}</td>'
            f'<td>{angka(x["per"], "x")}</td><td>{angka(x["pbv"], "x", 2)}</td>'
            f'<td>{angka(x["roe"], "%", 0)}</td><td>{angka(x["yield"], "%")}</td>'
            f'<td>{angka(x["naik_th"], "%", 0)}</td>'
            f'<td>{F.BULAN[terbaik] if terbaik is not None else "-"} / '
            f'{F.BULAN[terburuk] if terburuk is not None else "-"}</td>'
            f'<td>{x["teknikal"]:+.1f}</td></tr>')
    return (f'<p>IHSG: 1 bulan {persen(ihsg_r1m)}, 3 bulan {persen(ihsg_r3m)}. Angka sektor = '
            'median saham likuid di sektor itu. Diurutkan dari sektor terkuat 3 bulan.</p>'
            '<div class="tabel"><table><thead><tr><th class="kiri">Sektor</th><th>Saham / likuid</th>'
            '<th>1 bln</th><th>3 bln</th><th>PER</th><th>PBV</th><th>ROE</th><th>Yield</th>'
            '<th>Tahun naik</th><th>Bulan terbaik / terburuk</th><th>Teknikal</th></tr></thead>'
            f'<tbody>{"".join(baris)}</tbody></table></div>')


def buat_kartu(daftar):
    kartu = []
    for no, h in enumerate(daftar, 1):
        alasan = "".join(f"<li>{html.escape(x)}</li>" for x in h["alasan"] + alasan_tambahan(h))
        kartu.append(f"""
<section class="kartu" id="{h['kode']}">
  <div class="judul"><span class="no">{no}</span><b>{h['kode']}</b>
    <span class="nama">{html.escape(h['nama'])} · {html.escape(h['sektor'])}</span>
    <span class="harga">{h['harga']:,.0f}</span>
    <span class="pil kuat">total {h['total']:+d}</span>
    <span class="pil">tren {h['skor']:+d}</span>
    {f'<span class="pil">skor 5 hari: {NB[h["nb"][1]]}</span>' if h.get("nb") else ''}
    <span class="pil">fundamental {fmt_skor(h['f_skor'])}</span>
    <span class="pil">siklus {h['c_skor']:+d}</span>
    <span class="pil">sektor {h['k_skor']:+d}</span>
    <span class="pil">berita {h['b_skor']:+d}</span>
    <span class="pil kar">{h['karakter']}</span>
    {'<span class="pil kuat">pola terulang</span>' if h['terulang'] else ''}</div>
  {grafik(h)}
  <div class="leg"><i style="background:#1f6feb"></i>harga <i style="background:#8a6bd1"></i>MA20
    <i style="background:#e8834a"></i>MA50 <i style="background:#cf222e"></i>stop-loss 2×ATR</div>
  <h3>Sektor &amp; karakter</h3>
  <ul>{''.join(f"<li>{html.escape(x)}</li>" for x in h['k_alasan'])}</ul>
  <h3>Teknikal</h3><ul>{alasan}</ul>
  <h3>Fundamental</h3>
  <div class="dua"><ul>{''.join(f"<li>{html.escape(x)}</li>" for x in h['f_alasan'])}</ul>
    {F.tabel_keuangan(h['riwayat'])}</div>
  <h3>Berita 14 hari terakhir</h3>
  <ul>{''.join(f"<li>{html.escape(x)}</li>" for x in h['b_alasan'])}</ul>
  {daftar_berita(h['berita'])}
  <h3>Siklus harga tahunan</h3>
  <div class="dua">{F.grafik_tahunan(h['tahunan'])}{F.grafik_musim(h['musim'], h['tanggal'].month)}</div>
  <ul>{''.join(f"<li>{html.escape(x)}</li>" for x in h['c_alasan'])}</ul>
</section>""")
    return kartu

def daftar_berita(daftar, batas=8):
    if not daftar:
        return ""
    tanda = {1: '<span class="bpos">+</span>', -1: '<span class="bneg">−</span>',
             0: '<span class="bnet">·</span>'}
    baris = "".join(
        f'<li>{tanda[b["nada"]]} <a href="{html.escape(b["link"] or "#")}" target="_blank" '
        f'rel="noopener">{html.escape(b["judul"])}</a> <span class="sumber">{html.escape(b["sumber"])}'
        f' · {b["tanggal"][:10]}</span></li>' for b in daftar[:batas])
    return f'<ul class="berita">{baris}</ul>'


def panel_makro(makro, pasar):
    kotak = []
    for m in makro:
        seri = m["seri"]
        hi, lo = max(seri), min(seri)
        t = " ".join(f"{80 * i / (len(seri) - 1):.1f},{20 - 18 * (v - lo) / (hi - lo or 1):.1f}"
                     for i, v in enumerate(seri))
        warna = "#1a7f37" if (m["r1m"] or 0) >= 0 else "#cf222e"
        kotak.append(f'<div class="makro"><b>{html.escape(m["nama"])}</b><span class="angka">'
                     f'{m["nilai"]:,.2f}</span><svg viewBox="0 0 80 22"><polyline points="{t}" '
                     f'fill="none" stroke="{warna}" stroke-width="1.5"/></svg>'
                     f'<span>1 bln {persen(m["r1m"])} · 3 bln {persen(m["r3m"])}</span>'
                     f'<small>{html.escape(m["arti"])}</small></div>')
    return (f'<div class="grid-makro">{"".join(kotak)}</div>'
            '<p class="kecilteks">Harga batu bara, nikel dan CPO tidak tersedia di sumber data '
            'ini; untuk saham sektor itu cek harga komoditasnya sendiri.</p>'
            '<h3>Berita pasar 3 hari terakhir</h3>' + daftar_berita(pasar, 8))


# Batas transaksi untuk KARTU per saham (pengguna 18 Des 2026: diturunkan dari Rp5 M ke Rp1 M/hari supaya
# bank daerah seperti BJTM/BJBR ikut). Kandidat harian tetap memakai --min-nilai (default Rp5 M).
KARTU_MIN_NILAI = 1e9


def tulis_html(semua, kandidat, gagal, berkas, min_nilai, sektor_rs, ihsg_r3m, ihsg_r1m, pantau=(),
               makro=(), pasar=()):
    tgl = max(h["tanggal"] for h in semua)
    kartu = buat_kartu(kandidat)
    kartu_pantau = buat_kartu(pantau)

    baris = []
    for h in sorted(semua, key=lambda h: (h["total"], h["skor"]), reverse=True):
        kelas = "pos" if h["total"] > 0 else "neg" if h["total"] < 0 else ""
        baris.append(
            f'<tr class="{kelas}" data-likuid="{1 if h["nilai20"] >= min_nilai else 0}">'
            f'<td><b>{h["kode"]}</b></td><td class="kiri">{html.escape(h["nama"][:34])}</td>'
            f'<td class="kiri">{html.escape(h["sektor"])}</td>'
            f'<td class="kiri">{h["karakter"]}</td>'
            f'<td data-v="{h["harga"]}">{h["harga"]:,.0f}</td><td>{mini(h)}</td>'
            f'<td data-v="{h["total"]}">{h["total"]:+d}</td>'
            f'<td data-v="{h["skor"]}">{h["skor"]:+d}</td>'
            f'<td data-v="{h["f_skor"] if h["f_skor"] is not None else -9}">{fmt_skor(h["f_skor"])}</td>'
            f'<td data-v="{h["c_skor"]}">{h["c_skor"]:+d}</td>'
            f'<td data-v="{h["k_skor"]}">{h["k_skor"]:+d}</td>'
            f'<td data-v="{h["per"] or 9999}">{angka(h["per"], "x")}</td>'
            f'<td data-v="{h["pbv"] or 9999}">{angka(h["pbv"], "x", 2)}</td>'
            f'<td data-v="{h["roe"] if h["roe"] is not None else -999}">{angka(h["roe"], "%", 0)}</td>'
            f'<td data-v="{h["yield"] or 0}">{angka(h["yield"], "%")}</td>'
            f'<td data-v="{h["peluang"] or -1}">{persen(h["peluang"], False)}</td>'
            f'<td data-v="{h["r1m"] or 0}">{persen(h["r1m"])}</td>'
            f'<td data-v="{h["r3m"] or 0}">{persen(h["r3m"])}</td>'
            f'<td data-v="{h["rsi"]:.0f}">{h["rsi"]:.0f}</td>'
            f'<td data-v="{h["nilai20"]}">{rp(h["nilai20"])}</td>'
            f'<td data-v="{h["bt"]}">{persen(h["bt"])}</td>'
            f'<td data-v="{"B-A".find(h["nb"][1]) if h.get("nb") else -1}">{NB[h["nb"][1]] if h.get("nb") else "–"}</td></tr>')

    nb = [h["nb"][1] for h in semua if h.get("nb")]        # skor baru 5 hari (skor_baru.py); label lama setara tebakan, diganti 23 Des 2026
    ringkas = (f'<a href="skor_baru.html">Skor baru</a> 5 hari untuk {len(nb)} saham likuid: cenderung unggul <b>{nb.count("A")}</b> · tengah <b>{nb.count("-")}</b> · '
               f'cenderung tertinggal <b>{nb.count("B")}</b> (dibanding saham biasa, bukan arah naik/turun)' if nb else "Skor baru belum tersedia")
    pk = [h["peluang"] for h in kandidat if h["peluang"] is not None]
    rata_kandidat = sum(pk) / len(pk) if pk else 0

    isi = f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Laporan Saham IHSG {tgl}</title><style>
body{{font:15px/1.5 system-ui,sans-serif;margin:0;background:#f6f7f9;color:#1f2328}}
main{{max-width:960px;margin:auto;padding:16px}}
h1{{font-size:24px;margin:8px 0}} h2{{margin-top:32px}}
.peringatan{{background:#fff4e5;border-left:4px solid #e8834a;padding:10px 14px;border-radius:6px}}
.kartu{{background:#fff;border:1px solid #d8dee4;border-radius:10px;padding:12px 14px;margin:14px 0}}
.judul{{display:flex;flex-wrap:wrap;gap:8px;align-items:baseline}}
.judul b{{font-size:20px}} .nama{{color:#656d76;flex:1}} .harga{{font-size:18px;font-weight:600}}
.no{{background:#1f2328;color:#fff;border-radius:50%;width:24px;height:24px;display:inline-grid;place-items:center;font-size:12px}}
.pil{{background:#eef1f4;border-radius:12px;padding:1px 9px;font-size:13px}} .kuat{{background:#dafbe1;color:#1a7f37}}
.grafik{{width:100%;height:auto;margin-top:6px}} .kisi{{stroke:#e5e8eb}} .stop{{stroke:#cf222e;stroke-dasharray:5 4}}
.lbl{{font-size:11px;fill:#656d76}} .merah{{fill:#cf222e}} .vn{{fill:#9fd8ad}} .vt{{fill:#f2a7a7}}
.leg{{font-size:12px;color:#656d76}} .leg i{{display:inline-block;width:12px;height:3px;margin:0 4px 3px 10px}}
ul{{margin:6px 0 0;padding-left:20px}}
table{{border-collapse:collapse;width:100%;background:#fff;font-size:13px}}
th,td{{padding:4px 6px;border-bottom:1px solid #eaeef2;text-align:right;white-space:nowrap}}
th{{position:sticky;top:0;background:#eef1f4;cursor:pointer}} .kiri{{text-align:left}}
h3{{font-size:15px;margin:14px 0 2px;color:#424a53;border-top:1px solid #eaeef2;padding-top:8px}}
.dua{{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-start}} .dua>ul{{flex:1;min-width:260px}}
.kecil{{width:330px;max-width:100%;height:auto;background:#fafbfc;border-radius:6px}}
.vn2{{fill:#4caf6a}} .vt2{{fill:#e5534b}} .jalan{{opacity:.55;stroke:#1f2328;stroke-width:1}} .tebal{{font-weight:700;fill:#1f2328}}
table.keu{{width:auto;font-size:12px}} table.keu th{{position:static;cursor:default}}
.kar{{background:#ddf4ff;color:#0969da}}
tr.pos td:nth-child(7){{color:#1a7f37;font-weight:600}} tr.neg td:nth-child(7){{color:#cf222e}}
.mini{{width:90px;height:24px}} .tabel{{max-height:70vh;overflow:auto;border:1px solid #d8dee4;border-radius:8px}}
.grid-makro{{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px}}
.makro{{background:#fff;border:1px solid #d8dee4;border-radius:8px;padding:8px 10px;display:flex;flex-direction:column;font-size:13px}}
.makro .angka{{font-size:18px;font-weight:600}} .makro svg{{width:100%;height:26px}} .makro small{{color:#656d76}}
.kecilteks{{font-size:12px;color:#656d76}} .berita{{list-style:none;padding-left:4px}} .berita li{{margin:3px 0}}
.berita a{{color:#0969da;text-decoration:none}} .sumber{{color:#8c959f;font-size:12px}}
.bpos,.bneg,.bnet{{display:inline-block;width:16px;text-align:center;font-weight:700}}
.bpos{{color:#1a7f37}} .bneg{{color:#cf222e}} .bnet{{color:#8c959f}}
input{{padding:6px 10px;width:220px;border:1px solid #d0d7de;border-radius:6px}}
</style></head><body><main>
<h1>Laporan Saham IHSG · {tgl.strftime('%d %B %Y')}</h1>
<p><a href="panduan_{date.today().isoformat()}.html">&#8594; Panduan Investasi (sejarah 15 tahun, arah per saham, aturan portofolio)</a> · <a href="skenario_{date.today().isoformat()}.html">&#8594; Skenario arah harga (pantauan + kandidat teratas, rapor ketepatan)</a> · <a href="ringkasan_{date.today().isoformat()}.html">&#8594; Ringkasan emiten (sorotan pertumbuhan, karakter, pembanding)</a></p>
<p class="peringatan"><b>Alat belajar, bukan rekomendasi beli/jual.</b> Skor dibuat dari
5 aturan teknikal (tren MA50, MA20 vs MA50, MACD, RSI, lonjakan volume). "Peluang" =
seberapa sering, di {semua[0]['tahun']} tahun data, saham itu naik 5 hari bursa setelah hari dengan skor
yang sama. Angka di sekitar 50% berarti tidak lebih baik dari lempar koin.
Angka "tren" ini hanya menggambarkan keadaan sekarang; perkiraan jangka pendek memakai <a href="skor_baru.html">Skor baru</a> (kolom Skor 5 hari).
<b>Total</b> = teknikal (-5..+5) + fundamental (-5..+5: laba, ROE, pertumbuhan, PER, PBV,
utang, dividen; aturannya berbeda per industri: bank, investasi/holding, komoditas, properti,
infrastruktur, teknologi, defensif) + siklus (-2..+2: musiman bulan ini dan depan) + sektor
(-2..+2: kekuatan sektor vs IHSG, valuasi vs rekan sektor, pemulihan setelah koreksi untuk
saham bertipe tumbuh stabil) + berita (-2..+2, hanya kandidat dan pantauan: nada judul
berita 14 hari, dinilai dari daftar kata, bukan AI). Kondisi ekonomi ditampilkan di panel
makro tetapi TIDAK dihitung ke skor.</p>

<h2>Makro &amp; suasana pasar</h2>
{panel_makro(makro, pasar)}

<h2>Ringkasan sektor</h2>
{tabel_sektor(sektor_rs, ihsg_r3m, ihsg_r1m)}
<p>Dianalisa <b>{len(semua)}</b> saham ({len(gagal)} dilewati: tidak ada data / tidak aktif).
{ringkas}.</p>

<h2>Kandidat berpotensi naik ({len(kandidat)})</h2>
<p>Syarat: teknikal ≥ +2 DAN fundamental ≥ +2, likuid (nilai transaksi ≥ {rp(min_nilai)}/hari),
bukan papan Pemantauan Khusus; diurutkan dari skor total tertinggi. Rata-rata peluang
historis 5 hari kandidat: <b>{rata_kandidat:.0f}%</b>.</p>
{''.join(kartu) or '<p>Tidak ada saham yang memenuhi syarat hari ini.</p>'}
{('<h2>Saham pantauan (' + str(len(kartu_pantau)) + ')</h2><p>Dari pantauan.txt, ditampilkan '
  'lengkap apa pun skornya.</p>' + ''.join(kartu_pantau)) if kartu_pantau else ''}

<h2>Semua saham</h2>
<p><input id="cari" placeholder="Cari kode / nama / sektor">
<label><input type="checkbox" id="likuid" checked style="width:auto"> hanya yang likuid</label>
· klik judul kolom untuk mengurutkan</p>
<div class="tabel"><table id="t"><thead><tr><th class="kiri">Kode</th><th class="kiri">Nama</th>
<th class="kiri">Sektor</th><th class="kiri">Karakter</th><th>Harga</th><th>60 hari</th><th>Total</th>
<th>Tekn</th><th>Fund</th><th>Siklus</th><th>Sektor</th><th>PER</th><th>PBV</th><th>ROE</th><th>Yield</th><th>Peluang 5h</th>
<th>1 bln</th><th>3 bln</th><th>RSI</th><th>Nilai/hari</th><th>Backtest</th><th>Skor 5 hari</th></tr></thead>
<tbody>{''.join(baris)}</tbody></table></div>
<p style="color:#656d76;font-size:12px">Data: Yahoo Finance (bisa telat/keliru, cocokkan
dengan aplikasi sekuritas). Biaya backtest: beli 0,15%, jual 0,25%. Dibuat {date.today()}.</p>
</main><script>
const t=document.getElementById('t'),cari=document.getElementById('cari'),lik=document.getElementById('likuid');
function saring(){{const q=cari.value.toLowerCase();for(const r of t.tBodies[0].rows){{
 r.style.display=(r.textContent.toLowerCase().includes(q)&&(!lik.checked||r.dataset.likuid==='1'))?'':'none'}}}}
cari.oninput=saring;lik.onchange=saring;saring();
t.tHead.onclick=e=>{{const th=e.target.closest('th');if(!th)return;const k=th.cellIndex;
 const naik=th.dataset.a!=='1';th.dataset.a=naik?'1':'0';const rows=[...t.tBodies[0].rows];
 rows.sort((a,b)=>{{const x=a.cells[k],y=b.cells[k];const vx=x.dataset.v,vy=y.dataset.v;
  const c=vx!==undefined?(+vx)-(+vy):x.textContent.localeCompare(y.textContent);return naik?c:-c}});
 rows.forEach(r=>t.tBodies[0].appendChild(r))}};
</script></body></html>"""
    with open(berkas, "w", encoding="utf-8") as f:
        f.write(isi)


# ---------------------------------------------------------------- utama
def main():
    ap = argparse.ArgumentParser(description="Laporan seluruh saham IHSG (alat belajar)")
    ap.add_argument("--top", type=int, default=30, help="jumlah kandidat dengan grafik")
    ap.add_argument("--min-nilai", type=float, default=5,
                    help="nilai transaksi minimal, miliar rupiah/hari (default 5)")
    ap.add_argument("--tahun", type=int, default=3)
    ap.add_argument("--paralel", type=int, default=8)
    ap.add_argument("--kode", default="", help="saham tambahan untuk halaman ringkasan, mis. BBRI,TLKM")
    ap.add_argument("--tanpa-semua", action="store_true",
                    help="lewati halaman ringkasan per saham (hasil/emiten/)")
    a = ap.parse_args()
    min_nilai = a.min_nilai * 1e9

    with open(os.path.join(FOLDER, "daftar_emiten.csv"), encoding="utf-8") as f:
        emiten = list(csv.DictReader(f))

    semua, gagal, selesai = [], [], [0]

    def kerja(e):
        try:
            semua.append(analisa_satu(e, a.tahun, 5))
        except Exception as ex:
            gagal.append((e["kode"], str(ex)[:60]))
        selesai[0] += 1
        if selesai[0] % 50 == 0:
            print(f"  {selesai[0]}/{len(emiten)} ...", flush=True)

    print(f"Mengambil data {len(emiten)} emiten ...", flush=True)
    with ThreadPoolExecutor(a.paralel) as ex:
        list(ex.map(kerja, emiten))

    # tahap 2: bandingkan dengan rekan sektor dan IHSG
    try:
        import urllib.request as U
        d = json.load(U.urlopen(U.Request(
            "https://query1.finance.yahoo.com/v8/finance/chart/%5EJKSE?range=6mo&interval=1d",
            headers={"User-Agent": "Mozilla/5.0"}), timeout=20))
        tutup = [x for x in d["chart"]["result"][0]["indicators"]["quote"][0]["close"] if x]
        ihsg_r3m = 100 * (tutup[-1] / tutup[-64] - 1)
        ihsg_r1m = 100 * (tutup[-1] / tutup[-22] - 1)
    except Exception:
        ihsg_r3m = ihsg_r1m = None
    sektor_rs = K.ringkasan_sektor(semua, min_nilai)
    kel_rs = K.ringkasan_sektor(semua, min_nilai, K.kelompok)
    for nama in ("Bank", "Investasi / holding"):          # tampil juga di tabel sektor
        if nama in kel_rs:
            sektor_rs[nama + " (kelompok)"] = kel_rs[nama]
    for h in semua:
        kel = K.kelompok(h)
        h["k_skor"], h["k_alasan"] = K.nilai_sektor(h, kel_rs[kel], ihsg_r3m, kel)
        h["total"] = h["skor"] + (h["f_skor"] or 0) + h["c_skor"] + h["k_skor"]
        h["b_skor"], h["b_alasan"], h["berita"] = 0, ["Berita tidak dicek (hanya kandidat dan pantauan)"], []

    # label semua saham (juga yang tidak punya kartu) untuk arsip harian penutupan.py; skor tanpa berita
    os.makedirs(os.path.join(FOLDER, "hasil"), exist_ok=True)
    with open(os.path.join(FOLDER, "hasil", "skor_semua.json"), "w", encoding="utf-8") as f:
        json.dump({h["kode"]: {"t": h["tanggal"].isoformat(), "tk": h["label"], "s": h["total"]} for h in semua}, f)

    try:
        import skor_baru
        nb = skor_baru.tulis_label(skor_baru.hitung())["l"]
    except Exception as ex:
        print(f"Skor baru gagal: {ex}"); nb = {}
    for h in semua:
        h["nb"] = nb.get(h["kode"])

    kandidat = [h for h in semua if h["skor"] >= 2 and (h["f_skor"] or -9) >= 2
                and h["nilai20"] >= min_nilai and "Pemantauan" not in (h["papan"] or "")]
    kandidat.sort(key=lambda h: (h["total"], h["terulang"], h["peluang"] or 0), reverse=True)
    kandidat = kandidat[:a.top]

    os.makedirs(os.path.join(FOLDER, "hasil"), exist_ok=True)
    berkas = os.path.join(FOLDER, "hasil", f"laporan_{date.today().isoformat()}_{a.tahun}th.html")
    berkas_pantau = os.path.join(FOLDER, "pantauan.txt")
    kode_pantau = []
    if os.path.exists(berkas_pantau):
        with open(berkas_pantau, encoding="utf-8") as f:
            kode_pantau = [k.upper() for baris in f for k in
                           baris.split("#")[0].replace(",", " ").split()]
    pantau = [h for k in kode_pantau for h in semua if h["kode"] == k]

    # berita: hanya untuk kandidat + pantauan (puluhan permintaan, bukan ratusan)
    print(f"Mengambil berita {len(kandidat) + len(pantau)} saham ...", flush=True)
    for h in {id(x): x for x in kandidat + pantau}.values():
        try:
            h["berita"] = B.berita_saham(h["kode"], h["nama"])
            h["b_skor"], h["b_alasan"] = B.nilai_berita(h["berita"])
        except Exception as ex:
            h["b_alasan"] = [f"Berita gagal diambil ({str(ex)[:40]})"]
        h["total"] += h["b_skor"]
    kandidat.sort(key=lambda h: (h["total"], h["terulang"], h["peluang"] or 0), reverse=True)
    try:
        makro, pasar = B.data_makro(), B.berita_pasar()
    except Exception:
        makro, pasar = [], []
    tulis_html(semua, kandidat, gagal, berkas, min_nilai, sektor_rs, ihsg_r3m, ihsg_r1m, pantau,
               makro, pasar)
    berkas_p = os.path.join(FOLDER, "hasil", f"panduan_{date.today().isoformat()}.html")
    try:
        hitung, fase = P.tulis_panduan(semua, min_nilai, kode_pantau, berkas_p, os.path.basename(berkas))
        print(f"Panduan: {berkas_p}\n  fase IHSG:{fase['fase']} ({fase['dd']:.0f}% dari puncak); "
              + ", ".join(f"{g} {n}" for g, n in hitung.items()))
    except Exception as ex:
        print(f"Panduan gagal dibuat: {ex}")

    # skenario arah harga: saham pantauan + 8 kandidat teratas, lalu rapor ketepatan
    daftar = []
    try:
        import skenario as SK
        for h in list({h["kode"]: h for h in pantau + kandidat[:8]}.values()):
            b_penuh = S.hitung_indikator(ambil_dengan_cache(h["kode"], a.tahun))
            daftar.append((h, b_penuh, SK.buat_skenario(h, b_penuh)))
        rw = SK.simpan_dan_nilai({h["kode"]: sk for h, _, sk in daftar},
                                 lambda k: ambil_dengan_cache(k, a.tahun))
        uji = SK.uji_mundur([(h["kode"], b) for h, b, _ in daftar[:6]], tiap=60)
        berkas_s = os.path.join(FOLDER, "hasil", f"skenario_{date.today().isoformat()}.html")
        SK.tulis_halaman(daftar, SK.rapor(rw), uji, berkas_s)
        print(f"Skenario: {berkas_s}")
        for h, _, sk in daftar:
            p = {x["nama"]: x["p"] for x in sk["skenario"]}
            print(f"  {h['kode']:5} {sk['arah']:22} naik {p['Naik']:.0f}% ke {sk['naik_t']:,.0f} / "
                  f"datar {p['Mendatar']:.0f}% / turun {p['Turun']:.0f}% ke {sk['turun_t']:,.0f} · {sk['akm']['label']}")
        if uji["selesai"]:
            print(f"  uji mundur: {uji['selesai']} skenario, skenario terbesar tepat {uji['tepat']:.0f}%, "
                  f"Brier {uji['brier']:.2f}")
    except Exception as ex:
        import traceback
        traceback.print_exc()
        print(f"Skenario gagal dibuat: {ex}")

    # ringkasan emiten: kartu sorotan per saham (pantauan + 8 kandidat teratas)
    try:
        import ringkasan as RK
        daftar_r = list({h["kode"]: h for h in pantau + kandidat[:8]}.values())
        berkas_r = os.path.join(FOLDER, "hasil", f"ringkasan_{date.today().isoformat()}.html")
        RK.tulis_halaman(daftar_r, semua, kel_rs, ihsg_r3m,
                         {h["kode"]: sk for h, _, sk in daftar}, berkas_r)
        print(f"Ringkasan: {berkas_r}")
        if not a.tanpa_semua:
            tambah = {k.strip().upper() for k in a.kode.replace(" ", ",").split(",") if k.strip()}
            target = list({h["kode"]: h for h in daftar_r + [h for h in semua if h["nilai20"] >= KARTU_MIN_NILAI
                           or h["kode"] in tambah]}.values())
            sk_map = {h["kode"]: sk for h, _, sk in daftar}
            for h in target:
                if h["kode"] not in sk_map:
                    try:
                        sk_map[h["kode"]] = SK.buat_skenario(
                            h, S.hitung_indikator(ambil_dengan_cache(h["kode"], a.tahun)))
                    except Exception:
                        pass
            n = RK.tulis_semua(target, semua, kel_rs, ihsg_r3m, sk_map,
                               os.path.join(FOLDER, "hasil", "emiten"), a.paralel,
                               sorot={h["kode"] for h in daftar_r})
            print(f"Ringkasan per saham: {n} halaman di hasil/emiten/index.html")
    except Exception as ex:
        import traceback
        traceback.print_exc()
        print(f"Ringkasan gagal dibuat: {ex}")
    try:
        import buat_beranda
        buat_beranda.main()
    except Exception as ex:
        print(f"Beranda gagal: {ex}")
    print(f"\nSelesai: {len(semua)} saham dianalisa, {len(gagal)} dilewati, "
          f"{len(kandidat)} kandidat.\nLaporan: {berkas}")
    for h in kandidat[:10]:
        print(f"  {h['kode']:5} {h['harga']:>8,.0f}  total {h['total']:+d} (tekn {h['skor']:+d}, "
              f"fund {h['f_skor']:+d}, siklus {h['c_skor']:+d}, sektor {h['k_skor']:+d})  "
              f"{h['karakter']:13} {h['nama'][:26]}")


if __name__ == "__main__":
    main()
