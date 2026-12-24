"""
Dividen per saham: riwayat 15+ tahun, KPI pendorong dividen (laba, EPS, payout, kas operasi),
perkiraan dividen 12 bulan ke depan (dua cara: "naif" = sama dengan 12 bulan terakhir,
"KPI" = laba per saham terbaru x payout biasanya), uji mundur kedua cara, dan halaman
peringkat dividen (hasil/dividen.html) dengan filter.

Ditempel ke kartu: kotak <!--DIVIDEN--> dan baris Sekilas <!--DIVIDEN_SK-->.
Jalankan sesudah suasana_saham.py. Data dividen: Yahoo (per saham, sudah disesuaikan
pemecahan saham). Dividen dikelompokkan per TAHUN DIBAYAR (tanggal cum/ex), jadi dividen
final atas laba tahun lalu dan dividen interim tahun ini bercampur dalam satu tahun.
Alat belajar, bukan nasihat investasi.
"""
import bisect
import csv
import glob
import json
import math
import os
import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import fundamental as F
import ringkasan as RK
import takut_serakah as T
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")


# ------------------------------------------------------------------ data
def ambil_div(cache, kode):
    p = os.path.join(cache, f"{kode}_div.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    d = F._ambil_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{kode}.JK"
                      "?range=20y&interval=3mo&events=div")
    ev = ((d["chart"]["result"] or [{}])[0].get("events") or {}).get("dividends") or {}
    out = sorted((date.fromtimestamp(x["date"]).isoformat(), x["amount"]) for x in ev.values() if x.get("amount"))
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f)
    return out


def eps_tahunan(cache, kode):
    """{tahun: (laba Rp, EPS Rp, kas operasi per saham)} dari laporan tahunan Yahoo (±4 tahun)."""
    p = os.path.join(cache, f"{kode}_fund.json")
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        fd = json.load(f)
    try:
        k = F.kurs(fd.get("mu", "IDR"))
    except Exception:
        return {}
    out, saham_akhir = {}, None
    for th in sorted(fd["lap"]):
        x = fd["lap"][th]
        s = x.get("OrdinarySharesNumber") or saham_akhir
        saham_akhir = s
        if x.get("NetIncome") is None or not s:
            continue
        ocf = x.get("OperatingCashFlow")
        out[int(th)] = (x["NetIncome"] * k, x["NetIncome"] * k / s, ocf * k / s if ocf is not None else None)
    return out, (fd.get("mu", "IDR"), k)


