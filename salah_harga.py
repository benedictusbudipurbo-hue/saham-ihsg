"""
"Mercy harga bemo": saham BERMUTU yang harganya MURAH dibanding labanya, nilai bukunya dan rekan sejenis.

Dua saringan yang dinilai TERPISAH lalu digabung:
  Mutu  : rata-rata ROE >= 10%, tidak pernah rugi di laporan tahunan yang ada, laba terakhir positif;
          bukan bank juga: utang/ekuitas <= 1,5 dan kas operasi total positif (bila datanya ada).
  Murah : nilai wajar sederhana di atas harga (margin aman >= 30%) DAN PER atau P/BV di bawah median kelompoknya.
          Nilai wajar sederhana = nilai buku per saham x ROE (yang lebih rendah: rata-rata atau tahun terakhir; maks 30%) / 12% (imbal hasil yang
          wajar diminta investor saham Indonesia). Artinya: saham yang menghasilkan ROE 12% wajar dihargai 1x nilai buku,
          ROE 24% wajar 2x. Rentang dihitung dengan 10% (optimis) dan 14% (hati-hati).
Kelompok: Mercy harga bemo (mutu + murah), Mercy harga mercy (mutu, tidak murah), murah tanpa mutu (calon jebakan),
sisanya.

Uji mundur: laporan tahunan dari Yahoo hanya ±4 tahun (2022-2025), jadi uji hanya bisa dari April 2023 (laporan 2022
sudah terbit) dengan tanggal tiap 21 hari bursa; hasil TOTAL (harga + dividen) 6 dan 12 bulan dikurangi median semua
saham pada tanggal yang sama. Jumlah saham beredar memakai laporan TERBARU karena harga Yahoo sudah disesuaikan
pemecahan saham. Ini uji PENDEK (1-3 tahun pasar): baca sebagai petunjuk, bukan bukti.
Peringatan jebakan hari ini: laba kuartal terakhir turun > 30% dibanding kuartal sama tahun lalu.
Keluaran: hasil/salah_harga.html + baris Sekilas di kartu (<!--MURAH_SK-->) + lencana di kepala kartu (<!--LENCANA-->). Alat belajar, bukan nasihat investasi.
"""
import csv
import glob
import json
import os
import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import fundamental as F
import potensi as PO
import ringkasan as RK
import sektor as SE
import takut_serakah as T
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
R_WAJAR, R_OPT, R_HATI = 0.12, 0.10, 0.14
ROE_MAKS = 0.30
MOS_MIN = 0.30
MULAI = date(2023, 4, 1)
HZ = [("6 bulan", 126), ("12 bulan", 250)]
KEL = ["Mercy harga bemo", "Mercy harga mercy", "Murah tanpa mutu", "Lainnya"]
# Gabungan yang diuji (19 Des). fs = skor fundamental tahunan yang sudah diketahui pada tanggal itu (uji_backtest.skor_pada);
# ma200 = harga / MA200 - 1 (fase: di bawah = sedang terkoreksi / gelombang turun).
def _kuat(v): return (v.get("fs") if v.get("fs") is not None else -9) >= 4
def _baik(v): return (v.get("fs") if v.get("fs") is not None else -9) >= 2
def _bemo(v): return v["kel"] == KEL[0]
GAB = [("Fundamental kuat (semua saham, periode sama)", _kuat),
       ("Mercy harga bemo (semua)", _bemo),
       ("Mercy harga bemo + fundamental kuat", lambda v: _bemo(v) and _kuat(v)),
       ("Mercy harga bemo + fundamental baik/kuat", lambda v: _bemo(v) and _baik(v)),
       ("… + sedang terkoreksi (di bawah MA200)", lambda v: _bemo(v) and _baik(v) and v["ma200"] <= 0),
       ("… + tren naik (di atas MA200)", lambda v: _bemo(v) and _baik(v) and v["ma200"] > 0)]


# ------------------------------------------------------------------ data
def lap_rupiah(fd):
    k = F.kurs(fd.get("mu", "IDR"))
    return {int(t): {j: (v if j == "OrdinarySharesNumber" else v * k) for j, v in x.items() if v is not None}
            for t, x in fd["lap"].items()}


