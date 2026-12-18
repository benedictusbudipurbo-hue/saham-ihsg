"""
Analisa volume + uji mundurnya (data BEI, saham di halaman emiten).

Tiga hal diuji, hasil dibandingkan dengan saham biasa (median semua saham) pada tanggal yang sama:
1. Jejak volume (skenario.jejak_akumulasi: OBV 60 hari, CMF 20 hari, hari bervolume besar):
   akumulasi vs netral vs distribusi -> kenaikan 3 bulan, peluang menang, risiko.
2. Tembusan: penutupan pertama di atas tertinggi 60 hari (atau di bawah terendah 60 hari),
   dikelompokkan menurut volume hari itu dibanding rata-rata 20 hari sebelumnya
   (< 1,2x biasa / 1,2-2x / >= 2x besar). Gagal = dalam 10 hari menutup kembali di balik level itu.
3. Lonjakan volume >= 3x di hari naik vs hari turun -> 1 dan 3 bulan sesudahnya.
Kotak "Volume" ditempel ke kartu lewat penanda <!--VOLUME-->, dan batang volume masuk grafik (puncak.py).
Alat belajar, bukan nasihat investasi.
"""
import glob
import os
import statistics

import puncak as P
import skenario as SK
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
H = 63
JENDELA = 60


def rata_v(b, i, n=20):
    xs = [x["v"] for x in b[max(0, i - n):i]]
    return statistics.mean(xs) if xs else 0


def kelompok_v(r):
    return "besar (≥ 2x)" if r >= 2 else "agak besar (1,2–2x)" if r >= 1.2 else "biasa (di bawah 1,2x)"


def kel_jejak(skor):
    return "akumulasi" if skor >= 1 else "distribusi" if skor <= -1 else "netral"


def tembusan(b, i):
    """+1 tembus atas, -1 tembus bawah, 0 tidak. Level = tertinggi/terendah 60 hari sebelumnya."""
    if i < JENDELA + 1:
        return 0, None
    seb = b[i - JENDELA:i]
    atas, bawah = max(x["h"] for x in seb), min(x["l"] for x in seb)
    if b[i]["c"] > atas and b[i - 1]["c"] <= atas:
        return 1, atas
    if b[i]["c"] < bawah and b[i - 1]["c"] >= bawah:
        return -1, bawah
    return 0, None


def kumpulkan(data):
    """Semua kejadian lampau + median maju 21/63 hari semua saham per tanggal."""
    med = {21: {}, 63: {}}
    for b in data.values():
        for i in range(len(b) - H):
            for n in (21, 63):
                med[n].setdefault(b[i]["t"], []).append(b[i + n]["c"] / b[i]["c"] - 1)
    med = {n: {t: statistics.median(v) for t, v in d.items()} for n, d in med.items()}
    jejak, tembus, lonjak = [], [], []
    for k, b in data.items():
        akhir_lonjak = -99
        for i in range(80, len(b) - H):
            c = b[i]["c"]
            if c <= 0:
                continue
            ses = b[i + 1:i + 1 + H]
            r63 = ses[-1]["c"] / c - 1
            base = {"kode": k, "t": b[i]["t"], "ret": r63, "lebih": r63 - med[63][b[i]["t"]],
                    "mae": min(x["l"] for x in ses) / c - 1}
            if i % 10 == 0:
                try:
                    jejak.append(dict(base, kel=kel_jejak(SK.jejak_akumulasi(b[:i + 1])["skor"])))
                except Exception:
                    pass
            v20 = rata_v(b, i)
            if v20 <= 0:
                continue
            rv = b[i]["v"] / v20
            arah, lvl = tembusan(b, i)
            if arah:
                gagal = any((x["c"] < lvl) if arah == 1 else (x["c"] > lvl) for x in ses[:10])
                tembus.append(dict(base, arah=arah, kel=kelompok_v(rv), gagal=gagal,
                                   lanjut=(r63 > 0) if arah == 1 else (r63 < 0)))
            if rv >= 3 and i - akhir_lonjak >= 20 and b[i - 1]["c"] > 0:
                akhir_lonjak = i
                r21 = b[i + 21]["c"] / c - 1
                lonjak.append(dict(base, naik=c > b[i - 1]["c"], lebih21=r21 - med[21][b[i]["t"]]))
    return jejak, tembus, lonjak