def eps_4kuartal(kode, kurs_):
    """Laba 4 kuartal berturut-turut terakhir per saham (None bila ada kuartal bolong)."""
    p = os.path.join(FOLDER, "arsip_kuartal", f"{kode}.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        a = json.load(f)
    ni = RK.kuartal_bersih(sorted((a.get("NetIncomeCommonStockholders") or {}).items()))
    sh = sorted((a.get("OrdinarySharesNumber") or {}).items())
    if len(ni) < 4 or not sh:
        return None
    t = [date.fromisoformat(d) for d, _ in ni[-4:]]
    if not 250 <= (t[-1] - t[0]).days <= 300:         # harus 4 kuartal berurutan
        return None
    return sum(v for _, v in ni[-4:]) / sh[-1][1], t[-1]     # arsip sudah dalam rupiah


# ------------------------------------------------------------------ hitung
def analisa(kode, b, div, eps, kurs_, bank=False):
    hari_ini = b[-1]["t"]
    th_kini = hari_ini.year
    lengkap = th_kini if hari_ini.month == 12 else th_kini - 1    # Desember dianggap hampir lengkap
    th_awal = b[0]["t"].year + (0 if b[0]["t"].month == 1 else 1)
    harga_th = {}
    for x in b:
        harga_th.setdefault(x["t"].year, []).append(x["c"])
    dps = {y: 0.0 for y in range(th_awal, th_kini + 1)}
    for d, v in div:
        y = int(d[:4])
        if y in dps:
            dps[y] += v
    harga = b[-1]["c"]
    batas = (hari_ini - timedelta(days=365)).isoformat()
    d12 = sum(v for d, v in div if d > batas)
    thn = [y for y in range(th_awal, lengkap + 1)]
    th10 = thn[-10:]
    th5 = thn[-5:]
    yld = {y: 100 * dps[y] / statistics.mean(harga_th[y]) for y in dps if harga_th.get(y)}
    bayar10 = sum(1 for y in th10 if dps[y] > 0)
    rata5 = statistics.mean(yld[y] for y in th5) if th5 and all(y in yld for y in th5) else None
    tumbuh5 = None
    if len(thn) >= 6 and dps[thn[-6]] > 0 and dps[thn[-1]] > 0:
        tumbuh5 = 100 * ((dps[thn[-1]] / dps[thn[-6]]) ** (1 / 5) - 1)
    # payout: dividen dibayar tahun Y+1 / EPS tahun Y
    payout = {y: dps[y + 1] / eps[y][1] for y in eps if y + 1 in dps and y + 1 <= lengkap and eps[y][1] > 0}
    e4 = eps_4kuartal(kode, kurs_)
    eps_kini = e4[0] if e4 else (eps[max(eps)][1] if eps else None)
    sumber_eps = (f"laba 4 kuartal s.d. {RK_tgl(e4[1])}" if e4 else
                  (f"laba tahun {max(eps)}" if eps else None))
    pkpi = rentang = None
    po = [min(max(v, 0), 1.5) for v in payout.values()]
    if eps_kini is not None and po:
        pm = statistics.median(po)
        pkpi = max(eps_kini, 0) * pm
        rentang = (max(eps_kini, 0) * min(po), max(eps_kini, 0) * max(po))
    tanda = []
    if payout and list(payout.values())[-1] > 1:
        tanda.append(f"Payout terakhir {100 * list(payout.values())[-1]:.0f}%: dividen melebihi laba, sulit dipertahankan")
    if eps_kini is not None and eps and eps_kini < 0.85 * eps[max(eps)][1] and eps[max(eps)][1] > 0:
        tanda.append(f"Laba per saham terbaru turun {100 * (1 - eps_kini / eps[max(eps)][1]):.0f}% dari tahun {max(eps)}")
    if eps_kini is not None and eps_kini <= 0:
        tanda.append("Laba terbaru rugi: dividen berisiko dipotong")
    th_ocf = max(eps) if eps and not bank else None
    if th_ocf and eps[th_ocf][2] is not None and th_ocf + 1 in dps and dps.get(th_ocf + 1, 0) > max(eps[th_ocf][2], 0):
        tanda.append(f"Kas operasi {th_ocf} lebih kecil dari dividen yang dibayar")
    potong = [y for y in thn[-10:] if y - 1 in dps and dps[y - 1] > 0 and dps[y] < 0.8 * dps[y - 1]]
    return {"kode": kode, "harga": harga, "dps": dps, "yld": yld, "d12": d12, "y12": 100 * d12 / harga if harga else None,
            "lengkap": lengkap, "th10": th10, "bayar10": bayar10, "rata5": rata5, "tumbuh5": tumbuh5,
            "payout": payout, "eps": eps, "eps_kini": eps_kini, "sumber_eps": sumber_eps, "pkpi": pkpi,
            "rentang": rentang, "ypkpi": 100 * pkpi / harga if pkpi is not None and harga else None,
            "tanda": tanda, "bank": bank, "potong": potong, "div": div}


def RK_tgl(d):
    return d.strftime("%d-%m-%Y")


# ------------------------------------------------------------------ uji mundur
def uji(data, cache):
    # 1. kebiasaan: dividen tahun Y dibanding Y-1 (semua saham, 15 tahun)
    naik = sama = potong = henti = n1 = 0
    for a in data.values():
        if not a["dps"]:          # saham baru: belum ada dividen setahun penuh
            continue
        for y in range(min(a["dps"]) + 1, a["lengkap"] + 1):
            p0, p1 = a["dps"].get(y - 1, 0), a["dps"].get(y, 0)
            if p0 <= 0:
                continue
            n1 += 1
            if p1 == 0:
                henti += 1
            elif p1 < 0.8 * p0:
                potong += 1
            elif p1 > 1.05 * p0:
                naik += 1
            else:
                sama += 1
    # 2. naif vs KPI: target tahun T, butuh EPS T-1 dan T-2
    err_n, err_k, arah = [], [], []
    laba_turun = laba_naik = [0, 0]
    lt, ln = [0, 0], [0, 0]
    for a in data.values():
        e = a["eps"]
        for T_ in range(min(e or [0]) + 2, a["lengkap"] + 1):
            if T_ - 1 not in e or T_ - 2 not in e:
                continue
            akt, d1, e1, e2 = a["dps"].get(T_, 0), a["dps"].get(T_ - 1, 0), e[T_ - 1][1], e[T_ - 2][1]
            if d1 <= 0 or e2 <= 0:
                continue
            pn = d1
            pk = max(e1, 0) * d1 / e2
            if akt > 0 and pk > 0:
                err_n.append(abs(math.log(pn / akt)))
                err_k.append(abs(math.log(pk / akt)))
            g = e1 / e2 - 1
            if g < -0.1:
                lt[0] += 1
                lt[1] += akt < 0.9 * d1
            elif g > 0.1:
                ln[0] += 1
                ln[1] += akt < 0.9 * d1
    # 3. hasil total 12 bulan (harga + dividen) menurut yield 12 bulan saat itu
    tgl = [t for t, _ in T.ihsg(cache)]
    tgl = set(tgl[::21])
    KEL = [("tanpa dividen", 0, 0.0001), ("di bawah 2%", 0.0001, 2), ("2–4%", 2, 4), ("4–6%", 4, 6), ("6–10%", 6, 10),
           ("10% ke atas", 10, 1e9)]
    kej = []
    for a in data.values():
        b = a["b"]
        dd = [date.fromisoformat(d) for d, _ in a["div"]]
        vv = [v for _, v in a["div"]]
        for i in range(250, len(b) - 250):
            if b[i]["t"] not in tgl or b[i]["c"] <= 0:
                continue
            t0 = b[i]["t"]
            k0 = bisect.bisect_right(dd, t0 - timedelta(days=365))
            k1 = bisect.bisect_right(dd, t0)
            k2 = bisect.bisect_right(dd, b[i + 250]["t"])
            y = 100 * sum(vv[k0:k1]) / b[i]["c"]
            tot = (b[i + 250]["c"] + sum(vv[k1:k2])) / b[i]["c"] - 1
            mae = min(x["l"] for x in b[i + 1:i + 251]) / b[i]["c"] - 1
            kej.append((t0, y, tot, mae))
    med = {}
    for t0, _, tot, _ in kej:
        med.setdefault(t0, []).append(tot)
    med = {t: statistics.median(v) for t, v in med.items()}
    kel = []
    for nm, lo, hi in KEL:
        xs = [(tot - med[t0], tot, mae) for t0, y, tot, mae in kej if lo <= y < hi]
        if len(xs) < 30:
            continue
        m = sorted(x[2] for x in xs)
        kel.append({"nm": nm, "n": len(xs), "lebih": statistics.median(x[0] for x in xs),
                    "tot": statistics.median(x[1] for x in xs), "naik": sum(1 for x in xs if x[1] > 0) / len(xs),
                    "buruk": m[len(m) // 10]})
    return {"n1": n1, "naik": naik, "sama": sama, "potong": potong, "henti": henti,
            "err_n": statistics.median(err_n) if err_n else None, "err_k": statistics.median(err_k) if err_k else None,
            "n2": len(err_n), "lebih_dekat": sum(1 for a, b_ in zip(err_k, err_n) if a < b_) / len(err_n) if err_n else None,
            "lt": lt, "ln": ln, "kel": kel, "n3": len(kej)}


# ------------------------------------------------------------------ tampilan
def rp(v):
    if v is None:
        return "–"
    return (f"{v:,.0f}" if v >= 100 else f"{v:,.1f}" if v >= 10 else f"{v:,.2f}").replace(",", "#").replace(".", ",").replace("#", ".")


def pr(v, d=1):
    return "–" if v is None else f"{v:.{d}f}%".replace(".", ",")


def uji_teks(u):
    s = []
    if u["n1"]:
        s.append(f"Dari {u['n1']} tahun saham yang membayar dividen tahun sebelumnya: naik {100 * u['naik'] / u['n1']:.0f}%, "
                 f"kira-kira sama {100 * u['sama'] / u['n1']:.0f}%, dipotong lebih dari 20% {100 * u['potong'] / u['n1']:.0f}%, "
                 f"berhenti {100 * u['henti'] / u['n1']:.0f}%.")
    if u["err_n"] is not None:
        s.append(f"Perkiraan setahun ke depan ({u['n2']} kejadian): cara naif meleset median {100 * (math.exp(u['err_n']) - 1):.0f}%, "
                 f"cara KPI (ikut perubahan laba) {100 * (math.exp(u['err_k']) - 1):.0f}%; KPI lebih dekat di "
                 f"{100 * u['lebih_dekat']:.0f}% kejadian.")
    lt, ln = u["lt"], u["ln"]
    if lt[0] and ln[0]:
        s.append(f"Bila laba turun lebih dari 10%, dividen tahun berikutnya turun di {100 * lt[1] / lt[0]:.0f}% kejadian "
                 f"(n={lt[0]}); bila laba naik lebih dari 10%, hanya {100 * ln[1] / ln[0]:.0f}% (n={ln[0]}).")
    return s


def kotak(a, u):
    if not a["div"] and not a["eps"]:
        return ("<div class='kotak'><h4>Dividen</h4><p>Belum ada catatan dividen di Yahoo untuk saham ini.</p></div>",
                "<li>Dividen: belum ada catatan</li>")
    th = sorted(y for y in a["dps"] if y >= a["lengkap"] - 9)
    mx = max([a["dps"][y] for y in th] + [1e-9])
    W, H = 900, 170
    bw = (W - 40) / max(len(th), 1)
    bar = [f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" font-family="system-ui" font-size="12">']
    for i, y in enumerate(th):
        v = a["dps"][y]
        h_ = 110 * v / mx
        x = 20 + i * bw
        warna = "#58a6ff" if y <= a["lengkap"] else "#8b949e"
        if y in a["potong"]:
            warna = "#f85149"
        bar.append(f'<rect x="{x + 6:.1f}" y="{130 - h_:.1f}" width="{bw - 12:.1f}" height="{h_:.1f}" fill="{warna}" rx="3"/>'
                   f'<text x="{x + bw / 2:.1f}" y="{124 - h_:.1f}" fill="#e6edf3" text-anchor="middle">{rp(v) if v else "0"}</text>'
                   f'<text x="{x + bw / 2:.1f}" y="148" fill="#8b949e" text-anchor="middle">{y}{"*" if y > a["lengkap"] else ""}</text>'
                   f'<text x="{x + bw / 2:.1f}" y="164" fill="#8b949e" text-anchor="middle">{pr(a["yld"].get(y))}</text>')
    bar.append("</svg>")
    # tabel KPI informatif
    baris = ""
    for y in sorted(a["eps"]):
        laba, eps, ocf = a["eps"][y]
        po = a["payout"].get(y)
        d_ = a["dps"].get(y + 1)
        baris += (f"<tr><td class='kiri'>{y}</td><td>{RK.rp_t(laba)}</td>"
                  f"<td>{rp(eps)}</td><td>{'–' if a['bank'] else rp(ocf)}</td><td>{rp(d_) if d_ is not None and y + 1 <= a['lengkap'] else '–'}</td>"
                  f"<td>{pr(100 * po, 0) if po is not None else '–'}</td></tr>")
    if a["eps_kini"] is not None:
        baris += (f"<tr><td class='kiri'>Terbaru<div class='kecil2'>{a['sumber_eps']}</div></td><td>–</td>"
                  f"<td><b>{rp(a['eps_kini'])}</b></td><td>–</td><td>perkiraan →</td><td>–</td></tr>")
    tab_kpi = ("<div class='gulir'><table class='kpi'><tr><th class='kiri'>Tahun laba</th><th>Laba bersih</th><th>Laba/saham</th>"
               "<th>Kas operasi/saham</th><th>Dividen dibayar tahun berikutnya</th><th>Payout</th></tr>" + baris + "</table></div>"
               ) if a["eps"] else "<p class='redup'>Laporan laba tahunan tidak tersedia, jadi perkiraan KPI tidak bisa dibuat.</p>"
    # perkiraan
    pk = ""
    if a["pkpi"] is not None:
        arah = a["pkpi"] / a["d12"] - 1 if a["d12"] else None
        ket = ("" if arah is None else
               " (KPI memberi tanda <b>naik</b>)" if arah > 0.1 else
               " (KPI memberi tanda <b>turun</b>)" if arah < -0.1 else " (kira-kira sama)")
        pk = (f"<tr><td class='kiri'>Cara KPI: laba per saham terbaru × payout biasanya</td><td><b>Rp{rp(a['pkpi'])}</b>"
              f"<div class='kecil2'>Rp{rp(a['rentang'][0])}–Rp{rp(a['rentang'][1])}</div></td><td><b>{pr(a['ypkpi'])}</b>{ket}</td></tr>")
    tab_p = ("<div class='gulir'><table class='kpi'><tr><th class='kiri'>Perkiraan dividen 12 bulan ke depan</th><th>Per saham</th>"
             f"<th>Dari harga Rp{rp(a['harga'])}</th></tr><tr><td class='kiri'>Cara naif: sama dengan 12 bulan terakhir</td>"
             f"<td>Rp{rp(a['d12'])}</td><td>{pr(a['y12'])}</td></tr>{pk}</table></div>")
    ringkas = (f"Membayar dividen {a['bayar10']} dari {len(a['th10'])} tahun terakhir"
               + (f", rata-rata {pr(a['rata5'])} per tahun (5 tahun)" if a["rata5"] is not None else "")
               + (f", dividen per saham tumbuh {pr(a['tumbuh5'])}/tahun" if a["tumbuh5"] is not None else "")
               + (f"; dipotong lebih dari 20% pada {', '.join(map(str, a['potong']))}" if a["potong"] else "") + ".")
    tnd = "".join(f"<li>{t}</li>" for t in a["tanda"])
    box = f"""<div class="kotak"><h4>Dividen: riwayat, KPI pendorong, dan perkiraan</h4>
<p><b>{pr(a['y12'])}</b> dari harga dalam 12 bulan terakhir (Rp{rp(a['d12'])} per saham). {ringkas}</p>
{bar[0]}{''.join(bar[1:])}
<p class="redup">Dividen per saham per tahun dibayar (biru; merah = dipotong lebih dari 20%; * = tahun berjalan), di bawahnya persen dari harga rata-rata tahun itu.</p>
<h4>KPI yang menentukan dividen</h4>{tab_kpi}
{'<ul class="akar">' + tnd + '</ul>' if tnd else ''}
<h4>Perkiraan vs kebiasaan</h4>{tab_p}
<details><summary class="redup">Seberapa bisa dipercaya perkiraan ini (uji mundur semua saham)</summary><ul class="akar">{''.join(f'<li>{t}</li>' for t in uji_teks(u))}</ul></details>
{'<p class="redup">Bank: kas operasi tidak ditampilkan (arus kas bank didominasi kredit dan simpanan nasabah, jadi tidak mencerminkan kemampuan bayar dividen).</p>' if a['bank'] else ''}
<p class="redup">Payout = dividen dibayar tahun berikutnya ÷ laba per saham tahun itu (dividen final + interim bercampur per tahun bayar).
Data Yahoo bisa kurang atau terlambat; cocokkan dengan pengumuman resmi emiten. Bukan nasihat investasi.</p></div>"""
    sk = f"<li>Dividen 12 bulan: <b>{pr(a['y12'])}</b>" + (f", perkiraan KPI {pr(a['ypkpi'])}" if a["ypkpi"] is not None else "") + \
         f" · bayar {a['bayar10']}/{len(a['th10'])} tahun</li>"
    return box, sk


def halaman_peringkat(data, u, nama, tgl):
    rows = []
    for a in data.values():
        rows.append({"k": a["kode"], "n": nama.get(a["kode"], ""), "y": r1(a["y12"]), "yp": r1(a["ypkpi"]), "r5": r1(a["rata5"]),
                     "b": a["bayar10"], "bt": len(a["th10"]), "g": r1(a["tumbuh5"]),
                     "po": r1(100 * list(a["payout"].values())[-1]) if a["payout"] else None,
                     "w": len(a["tanda"]), "wt": "; ".join(a["tanda"]), "h": a["harga"]})
    kel = "".join(f"<tr><td class='kiri'>{k['nm']}</td><td>{k['n']}</td><td>{RK.pct(100 * k['tot'])}</td><td>{100 * k['naik']:.0f}%</td>"
                  f"<td>{RK.pct(100 * k['lebih'])}</td><td>{RK.pct(100 * k['buruk'])}</td></tr>" for k in u["kel"])
    isi = f"""<nav><a href="index.html">&#8592; beranda</a> · <a href="emiten/index.html">semua saham</a></nav>
<h1>Peringkat dividen</h1><p class="redup">Data {tgl}. Klik judul kolom untuk mengurutkan; klik kode untuk kartu saham.</p>
<div class="kotak"><div class="saring">
<label>Dividen 12 bln min %<input id="fy" type="number" step="any" inputmode="decimal"></label>
<label>Perkiraan KPI min %<input id="fyp" type="number" step="any" inputmode="decimal"></label>
<label>Rata-rata 5 th min %<input id="fr" type="number" step="any" inputmode="decimal"></label>
<label>Bayar min (dari 10 th)<input id="fb" type="number" step="1" inputmode="numeric"></label>
<label><input id="fw" type="checkbox"> sembunyikan yang ada tanda bahaya</label>
<button id="c1" type="button">Paling tinggi 12 bln</button><button id="c2" type="button">Tinggi + konsisten</button>
<button id="c3" type="button">Perkiraan KPI tertinggi</button><button id="c0" type="button">Hapus filter</button></div>
<p id="jml" class="redup"></p><div class="gulir"><table class="kpi" id="tb"><thead><tr>
<th data-k="k" class="kiri">Kode</th><th data-k="y">Dividen 12 bln</th><th data-k="yp">Perkiraan KPI</th><th data-k="r5">Rata-rata 5 th</th>
<th data-k="b">Tahun bayar</th><th data-k="g">Tumbuh DPS 5 th</th><th data-k="po">Payout terakhir</th><th data-k="w">Tanda</th></tr></thead><tbody></tbody></table></div></div>
<div class="kotak"><h4>Uji mundur: apakah dividen tinggi menguntungkan?</h4>
<p>Tiap ±1 bulan 15 tahun terakhir, saham dikelompokkan menurut dividen 12 bulan terakhirnya (persen dari harga saat itu), lalu dilihat
hasil 12 bulan berikutnya: kenaikan harga + dividen yang diterima ({u['n3']} kejadian).</p>
<div class="gulir"><table class="kpi"><tr><th class="kiri">Dividen 12 bln saat itu</th><th>n</th><th>Hasil total 12 bln (median)</th>
<th>Untung</th><th>vs saham biasa</th><th>10% terburuk (turun terdalam)</th></tr>{kel}</table></div>
<ul class="akar">{''.join(f'<li>{t}</li>' for t in uji_teks(u))}</ul>
<p class="redup">Saham yang sudah delisting tidak ikut (hasil sedikit terlalu bagus). Dividen tinggi kadang tanda harga sudah jatuh
(laba turun), jadi lihat kolom Tanda dan KPI di kartu. Alat belajar, bukan nasihat investasi.</p></div>
<script>
var D={json.dumps(rows)};var urut={{k:'y',a:-1}};function $(i){{return document.getElementById(i)}}
function f(v,s){{return v===null||v===undefined?'–':(v.toFixed(1).replace('.',',')+(s||''))}}
function gambar(){{var fy=parseFloat($('fy').value),fyp=parseFloat($('fyp').value),fr=parseFloat($('fr').value),fb=parseInt($('fb').value),fw=$('fw').checked;
 var xs=D.filter(function(r){{return !(fy>=0&&!(r.y>=fy))&&!(fyp>=0&&!(r.yp>=fyp))&&!(fr>=0&&!(r.r5>=fr))&&!(fb>=0&&!(r.b>=fb))&&!(fw&&r.w)}});
 var k=urut.k;xs.sort(function(a,b){{var x=a[k],y=b[k];if(x===null||x===undefined)return 1;if(y===null||y===undefined)return -1;return (typeof x==='string'?x.localeCompare(y):x-y)*urut.a}});
 $('jml').textContent=xs.length+' dari '+D.length+' saham';
 $('tb').tBodies[0].innerHTML=xs.map(function(r){{return '<tr><td class="kiri"><a href="emiten/'+r.k+'.html"><b>'+r.k+'</b></a><div class="kecil2">'+r.n+'</div></td><td><b>'+f(r.y,'%')+'</b></td><td>'+f(r.yp,'%')+'</td><td>'+f(r.r5,'%')+'</td><td>'+r.b+'/'+r.bt+'</td><td>'+f(r.g,'%')+'</td><td>'+f(r.po,'%')+'</td><td title="'+r.wt.replace(/"/g,'')+'">'+(r.w?'<span style="color:#f85149">⚠ '+r.wt+'</span>':'')+'</td></tr>'}}).join('');
 [].forEach.call(document.querySelectorAll('#tb th'),function(th){{th.textContent=th.textContent.replace(/ [▲▼]$/,'')+(th.dataset.k===k?(urut.a>0?' ▲':' ▼'):'')}})}}
[].forEach.call(document.querySelectorAll('#tb th'),function(th){{th.style.cursor='pointer';th.onclick=function(){{var k=th.dataset.k;if(urut.k===k)urut.a=-urut.a;else{{urut.k=k;urut.a=k==='k'||k==='w'?1:-1}}gambar()}}}});
['fy','fyp','fr','fb','fw'].forEach(function(i){{$(i).oninput=gambar;$(i).onchange=gambar}});
function kosong(){{['fy','fyp','fr','fb'].forEach(function(i){{$(i).value=''}});$('fw').checked=false}}
$('c0').onclick=function(){{kosong();urut={{k:'y',a:-1}};gambar()}};
$('c1').onclick=function(){{kosong();urut={{k:'y',a:-1}};gambar()}};
$('c2').onclick=function(){{kosong();$('fr').value=4;$('fb').value=8;$('fw').checked=true;urut={{k:'r5',a:-1}};gambar()}};
$('c3').onclick=function(){{kosong();$('fw').checked=true;urut={{k:'yp',a:-1}};gambar()}};
gambar();
</script>"""
    with open(os.path.join(HASIL, "dividen.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Peringkat dividen", isi))


def r1(v):
    return None if v is None else round(v, 1)


def main():
    cache = U.folder_cache()
    kode = [os.path.basename(p)[:-5] for p in glob.glob(os.path.join(HASIL, "emiten", "*.html"))
            if not p.endswith("index.html")]
    import sektor as SE
    nama, profil = {}, {}
    with open(os.path.join(FOLDER, "daftar_emiten.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            nama[r["kode"]] = r["nama"]
            profil[r["kode"]] = SE.profil_untuk(r["kode"], r["nama"], r["sektor"])

    def satu(k):
        try:
            b = U.muat(cache, k)
            div = ambil_div(cache, k)
            e = eps_tahunan(cache, k)
            eps, (_, kurs_) = e if e else ({}, ("IDR", 1.0))
            a = analisa(k, b, div, eps, kurs_, profil.get(k) == "bank")
            a["b"] = b
            return k, a
        except Exception as ex:
            print(f"  {k}: dividen gagal ({ex})")
            return k, None

    with ThreadPoolExecutor(6) as ex:
        data = {k: a for k, a in ex.map(satu, kode) if a}
    u = uji(data, cache)
    n = 0
    for k, a in data.items():
        p = os.path.join(HASIL, "emiten", f"{k}.html")
        with open(p, encoding="utf-8") as f:
            s = f.read()
        if "<!--DIVIDEN-->" not in s:
            continue
        box, sk = kotak(a, u)
        s = s.replace("<!--DIVIDEN-->", box).replace("<!--DIVIDEN_SK-->", sk)
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
        n += 1
    tgl = max(a["b"][-1]["t"] for a in data.values()).strftime("%d-%m-%Y")
    halaman_peringkat(data, u, nama, tgl)
    print(f"Dividen: {len(data)} saham, ditempel ke {n} kartu; hasil/dividen.html.")
    for t in uji_teks(u):
        print("  " + t)
    for k in u["kel"]:
        print(f"  dividen {k['nm']:14} n={k['n']:5} total 12 bln {100 * k['tot']:+5.1f}% vs biasa {100 * k['lebih']:+5.1f}% "
              f"untung {100 * k['naik']:.0f}% buruk10 {100 * k['buruk']:+.0f}%")


if __name__ == "__main__":
    main()