def nilai_pada(lap, batas, harga, bank):
    """Rasio yang SUDAH bisa diketahui: laporan tahunan s.d. tahun `batas`. None bila data kurang."""
    th = sorted(t for t in lap if t <= batas and lap[t].get("NetIncome") is not None and lap[t].get("StockholdersEquity"))
    if not th:
        return None
    lembar = next((lap[t]["OrdinarySharesNumber"] for t in sorted(lap, reverse=True) if lap[t].get("OrdinarySharesNumber")), None)
    if not lembar:
        return None
    a = lap[th[-1]]
    ek = a["StockholdersEquity"]
    if ek <= 0:
        return None
    roe = [lap[t]["NetIncome"] / lap[t]["StockholdersEquity"] for t in th if lap[t]["StockholdersEquity"] > 0]
    roe_r = statistics.mean(roe)
    bvps, eps = ek / lembar, a["NetIncome"] / lembar
    rugi = any(lap[t]["NetIncome"] <= 0 for t in th)
    utang = a.get("TotalDebt", 0) / ek
    ocf = [lap[t]["OperatingCashFlow"] for t in th if lap[t].get("OperatingCashFlow") is not None]
    kas = sum(ocf) if ocf else None           # banyak emiten tanpa data kas di Yahoo: syarat kas dilewati
    mutu = roe_r >= 0.10 and not rugi and a["NetIncome"] > 0 and (bank or (utang <= 1.5 and (kas is None or kas > 0)))
    # ROE untuk nilai wajar = yang LEBIH RENDAH antara rata-rata dan tahun terakhir: rata-rata saja menyimpan laba puncak
    # siklus (batu bara 2022) sehingga saham yang labanya sudah jatuh tampak sangat murah (jebakan nilai)
    r_ = min(max(min(roe_r, a["NetIncome"] / ek), 0), ROE_MAKS)
    wajar = bvps * r_ / R_WAJAR
    return {"th": th[-1], "n_th": len(th), "roe": roe_r, "roe_akhir": a["NetIncome"] / ek, "pbv": harga / bvps,
            "per": harga / eps if eps > 0 else None, "mos": wajar / harga - 1, "wajar": wajar,
            "wajar_opt": bvps * r_ / R_OPT, "wajar_hati": bvps * r_ / R_HATI, "bvps": bvps, "eps": eps,
            "rugi": rugi, "utang": None if bank else utang, "kas": None if bank else kas, "mutu": mutu,
            "laba_naik": (a["NetIncome"] / lap[th[-2]]["NetIncome"] - 1) if len(th) > 1 and lap[th[-2]]["NetIncome"] > 0 else None}


def tandai_murah(baris, kelompok):
    """Murah = margin aman >= 30% dan (PER atau P/BV di bawah median kelompoknya pada tanggal yang sama)."""
    med = {}
    for k, v in baris.items():
        g = med.setdefault(kelompok.get(k, "?"), {"per": [], "pbv": []})
        if v["per"]:
            g["per"].append(v["per"])
        g["pbv"].append(v["pbv"])
    for k, v in baris.items():
        g = med[kelompok.get(k, "?")]
        mp = statistics.median(g["per"]) if len(g["per"]) >= 3 else None
        mb = statistics.median(g["pbv"]) if len(g["pbv"]) >= 3 else None
        v["med_per"], v["med_pbv"] = mp, mb
        bawah = (mp and v["per"] and v["per"] < mp) or (mb and v["pbv"] < mb)
        v["murah"] = v["mos"] >= MOS_MIN and bool(bawah)
        v["kel"] = KEL[0] if v["mutu"] and v["murah"] else KEL[1] if v["mutu"] else KEL[2] if v["murah"] else KEL[3]