def ring(xs, kunci="lebih"):
    if not xs:
        return None
    m = sorted(x["mae"] for x in xs)
    return {"n": len(xs), "lebih": statistics.median(x[kunci] for x in xs),
            "menang": sum(1 for x in xs if x["ret"] > 0) / len(xs), "buruk": m[len(m) // 10]}


def pc(v):
    return P.pc(100 * v) if v is not None else "–"


def ringkasan_uji(jejak, tembus, lonjak):
    j = {k: ring([x for x in jejak if x["kel"] == k]) for k in ("akumulasi", "netral", "distribusi")}
    t = {}
    for a in (1, -1):
        for kel in ("biasa (di bawah 1,2x)", "agak besar (1,2–2x)", "besar (≥ 2x)"):
            xs = [x for x in tembus if x["arah"] == a and x["kel"] == kel]
            if xs:
                r = ring(xs)
                r["gagal"] = sum(x["gagal"] for x in xs) / len(xs)
                r["lanjut"] = sum(x["lanjut"] for x in xs) / len(xs)
                t[(a, kel)] = r
    lj = {}
    for naik in (True, False):
        xs = [x for x in lonjak if x["naik"] == naik]
        if xs:
            r = ring(xs)
            r["lebih21"] = statistics.median(x["lebih21"] for x in xs)
            lj[naik] = r
    return j, t, lj


def tabel_html(j, t, lj):
    rj = "".join(f"<tr><td>{k}</td><td>{v['n']}</td><td><b>{pc(v['lebih'])}</b></td><td>{pc(v['menang'])[1:]}</td>"
                 f"<td>{pc(v['buruk'])}</td></tr>" for k, v in j.items() if v)
    rt = "".join(f"<tr><td>{'tembus atas' if a == 1 else 'tembus bawah'}, volume {kel}</td><td>{v['n']}</td>"
                 f"<td>{pc(v['gagal'])[1:]}</td><td>{pc(v['lanjut'])[1:]}</td><td><b>{pc(v['lebih'])}</b></td></tr>"
                 for (a, kel), v in t.items())
    rl = "".join(f"<tr><td>volume ≥ 3x di hari {'naik' if k else 'turun'}</td><td>{v['n']}</td><td>{pc(v['lebih21'])}</td>"
                 f"<td><b>{pc(v['lebih'])}</b></td><td>{pc(v['buruk'])}</td></tr>" for k, v in lj.items())
    return (f'<h3>Jejak volume (akumulasi/distribusi), 3 bulan sesudahnya</h3><div class="gulir"><table class="kpi">'
            f'<tr><th>Jejak</th><th>n</th><th>Median vs saham biasa</th><th>Menang</th><th>Risk 10% terburuk</th></tr>{rj}</table></div>'
            f'<h3>Tembusan level 60 hari menurut volume</h3><div class="gulir"><table class="kpi">'
            f'<tr><th>Kejadian</th><th>n</th><th>Gagal (balik dalam 10 hari)</th><th>Berlanjut 3 bln</th><th>Median vs saham biasa</th></tr>{rt}</table></div>'
            f'<h3>Lonjakan volume</h3><div class="gulir"><table class="kpi"><tr><th>Kejadian</th><th>n</th><th>1 bln vs biasa</th>'
            f'<th>3 bln vs biasa</th><th>Risk 10% terburuk</th></tr>{rl}</table></div>')


def kesimpulan(j, t, lj):
    p = []
    a, d = j.get("akumulasi"), j.get("distribusi")
    if a and d:
        beda = a["lebih"] - d["lebih"]
        p.append(f"Jejak akumulasi vs distribusi: selisih median 3 bulan {pc(beda)} "
                 + ("(berguna)." if abs(beda) >= 0.03 else "(kecil: label jejak volume hampir tak berguna)."))
    tb, tk = t.get((1, "besar (≥ 2x)")), t.get((1, "biasa (di bawah 1,2x)"))
    if tb and tk:
        p.append(f"Tembus atas dengan volume besar lebih jarang gagal (balik ke bawah level dalam 10 hari: "
                 f"{pc(tb['gagal'])[1:]} vs {pc(tk['gagal'])[1:]} bila volume biasa), tetapi hasil 3 bulannya tidak lebih baik "
                 f"({pc(tb['lebih'])} vs {pc(tk['lebih'])} dibanding saham biasa). Jadi volume membantu memilah tembusan palsu "
                 f"jangka pendek, bukan memprediksi kenaikan berbulan-bulan. Lebih dari separuh tembusan di BEI gagal.")
    bb, bk = t.get((-1, "besar (≥ 2x)")), t.get((-1, "biasa (di bawah 1,2x)"))
    if bb and bk:
        p.append(f"Tembus bawah dengan volume besar: median 3 bulan {pc(bb['lebih'])} vs volume biasa {pc(bk['lebih'])}.")
    if lj.get(True) and lj.get(False):
        p.append(f"Lonjakan volume ≥ 3x: sesudah hari naik median 3 bulan {pc(lj[True]['lebih'])}, sesudah hari turun "
                 f"{pc(lj[False]['lebih'])} dibanding saham biasa.")
    return p


def blok(kode, b, uji_ring, kesim):
    j, t, lj = uji_ring
    i = len(b) - 1
    jk = SK.jejak_akumulasi(b)
    v20 = rata_v(b, i) or 1
    rv = b[-1]["v"] / v20
    naik20 = sum(x["v"] for p, x in zip(b[-21:-1], b[-20:]) if x["c"] > p["c"])
    turun20 = sum(x["v"] for p, x in zip(b[-21:-1], b[-20:]) if x["c"] < p["c"])
    li = [f"Volume hari terakhir <b>{rv:.1f}x</b> rata-rata 20 hari".replace(".", ","),
          f"20 hari terakhir: volume di hari naik {naik20 / (naik20 + turun20 or 1) * 100:.0f}%, di hari turun "
          f"{turun20 / (naik20 + turun20 or 1) * 100:.0f}%",
          f"Jejak volume: <b>{jk['label']}</b> — " + "; ".join(jk["alasan"][:2])]
    r = j.get(kel_jejak(jk["skor"]))
    if r:
        li.append(f"Dulu, saham dengan jejak {kel_jejak(jk['skor'])}: 3 bulan kemudian {pc(r['lebih'])} dibanding saham biasa, "
                  f"1 dari 10 turun {pc(r['buruk'])} atau lebih")
    for k in range(len(b) - 1, max(len(b) - 21, JENDELA + 1), -1):
        a, lvl = tembusan(b, k)
        if a:
            kel = kelompok_v(b[k]["v"] / (rata_v(b, k) or 1))
            rr = t.get((a, kel))
            s = (f"Tembus {'atas' if a == 1 else 'bawah'} level 60 hari Rp{P.rp(lvl)} pada {b[k]['t']:%d-%m-%Y} "
                 f"dengan volume {kel}")
            if rr:
                s += (f"; dulu tembusan seperti ini gagal (balik dalam 10 hari) {pc(rr['gagal'])[1:]}, "
                      f"3 bulan kemudian {pc(rr['lebih'])} dibanding saham biasa")
            li.append(s)
            break
    else:
        li.append("Tidak ada tembusan level 60 hari dalam 20 hari terakhir")
    return (f'<div class="kotak"><h4>Volume: apa yang terjadi dan seberapa berarti</h4><ul class="akar">'
            + "".join(f"<li>{x}</li>" for x in li) + "</ul>"
            + (f'<p class="redup">Uji mundur volume (semua saham): ' + " ".join(kesim) + ' Detail di halaman uji mundur.</p>' if kesim else "")
            + "</div>")


def main():
    cache = U.folder_cache()
    kode_list = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(FOLDER, "hasil", "emiten", "*.html"))
                       if not p.endswith("index.html"))
    data = {}
    for k in kode_list:
        try:
            data[k] = U.muat(cache, k)
        except Exception:
            pass
    jejak, tembus, lonjak = kumpulkan(data)
    hasil = ringkasan_uji(jejak, tembus, lonjak)
    kesim = kesimpulan(*hasil)
    n = 0
    for k, b in data.items():
        p = os.path.join(FOLDER, "hasil", "emiten", f"{k}.html")
        with open(p, encoding="utf-8") as f:
            isi = f.read()
        if "<!--VOLUME-->" not in isi:
            continue
        try:
            isi = isi.replace("<!--VOLUME-->", blok(k, b, hasil, kesim))
        except Exception as ex:
            print(f"  volume {k} gagal: {ex}")
            continue
        with open(p, "w", encoding="utf-8") as f:
            f.write(isi)
        n += 1
    uj = os.path.join(FOLDER, "hasil", "uji_backtest.html")
    if os.path.exists(uj):
        with open(uj, encoding="utf-8") as f:
            isi = f.read()
        bag = (f'<div class="kotak"><h4>Volume ({len(jejak)} jejak, {len(tembus)} tembusan, {len(lonjak)} lonjakan; 15 tahun)</h4>'
               f'<ul class="akar">{"".join(f"<li>{x}</li>" for x in kesim)}</ul>{tabel_html(*hasil)}'
               f'<p class="redup">"Saham biasa" = median semua saham pada tanggal yang sama. Volume Yahoo per hari; saham tipis '
               f'bisa punya hari tanpa transaksi.</p></div>')
        isi = isi.replace('<p class="kaki">Batas uji', bag + '<p class="kaki">Batas uji', 1)
        with open(uj, "w", encoding="utf-8") as f:
            f.write(isi)
    print(f"Volume: {len(jejak)} jejak, {len(tembus)} tembusan, {len(lonjak)} lonjakan; ditempel ke {n} kartu.")
    for x in kesim:
        print(" ", x)


if __name__ == "__main__":
    main()