def ringkas(xs, ys):
    if len(xs) < 5:
        return None
    s = sorted(xs)
    return {"n": len(xs), "lebih": statistics.median(xs), "menang": sum(1 for x in xs if x > 0) / len(xs),
            "tot": statistics.median(ys["tot"]), "buruk": sorted(ys["buruk"])[max(int(len(ys["buruk"]) * 0.1) - 1, 0)],
            "q1": s[len(s) // 4], "q3": s[3 * len(s) // 4]}


# ------------------------------------------------------------------ main
def main():
    cache = U.folder_cache()
    tgl_ih = [t for t, _ in T.ihsg(cache)]
    tgl_uji = set(t for t in tgl_ih[260::PO.TIAP] if t >= MULAI)
    kode = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(HASIL, "emiten", "*.html"))
                  if not p.endswith("index.html"))
    nama, sek_asli, profil, kelompok = {}, {}, {}, {}
    with open(os.path.join(FOLDER, "daftar_emiten.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            nama[r["kode"]], sek_asli[r["kode"]] = r["nama"], r["sektor"]
            profil[r["kode"]] = SE.profil_untuk(r["kode"], r["nama"], r["sektor"])
            kelompok[r["kode"]] = "Bank" if profil[r["kode"]] == "bank" else r["sektor"]

    def satu(k):
        try:
            with open(os.path.join(cache, f"{k}_fund.json"), encoding="utf-8") as f:
                fd = json.load(f)
            lap = lap_rupiah(fd)
            fs = PO.faktor_saham(U.muat(cache, k), PO.muat_div(cache, k), tgl_uji)
        except Exception:
            return k, None
        bank = profil.get(k) == "bank"
        out, simpan = {}, {}
        for t, f in fs.items():
            batas = t.year - 1 if t.month >= 4 else t.year - 2
            v = nilai_pada(lap, batas, f["c"], bank)
            if v:
                v.update({"c": f["c"], "r": f["r"], "buruk": f["buruk"], "vol": f["vol"], "ma200": f["ma200"],
                          "fs": U.skor_pada(fd, t, f["c"], sek_asli.get(k, ""), profil.get(k, "umum"), simpan)})
                out[t] = v
        return k, out

    with ThreadPoolExecutor(6) as ex:
        data = {k: v for k, v in ex.map(satu, kode) if v}
    per_t = {}
    for k, xs in data.items():
        for t, v in xs.items():
            per_t.setdefault(t, {})[k] = v
    t_kini = max(per_t)
    for t, b in per_t.items():
        tandai_murah(b, kelompok)

    # uji: per kelompok dan per desil margin aman, hasil vs median tanggal sama
    uji = {h: {g: {"x": [], "tot": [], "buruk": [], "th": {}} for g in KEL} for _, h in HZ}
    desil = {h: {d: {"x": [], "tot": [], "buruk": [], "th": {}} for d in range(10)} for _, h in HZ}
    tgl_dipakai = sorted(t for t in per_t if t in tgl_uji)
    for t in tgl_dipakai:
        b = per_t[t]
        for _, h in HZ:
            rs = [v["r"][h] for v in b.values() if h in v["r"]]
            if len(rs) < 30:
                continue
            m = statistics.median(rs)
            ks = [k for k, v in b.items() if h in v["r"]]
            urut = sorted(ks, key=lambda k: b[k]["mos"])
            for i, k in enumerate(urut):
                v = b[k]
                for wadah in (uji[h][v["kel"]], desil[h][min(10 * i // len(urut), 9)]):
                    wadah["x"].append(v["r"][h] - m)
                    wadah["tot"].append(v["r"][h])
                    wadah["buruk"].append(v["buruk"][h])
                    wadah["th"].setdefault(t.year, []).append(v["r"][h] - m)
    # gabungan dengan fundamental dan fase harga (pengguna 19 Des: filter gabungan + waktu masuk)
    gab = {h: {g: {"x": [], "tot": [], "buruk": [], "th": {}, "kode": set()} for g, _ in GAB} for _, h in HZ}
    for t in tgl_dipakai:
        b = per_t[t]
        for _, h in HZ:
            rs = [v["r"][h] for v in b.values() if h in v["r"]]
            if len(rs) < 30:
                continue
            m = statistics.median(rs)
            for k, v in b.items():
                if h not in v["r"]:
                    continue
                for g, fn in GAB:
                    if fn(v):
                        w = gab[h][g]
                        w["x"].append(v["r"][h] - m); w["tot"].append(v["r"][h]); w["buruk"].append(v["buruk"][h])
                        w["th"].setdefault(t.year, []).append(v["r"][h] - m); w["kode"].add(k)
    hasil_g = {h: {g: dict(ringkas(w["x"], w) or {}, saham=len(w["kode"]),
                           th={y: statistics.median(xs) for y, xs in sorted(w["th"].items()) if len(xs) >= 3})
                   for g, w in gab[h].items()} for _, h in HZ}
    for lbl, h in HZ:
        for g, _ in GAB:
            x = hasil_g[h][g]
            if x.get("n"):
                print(f"   [{lbl}] {g:42} n={x['n']:4} saham={x['saham']:3} vs biasa {100 * x['lebih']:+5.1f}%  menang {100 * x['menang']:.0f}%  buruk10 {100 * x['buruk']:+.0f}%")
    hasil = {h: {g: ringkas(w["x"], w) for g, w in uji[h].items()} for _, h in HZ}
    hasil_d = {h: {d: ringkas(w["x"], w) for d, w in desil[h].items()} for _, h in HZ}
    per_th = {h: {g: {y: statistics.median(xs) for y, xs in sorted(w["th"].items()) if len(xs) >= 5}
                  for g, w in uji[h].items()} for _, h in HZ}
    for lbl, h in HZ:
        print(f"{lbl}:")
        for g in KEL:
            x = hasil[h][g]
            if x:
                print(f"   {g:20} n={x['n']:5} vs biasa {100 * x['lebih']:+5.1f}%  menang {100 * x['menang']:.0f}%  total {100 * x['tot']:+5.1f}%"
                      f"  buruk10 {100 * x['buruk']:+.0f}%  per tahun {', '.join(f'{y}:{100 * v:+.1f}' for y, v in per_th[h][g].items())}")
        for d in (9, 8, 5, 1, 0):
            x = hasil_d[h][d]
            if x:
                print(f"   desil margin {d + 1:2}: vs biasa {100 * x['lebih']:+5.1f}%  buruk10 {100 * x['buruk']:+.0f}%  n={x['n']}")

    kini = per_t[t_kini]
    yoy = {k: PO.fundamental_kini(cache, k, kini[k]["c"], sek_asli.get(k, ""), profil.get(k, "umum"))[1] for k in kini}
    fl = fund_jelajah()
    tulis_halaman(kini, yoy, hasil, hasil_d, per_th, nama, kelompok, t_kini, len(tgl_dipakai), hasil_g, fl)
    tempel(kini, yoy, fl)


# ------------------------------------------------------------------ halaman
def x_(v, d=1):
    return "–" if v is None else f"{v:.{d}f}x".replace(".", ",")


def alasan_saham(v, y):
    plus, minus = [], []
    plus.append(f"ROE rata-rata {100 * v['roe']:.0f}% ({v['n_th']} th laporan), tidak pernah rugi")
    if v["per"] and v["med_per"] and v["per"] < v["med_per"]:
        plus.append(f"PER {x_(v['per'])} di bawah median kelompok {x_(v['med_per'])}")
    if v["med_pbv"] and v["pbv"] < v["med_pbv"]:
        plus.append(f"P/BV {x_(v['pbv'], 2)} di bawah median kelompok {x_(v['med_pbv'], 2)}")
    if v["utang"] is not None:
        (plus if v["utang"] <= 0.5 else minus).append(f"Utang/ekuitas {x_(v['utang'], 2)}")
    if v["laba_naik"] is not None:
        (plus if v["laba_naik"] >= 0 else minus).append(f"Laba tahun {v['th']} {RK.pct(100 * v['laba_naik'])} dibanding tahun sebelumnya")
    if y:
        (minus if y[1] < -0.3 else plus if y[1] >= 0 else minus).append(
            f"Laba kuartal {y[0][5:7]}/{y[0][:4]} {RK.pct(100 * y[1])} YoY" + (": AWAS jebakan nilai (laba sedang jatuh)" if y[1] < -0.3 else ""))
    return plus, minus


BINTANG = " <span class='bintangg' title='Gabungan: juga fundamental kuat'>&#11088;</span>"


def fund_jelajah():
    """Label fundamental (fl) per saham dari data penjelajah, supaya daftar di halaman = filter jelajah."""
    p = os.path.join(HASIL, "emiten", "index.html")
    try:
        with open(p, encoding="utf-8") as f:
            s = f.read()
        a = s.find("<script>var DATA=")
        b = s.find(";</script>", a)
        return {d["k"]: d.get("fl") for d in json.loads(s[a + len("<script>var DATA="):b])}
    except Exception:
        return {}


def tulis_halaman(kini, yoy, hasil, hasil_d, per_th, nama, kelompok, t_kini, n_tgl, hasil_g=None, fl=None):
    hasil_g, fl = hasil_g or {}, fl or {}
    bemo = sorted((k for k, v in kini.items() if v["kel"] == KEL[0]), key=lambda k: -kini[k]["mos"])
    baris = []
    for i, k in enumerate(bemo, 1):
        v = kini[k]
        plus, minus = alasan_saham(v, yoy.get(k))
        li = "".join(f"<li class='plus'>{e}</li>" for e in plus) + "".join(f"<li class='minus'>{e}</li>" for e in minus)
        baris.append(
            f"<tr><td>{i}</td><td class='kiri'><a href='emiten/{k}.html'><b>{k}</b></a>"
            f"{BINTANG if fl.get(k) == 'kuat' else ''}<div class='kecil2'>{RK.e(nama.get(k, ''))} · "
            f"{RK.e(kelompok.get(k, ''))}</div></td><td>Rp{RK.ribu(v['c'])}</td>"
            f"<td><b>Rp{RK.ribu(v['wajar'])}</b><div class='kecil2'>Rp{RK.ribu(v['wajar_hati'])}–Rp{RK.ribu(v['wajar_opt'])}</div></td>"
            f"<td><b>{RK.pct(100 * v['mos'])}</b></td><td>{x_(v['per'])} / {x_(v['pbv'], 2)}</td>"
            f"<td>{fl.get(k) or '–'}<div class='kecil2'>{'terkoreksi' if v['ma200'] <= 0 else 'tren naik'} (MA200 {RK.pct(100 * v['ma200'])})</div></td>"
            f"<td class='kiri'><ul class='akar'>{li}</ul></td></tr>")
    jebak = sum(1 for k in bemo if yoy.get(k) and yoy[k][1] < -0.3)
    hitung = {g: sum(1 for v in kini.values() if v["kel"] == g) for g in KEL}

    def tab_kel(h):
        r = ""
        for g in KEL:
            x = hasil[h][g]
            if not x:
                continue
            th = " · ".join(f"{y}: {RK.pct(100 * m)}" for y, m in per_th[h][g].items())
            r += (f"<tr><td class='kiri'>{g}</td><td>{x['n']}</td><td><b>{RK.pct(100 * x['lebih'])}</b></td><td>{100 * x['menang']:.0f}%</td>"
                  f"<td>{RK.pct(100 * x['tot'])}</td><td>{RK.pct(100 * x['buruk'])}</td><td class='kiri kecil2'>{th}</td></tr>")
        return r

    def tab_desil(h):
        return "".join(f"<tr><td class='kiri'>{d + 1}{' (paling murah)' if d == 9 else ' (paling mahal)' if d == 0 else ''}</td>"
                       f"<td>{x['n']}</td><td>{RK.pct(100 * x['lebih'])}</td><td>{100 * x['menang']:.0f}%</td><td>{RK.pct(100 * x['buruk'])}</td></tr>"
                       for d, x in sorted(hasil_d[h].items(), reverse=True) if x)

    kepala = ("<tr><th class='kiri'>Kelompok</th><th>n</th><th>vs saham biasa</th><th>Menang</th><th>Hasil total</th>"
              "<th>10% terburuk</th><th class='kiri'>Per tahun mulai (vs biasa)</th></tr>")
    def tab_gab(h):
        r = ""
        for g, _ in GAB:
            x = hasil_g.get(h, {}).get(g) or {}
            if not x.get("n"):
                continue
            th = " · ".join(f"{y}: {RK.pct(100 * m)}" for y, m in x["th"].items())
            r += (f"<tr><td class='kiri'>{g}</td><td>{x['n']}<div class='kecil2'>{x['saham']} saham</div></td><td><b>{RK.pct(100 * x['lebih'])}</b></td>"
                  f"<td>{100 * x['menang']:.0f}%</td><td>{RK.pct(100 * x['tot'])}</td><td>{RK.pct(100 * x['buruk'])}</td><td class='kiri kecil2'>{th}</td></tr>")
        return r
    gk = hasil_g.get(250, {}).get("Mercy harga bemo + fundamental kuat") or {}
    gk6 = hasil_g.get(126, {}).get("Mercy harga bemo + fundamental kuat") or {}
    n_gab = sum(1 for k, v in kini.items() if v["kel"] == KEL[0] and fl.get(k) == "kuat")
    kes_gab = ""
    if gk.get("n") and gk6.get("n"):
        kes_gab = (f"Mercy harga bemo yang fundamentalnya juga kuat: 6 bulan median <b>{RK.pct(100 * gk6['lebih'])}</b> vs saham biasa "
                   f"(menang {100 * gk6['menang']:.0f}%), 12 bulan <b>{RK.pct(100 * gk['lebih'])}</b> (menang {100 * gk['menang']:.0f}%). "
                   f"Tetapi hanya dari <b>{gk['saham']} saham berbeda</b>, jadi bisa kebetulan; anggap petunjuk, bukan kepastian.")
    kd = "<tr><th class='kiri'>Desil margin aman</th><th>n</th><th>vs saham biasa</th><th>Menang</th><th>10% terburuk</th></tr>"
    x6, x12 = hasil[126][KEL[0]], hasil[250][KEL[0]]
    kes = ""
    if x6 and x12:
        kes = (f"Dalam uji pendek ini, kelompok Mercy harga bemo 6 bulan kemudian median <b>{RK.pct(100 * x6['lebih'])}</b> dibanding saham biasa "
               f"(menang {100 * x6['menang']:.0f}%), 12 bulan <b>{RK.pct(100 * x12['lebih'])}</b> (menang {100 * x12['menang']:.0f}%), "
               f"1 dari 10 kejadian sempat turun {RK.pct(100 * x12['buruk'])}.")
    isi = f"""<nav><a href="index.html">&#8592; beranda</a> · <a href="emiten/index.html">semua saham</a> · <a href="potensi.html">saham berpotensi</a></nav>
<h1>Mercy harga bemo: saham bermutu yang sedang murah</h1>
<p class="redup">Data {t_kini.strftime('%d-%m-%Y')} · {len(kini)} saham punya laporan tahunan. Hari ini: {hitung[KEL[0]]} Mercy harga bemo,
{hitung[KEL[1]]} Mercy harga mercy, {hitung[KEL[2]]} murah tanpa mutu.</p>
<div class="kotak analisa"><h4>Cara alat ini menilai</h4><ul class="akar">
<li><b>Mutu</b>: rata-rata ROE minimal 10%, tidak pernah rugi di laporan yang ada, laba terakhir positif; bukan bank juga utang/ekuitas
paling banyak 1,5x dan kas dari usaha positif.</li>
<li><b>Nilai wajar sederhana</b> = nilai buku per saham × ROE ÷ 12%, memakai ROE yang lebih rendah antara rata-rata dan tahun terakhir (supaya laba puncak siklus tidak membuat saham tampak murah). Perusahaan yang menghasilkan 12% setahun dari modalnya wajar
dihargai 1x nilai buku; yang 24% wajar 2x. Rentang memakai 14% (hati-hati) sampai 10% (optimis). ROE di atas 30% dihitung 30%.</li>
<li><b>Murah</b>: nilai wajar minimal 30% di atas harga (margin aman) <i>dan</i> PER atau P/BV di bawah median kelompok usahanya.</li>
<li><b>"Salah harga" tidak bisa dipastikan.</b> Pasar sering memberi harga murah karena alasan yang belum tampak di laporan
(laba akan turun, tata kelola, utang tersembunyi, saham tidak likuid). Itu yang disebut jebakan nilai.</li></ul></div>
<div class="kotak"><h4>Hasil uji mundur (pendek)</h4>
<p>{kes}</p>
<p class="redup">Laporan tahunan yang tersedia hanya ±4 tahun, jadi uji ini hanya {n_tgl} tanggal sejak April 2023 (laporan dinilai sesudah terbit).
Itu 1-3 tahun pasar, terlalu pendek untuk kesimpulan kuat: satu periode bisa kebetulan. Baca sebagai petunjuk.</p>
<p class="redup">6 bulan</p><div class="gulir"><table class="kpi">{kepala}{tab_kel(126)}</table></div>
<p class="redup">12 bulan</p><div class="gulir"><table class="kpi">{kepala}{tab_kel(250)}</table></div>
<details><summary class="redup">Per desil margin aman (semua saham, tanpa saringan mutu)</summary>
<p class="redup">6 bulan</p><div class="gulir"><table class="kpi">{kd}{tab_desil(126)}</table></div>
<p class="redup">12 bulan</p><div class="gulir"><table class="kpi">{kd}{tab_desil(250)}</table></div></details></div>
<div class="kotak" id="gabungan"><h4>&#11088; Gabungan: Mercy harga bemo + fundamental kuat + waktu masuk</h4>
<p>{kes_gab}</p>
<ul class="akar"><li><b>Waktu masuk (fase gelombang)</b>: di dalam kelompok bermutu-murah, saham yang <b>sedang terkoreksi</b>
(harga di bawah rata-rata 200 hari) justru lebih baik daripada yang sudah tren naik. Membeli saat bagus-murah sedang turun, bukan mengejar.</li>
<li><b>Elliott Wave tidak dipakai</b> untuk waktu masuk: di uji alat ini arah gelombangnya benar 49% (setara lempar koin).
Yang lebih bisa dipercaya untuk perkiraan ujung gelombang adalah kotak <b>Puncak/dasar berikutnya</b> di kartu saham
(rentang dari 150 tren lampau termirip, cakupan uji 85-93%).</li>
<li>Sentimen pasar (takut/serakah) tidak membedakan hasil di kelompok ini selama 2023-2026.</li>
<li>Hari ini {n_gab} saham masuk gabungan (tanda &#11088; di daftar bawah). Filter yang sama: <a href="emiten/index.html#fm=bemokuat&amp;u=ma-">jelajah saham</a>.</li></ul>
<p class="redup">6 bulan</p><div class="gulir"><table class="kpi">{kepala.replace('Kelompok', 'Gabungan')}{tab_gab(126)}</table></div>
<p class="redup">12 bulan</p><div class="gulir"><table class="kpi">{kepala.replace('Kelompok', 'Gabungan')}{tab_gab(250)}</table></div>
<p class="redup">"Fundamental kuat" di uji = skor laporan tahunan saja; di daftar dan jelajah = skor itu + arah laba usaha kuartalan (sama dengan kolom Fundamental jelajah).</p></div>
<div class="kotak" id="daftar"><h4>Mercy harga bemo hari ini ({len(bemo)} saham)</h4>
<p class="redup">Urut dari margin aman terbesar. {jebak} di antaranya labanya sedang jatuh (&gt; 30% YoY): kemungkinan jebakan nilai, cek dulu.
Data laporan tahunan s.d. {max(v['th'] for v in kini.values())}; laba kuartal dari arsip.</p>
<div class="gulir"><table class="kpi"><tr><th>#</th><th class="kiri">Saham</th><th>Harga</th><th>Nilai wajar (rentang)</th><th>Margin aman</th>
<th>PER / P/BV</th><th>Fundamental · fase</th><th class="kiri">Alasan (hijau mendukung, merah menahan)</th></tr>{''.join(baris)}</table></div></div>
<p class="redup">Angka laporan dari Yahoo (bisa telat atau kurang); jumlah saham dari laporan terbaru. Saham delisting tidak ikut uji.
Saya bukan penasihat berlisensi; ini keluaran aturan yang sama untuk semua saham. Alat belajar, bukan nasihat investasi.</p>"""
    gaya = ("<style>a{color:#58a6ff}.kpi td.kiri,.kpi td.kiri *{text-align:left}li.plus{color:#7ee787}li.minus{color:#ff7b72}.bintangg{font-size:13px}</style>")
    with open(os.path.join(HASIL, "salah_harga.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Mercy harga bemo", gaya + isi))


def tempel(kini, yoy, fl=None):
    fl = fl or {}
    n = 0
    for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")):
        k = os.path.basename(p)[:-5]
        with open(p, encoding="utf-8") as f:
            s = f.read()
        if "<!--MURAH_SK-->" not in s:
            continue
        v = kini.get(k)
        baris = ""
        if v:
            mutu = "bermutu" if v["mutu"] else "belum lolos mutu"
            j = " · laba kuartal jatuh &gt; 30%: awas jebakan" if yoy.get(k) and yoy[k][1] < -0.3 and v["murah"] else ""
            baris = (f"<li>Nilai wajar sederhana Rp{RK.ribu(v['wajar'])} (Rp{RK.ribu(v['wajar_hati'])}–Rp{RK.ribu(v['wajar_opt'])}), "
                     f"margin aman {RK.pct(100 * v['mos'])} · {mutu} · <a href='../salah_harga.html'>{v['kel']}</a>{j}</li>")
        s = s.replace("<!--MURAH_SK-->", baris)
        # lencana di kepala kartu bila saham masuk golongan Mercy harga bemo (pengguna 19 Des)
        lencana = ""
        if v and v["kel"] == KEL[0]:
            awas = yoy.get(k) and yoy[k][1] < -0.3
            lencana = (f"<a class='lencana-bemo' href='../salah_harga.html#daftar' title='Bermutu dan sedang murah menurut aturan alat; "
                       f"bukan nasihat investasi'>&#127991; Mercy harga bemo · margin aman {RK.pct(100 * v['mos'])}"
                       f"{' · awas jebakan: laba kuartal jatuh' if awas else ''}</a>")
        # lencana gabungan (pengguna 19 Des): bemo + fundamental kuat (label jelajah), plus fase vs MA200
        if v and v["kel"] == KEL[0] and fl.get(k) == "kuat":
            fase = ("sedang terkoreksi (di bawah MA200)" if v.get("ma200") is not None and v["ma200"] <= 0
                    else "tren naik (di atas MA200)" if v.get("ma200") is not None else "")
            lencana += (f" <a class='lencana-gab' href='../salah_harga.html#gabungan' title='Gabungan yang paling unggul di uji mundur "
                        f"2023-2026, tetapi baru dari sedikit saham; bukan nasihat investasi'>&#11088; Gabungan: bemo + fundamental kuat"
                        f"{' · ' + fase if fase else ''}</a>")
        s = s.replace("<!--LENCANA-->", lencana)
        if lencana and ".lencana-bemo" not in s:
            s = s.replace("</head>", "<style>.lencana-bemo{display:inline-block;margin-top:6px;padding:3px 10px;border-radius:12px;"
                          "background:#1f3d2b;border:1px solid #2ea043;color:#7ee787;font-size:13px;text-decoration:none}"
                          ".lencana-gab{display:inline-block;margin-top:6px;padding:3px 10px;border-radius:12px;background:#3a2f12;"
                          "border:1px solid #d29922;color:#f2cc60;font-size:13px;text-decoration:none}</style></head>", 1)
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
        n += 1
    print(f"Nilai wajar ditempel ke {n} kartu; hasil/salah_harga.html.")
    tempel_jelajah(kini)


def tempel_jelajah(kini):
    """Isi kolom golongan (mk), margin aman (ma) dan nilai wajar (mw) di data penjelajah emiten/index.html (filter fm)."""
    p = os.path.join(HASIL, "emiten", "index.html")
    if not os.path.exists(p):
        return
    with open(p, encoding="utf-8") as f:
        s = f.read()
    a = s.find("<script>var DATA=")
    b = s.find(";</script>", a)
    if a < 0 or b < 0:
        return
    data = json.loads(s[a + len("<script>var DATA="):b])
    kode_kel = {KEL[0]: "bemo", KEL[1]: "mercy", KEL[2]: "murah", KEL[3]: "lain"}
    for d in data:
        v = kini.get(d["k"])
        d["mk"] = kode_kel[v["kel"]] if v else None
        d["ma"] = round(100 * v["mos"]) if v else None
        d["mw"] = round(v["wajar"]) if v else None
        d["tr"] = round(100 * v["ma200"], 1) if v and v.get("ma200") is not None else None
    baru = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    s = s[:a] + "<script>var DATA=" + baru + s[b:]
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)
    print(f"Penjelajah: {sum(1 for d in data if d['mk'] == 'bemo')} saham Mercy harga bemo ditandai.")


if __name__ == "__main__":
    main()
