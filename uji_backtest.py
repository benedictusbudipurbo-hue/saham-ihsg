"""
Uji mundur (backtest) dua penilaian di halaman jelajah, plus risk & reward.

1. Potensi HARGA 3 bulan: pada tanggal-tanggal lampau (tiap TIAP hari bursa IHSG,
   5 tahun terakhir) label skenario.py (cenderung naik / mendatar / cenderung turun)
   dibuat ulang HANYA dari data sebelum tanggal itu, lalu dicocokkan dengan 63 hari
   bursa sesudahnya: kenaikan nyata, selisih dengan rata-rata semua saham pada
   tanggal yang sama, penurunan terdalam (risk), kenaikan tertinggi (reward), target
   mana yang tersentuh lebih dulu dan kapan (cek jangka waktu).
2. Potensi FUNDAMENTAL 12 bulan: setiap awal April (laporan tahunan sudah terbit)
   skor fundamental.nilai_fundamental dihitung hanya dari laporan tahun-tahun
   sebelumnya (dividen tidak dipakai karena tidak ada data lampau), lalu kenaikan
   12 bulan sesudahnya. Laporan Yahoo hanya ±4 tahun, jadi sampelnya sedikit.

Saham yang diuji: halaman hasil/emiten/*.html (likuid + pantauan + kandidat).
Pakai cache data hari ini (jalankan laporan_ihsg.py dulu).
  python uji_backtest.py            -> hasil/uji_backtest.html
Alat belajar, bukan nasihat investasi.
"""
import csv
import glob
import json
import os
import statistics
import sys
from datetime import date
from multiprocessing import Pool

import fundamental as F
import saham_ihsg as S
import sektor as K
import skenario as SK

FOLDER = os.path.dirname(os.path.abspath(__file__))
TIAP = 40           # jarak antar tanggal uji (hari bursa)
H = 63              # 3 bulan
H_F = 250           # 12 bulan untuk fundamental


def folder_cache():
    xs = sorted(d for d in glob.glob(os.path.join(FOLDER, "cache", "*"))
                if os.path.exists(os.path.join(d, "IHSG_15th.json")))
    if not xs:
        sys.exit("Cache kosong: jalankan laporan_ihsg.py --tahun 15 dulu.")
    return xs[-1]


def muat(cache, kode):
    with open(os.path.join(cache, f"{kode}_15th.json"), encoding="utf-8") as f:
        b = json.load(f)
    for r in b:
        r["t"] = date.fromisoformat(r["t"])
    return S.hitung_indikator(b)


def tanggal_uji(cache):
    with open(os.path.join(cache, "IHSG_15th.json"), encoding="utf-8") as f:
        ih = [date.fromisoformat(x["t"]) for x in json.load(f)]
    awal = len(ih) - 5 * 250
    return [ih[i] for i in range(awal, len(ih) - H - 1, TIAP)]


def uji_harga(arg):
    cache, kode, tgl_list = arg
    try:
        b = muat(cache, kode)
    except Exception:
        return []
    idx = {x["t"]: i for i, x in enumerate(b)}
    out = []
    for t in tgl_list:
        i = idx.get(t)
        if i is None or i < 600 or i + H >= len(b):
            continue
        try:
            sk = SK.buat_skenario({"kode": "_uji_"}, b[:i + 1])
        except Exception:
            continue
        c = b[i]["c"]
        sesudah = b[i + 1:i + 1 + H]
        hasil, hari = "Mendatar", None
        for j, x in enumerate(sesudah, 1):
            if x["h"] >= sk["naik_t"]:
                hasil, hari = "Naik", j
                break
            if x["l"] <= sk["turun_t"]:
                hasil, hari = "Turun", j
                break
        ha = sk["st"]["hari_atas"]
        out.append({
            "kode": kode, "t": t.isoformat(), "arah": sk["arah"].split(" /")[0],
            "p_naik": next(s["p"] for s in sk["skenario"] if s["nama"] == "Naik"),
            "ret": sesudah[-1]["c"] / c - 1,
            "mae": min(x["l"] for x in sesudah) / c - 1,          # risk: turun terdalam
            "mfe": max(x["h"] for x in sesudah) / c - 1,          # reward: naik tertinggi
            "reward": sk["naik_t"] / c - 1, "risk": 1 - sk["turun_t"] / c,
            "hasil": hasil, "hari": hari,
            "hari_prediksi": statistics.median(ha) if ha else None})
    return out


def uji_fundamental(arg):
    cache, kode, sektor_, nama = arg
    try:
        b = muat(cache, kode)
        with open(os.path.join(cache, f"{kode}_fund.json"), encoding="utf-8") as f:
            fund = json.load(f)
    except Exception:
        return []
    profil = K.profil_untuk(kode, nama, sektor_)
    out = []
    for y in sorted({int(t) for t in fund["lap"]}):
        th = y + 1                                    # dinilai April tahun berikutnya
        i = next((k for k, x in enumerate(b) if x["t"] >= date(th, 4, 1)), None)
        if i is None or i + 60 >= len(b):
            continue
        lap = {t: v for t, v in fund["lap"].items() if int(t) <= y}
        try:
            n = F.nilai_fundamental({"lap": lap, "div12": 0, "mu": fund.get("mu", "IDR")},
                                    b[i]["c"], sektor_, profil)
        except Exception:
            n = None
        if not n or n["f_skor"] is None:
            continue
        akhir = min(i + H_F, len(b) - 1)
        sesudah = b[i + 1:akhir + 1]
        out.append({"kode": kode, "t": b[i]["t"].isoformat(), "f_skor": n["f_skor"],
                    "ret": b[akhir]["c"] / b[i]["c"] - 1, "penuh": akhir - i >= H_F,
                    "mae": min(x["l"] for x in sesudah) / b[i]["c"] - 1,
                    "mfe": max(x["h"] for x in sesudah) / b[i]["c"] - 1})
    return out


# ---------------------------------------------------------------- statistik
def ringkas(xs):
    if not xs:
        return None
    r = [x["ret"] for x in xs]
    untung = [v for v in r if v > 0]
    rugi = [v for v in r if v <= 0]
    rata_u = statistics.mean(untung) if untung else 0
    rata_r = statistics.mean(rugi) if rugi else 0
    menang = len(untung) / len(r)
    return {"n": len(xs), "rata": statistics.mean(r), "median": statistics.median(r),
            "menang": menang, "lebih": statistics.mean(x["lebih"] for x in xs) if "lebih" in xs[0] else None,
            "mae": statistics.mean(x["mae"] for x in xs), "mae_buruk": sorted(x["mae"] for x in xs)[len(xs) // 10],
            "mfe": statistics.mean(x["mfe"] for x in xs),
            "rata_untung": rata_u, "rata_rugi": rata_r,
            "rasio": (rata_u / -rata_r) if rata_r < 0 else None,
            "lebih_med": statistics.median(x["lebih_m"] for x in xs) if "lebih" in xs[0] else None}


def pct(v, tanda=True):
    if v is None:
        return "–"
    return (f"{100 * v:+.1f}%" if tanda else f"{100 * v:.1f}%").replace(".", ",")


def rasio_teks(v):
    return "–" if v is None else f"{v:.2f}".replace(".", ",")


def tabel(judul_kolom, baris):
    kep = "".join(f"<th>{k}</th>" for k in ["Kelompok", "n", "Rata-rata", "Median", "Menang", "Vs semua saham",
                                             "Reward: naik tertinggi", "Risk: turun terdalam", "Risk 10% terburuk",
                                             "Rata untung / rugi", "Rasio U/R", "Median vs semua"])
    isi = []
    for nama, s in baris:
        if not s:
            continue
        isi.append(f"<tr><td>{nama}</td><td>{s['n']}</td><td>{pct(s['rata'])}</td><td>{pct(s['median'])}</td>"
                   f"<td>{pct(s['menang'], False)}</td><td>{pct(s['lebih'])}</td><td>{pct(s['mfe'])}</td>"
                   f"<td>{pct(s['mae'])}</td><td>{pct(s['mae_buruk'])}</td>"
                   f"<td>{pct(s['rata_untung'])} / {pct(s['rata_rugi'])}</td>"
                   f"<td>{rasio_teks(s['rasio'])}</td>"
                   f"<td><b>{pct(s['lebih_med'])}</b></td></tr>")
    return f'<h3>{judul_kolom}</h3><div class="gulir"><table class="kpi"><tr>{kep}</tr>{"".join(isi)}</table></div>'


def main():
    cache = folder_cache()
    kode_list = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(FOLDER, "hasil", "emiten", "*.html"))
                       if not p.endswith("index.html"))
    with open(os.path.join(FOLDER, "daftar_emiten.csv"), encoding="utf-8") as f:
        info = {r["kode"]: r for r in csv.DictReader(f)}
    tgl = tanggal_uji(cache)
    print(f"Uji harga: {len(kode_list)} saham x {len(tgl)} tanggal ...", flush=True)
    with Pool(max(2, (os.cpu_count() or 4) - 1)) as pool:
        harga = [x for xs in pool.map(uji_harga, [(cache, k, tgl) for k in kode_list]) for x in xs]
        fund = [x for xs in pool.map(uji_fundamental, [(cache, k, info.get(k, {}).get("sektor"),
                                                         info.get(k, {}).get("nama")) for k in kode_list])
                for x in xs]
    # selisih dengan rata-rata semua saham pada tanggal yang sama
    for data in (harga, fund):
        per_t = {}
        for x in data:
            per_t.setdefault(x["t"], []).append(x["ret"])
        for x in data:
            x["lebih"] = x["ret"] - statistics.mean(per_t[x["t"]])       # rata-rata vs rata-rata
            x["lebih_m"] = x["ret"] - statistics.median(per_t[x["t"]])   # vs saham "biasa" hari itu

    # ---- harga
    g_arah = [(a, ringkas([x for x in harga if x["arah"] == a]))
              for a in ("cenderung naik", "mendatar", "cenderung turun")] + [("Semua", ringkas(harga))]
    def kelas_rr(x):
        rr = x["reward"] / x["risk"] if x["risk"] > 0 else 9
        return "R/R < 1" if rr < 1 else "R/R 1–2" if rr < 2 else "R/R ≥ 2"
    g_rr = [(k, ringkas([x for x in harga if kelas_rr(x) == k])) for k in ("R/R < 1", "R/R 1–2", "R/R ≥ 2")]
    g_pn = [(k, ringkas([x for x in harga if lo <= x["p_naik"] < hi]))
            for k, lo, hi in (("Peluang naik < 25%", 0, 25), ("25–40%", 25, 40), ("≥ 40%", 40, 101))]
    naik_kena = [x for x in harga if x["hasil"] == "Naik" and x["hari_prediksi"]]
    waktu = ""
    if naik_kena:
        dalam = sum(1 for x in naik_kena if 0.5 * x["hari_prediksi"] <= x["hari"] <= 1.5 * x["hari_prediksi"])
        waktu = (f"<p>Dari {len(naik_kena)} kejadian target naik tersentuh: median waktu nyata "
                 f"{statistics.median(x['hari'] for x in naik_kena):.0f} hari bursa vs perkiraan "
                 f"{statistics.median(x['hari_prediksi'] for x in naik_kena):.0f} hari; "
                 f"{100 * dalam / len(naik_kena):.0f}% jatuh dalam rentang ±50% dari perkiraan.</p>")
    hit = {a: (sum(1 for x in harga if x["arah"] == a and x["hasil"] == "Naik"),
               sum(1 for x in harga if x["arah"] == a and x["hasil"] == "Turun"),
               sum(1 for x in harga if x["arah"] == a)) for a in ("cenderung naik", "mendatar", "cenderung turun")}
    hit_html = "".join(f"<tr><td>{a}</td><td>{n}</td><td>{pct(u / n if n else None, False)}</td>"
                       f"<td>{pct(t_ / n if n else None, False)}</td></tr>" for a, (u, t_, n) in hit.items())

    # ---- fundamental
    def lbl(s):
        return "kuat (≥ 4)" if s >= 4 else "baik (2–3)" if s >= 2 else "netral (0–1)" if s >= 0 else "lemah (< 0)"
    g_f = [(k, ringkas([x for x in fund if lbl(x["f_skor"]) == k]))
           for k in ("kuat (≥ 4)", "baik (2–3)", "netral (0–1)", "lemah (< 0)")] + [("Semua", ringkas(fund))]

    th_f = sorted({x["t"][:4] for x in fund})

    def ambil(g, k):
        return dict(g).get(k)
    cn, ct, sm = ambil(g_arah, "cenderung naik"), ambil(g_arah, "cenderung turun"), ambil(g_arah, "Semua")
    fk, fl, fa = ambil(g_f, "kuat (≥ 4)"), ambil(g_f, "lemah (< 0)"), ambil(g_f, "Semua")
    poin = []
    if cn and ct:
        poin.append(f"<b>Label harga.</b> Dibanding saham biasa (median) pada tanggal yang sama, saham berlabel cenderung naik "
                    f"hanya unggul {pct(cn['lebih_med'])} dalam 3 bulan, cenderung turun {pct(ct['lebih_med'])}; peluang menang "
                    f"{pct(cn['menang'], False)} vs {pct(ct['menang'], False)}. Bedanya kecil. Rata-ratanya lebih tinggi "
                    f"({pct(cn['rata'])} vs {pct(ct['rata'])}) karena segelintir saham yang naik besar, sementara risikonya juga "
                    f"lebih besar: rata-rata sempat turun {pct(cn['mae'])}, 1 dari 10 kejadian turun {pct(cn['mae_buruk'])} atau lebih.")
    hn = hit.get("cenderung naik")
    if hn and hn[2]:
        poin.append(f"<b>Target.</b> Pada label cenderung naik, target naik tersentuh lebih dulu {pct(hn[0] / hn[2], False)} kejadian, "
                    f"batas bawah lebih dulu {pct(hn[1] / hn[2], False)}. Bedanya tipis.")
    if naik_kena:
        poin.append("<b>Jangka waktu.</b> Bila target naik memang tersentuh, waktunya rata-rata sesuai perkiraan "
                    "(median nyata vs perkiraan hampir sama), tetapi per kejadian sebarannya lebar.")
    if g_rr and g_pn:
        poin.append("<b>Reward/risk dan peluang skenario.</b> Kelompok R/R tinggi atau peluang naik tinggi tidak memberi hasil yang "
                    "jelas lebih baik: angka-angka ini lebih berguna untuk menentukan batas rugi dan besar posisi daripada untuk memilih saham.")
    if fk and fl:
        poin.append(f"<b>Label fundamental.</b> Dibanding saham biasa pada tanggal yang sama: kuat {pct(fk['lebih_med'])}, lemah {pct(fl['lebih_med'])} "
                    f"(median 12 bulan). Kenaikan median: kuat {pct(fk['median'])}, lemah {pct(fl['median'])}; peluang "
                    f"menang {pct(fk['menang'], False)} vs {pct(fl['menang'], False)}; risiko 10% terburuk {pct(fk['mae_buruk'])} vs "
                    f"{pct(fl['mae_buruk'])}. Fundamental kuat lebih sering naik dan jauh lebih jarang ambruk. Rata-rata saham lemah justru "
                    f"tinggi karena beberapa saham spekulatif melonjak berlipat (dan karena saham yang bangkrut sudah tidak ada di daftar). "
                    f"Sampel kecil ({fk['n']} kejadian kuat, {len(th_f)} tahun).")
    kesimpulan = '<div class="kotak analisa"><h4>Kesimpulan</h4><ul class="akar">' + "".join(f"<li>{x}</li>" for x in poin) + "</ul></div>"

    import ringkasan as RK
    isi = f"""<nav><a href="index.html">&#8592; beranda</a></nav>
<h2 style="font-size:24px">Uji mundur: potensi harga, potensi fundamental, risk &amp; reward</h2>
<p class="redup">Dibuat {date.today():%d-%m-%Y} dari {len(kode_list)} saham (likuid + pantauan + kandidat hari ini).
Setiap penilaian dibuat ulang hanya dari data yang sudah ada pada tanggal itu.</p>
{kesimpulan}
<div class="kotak"><h4>Cara membaca</h4><ul class="akar">
<li><b>Rata-rata / Median</b>: kenaikan harga nyata setelah label dibuat (tanpa dividen).</li>
<li><b>Menang</b>: berapa persen kejadian harganya naik. <b>Vs semua saham</b>: selisih rata-rata dengan rata-rata seluruh saham pada tanggal yang sama (positif = label ini memang memilih saham yang lebih baik).</li>
<li><b>Reward</b>: rata-rata kenaikan tertinggi yang sempat dicapai. <b>Risk</b>: rata-rata penurunan terdalam yang sempat dialami; <b>10% terburuk</b> = 1 dari 10 kejadian turun sedalam ini atau lebih.</li>
<li><b>Rasio U/R</b>: rata-rata untung dibagi rata-rata rugi (berapa kali lipat untung saat benar dibanding rugi saat salah).</li>
<li><b>Median vs semua</b>: selisih dengan saham "biasa" (median) hari itu, untuk kejadian yang "di tengah". Rata-rata bisa terangkat segelintir saham yang naik berlipat-lipat; median tidak, jadi lebih jujur untuk kejadian biasa.</li>
</ul></div>
<div class="kotak"><h4>1. Potensi harga 3 bulan ({len(harga)} kejadian, tiap {TIAP} hari bursa, {tgl[0]:%b %Y}–{tgl[-1]:%b %Y})</h4>
{tabel("Per label arah harga", g_arah)}
<h3>Target mana yang tersentuh dulu</h3><table class="kpi"><tr><th>Label</th><th>n</th><th>Target naik dulu</th><th>Batas bawah dulu</th></tr>{hit_html}</table>
<h3>Jangka waktu</h3>{waktu}
{tabel("Per rasio reward/risk skenario (jarak target naik ÷ jarak batas bawah)", g_rr)}
{tabel("Per peluang skenario Naik", g_pn)}
</div>
<div class="kotak"><h4>2. Potensi fundamental 12 bulan ({len(fund)} kejadian, April {", ".join(th_f)})</h4>
<p class="redup">Skor laporan keuangan per industri tanpa dividen dan tanpa arah laba kuartalan (data lampau tidak ada). Kejadian {th_f[-1] if th_f else ""} belum 12 bulan penuh.</p>
{tabel("Per label fundamental", g_f)}
</div>
<p class="kaki">Batas uji: saham yang diuji adalah yang likuid HARI INI (saham yang sudah delisting/bangkrut tidak ikut, jadi hasil cenderung terlalu bagus);
kejadian pada tanggal berdekatan saling terkait; 5 tahun terakhir sebagian besar pasar turun. Alat belajar, bukan nasihat investasi.</p>"""
    berkas = os.path.join(FOLDER, "hasil", "uji_backtest.html")
    with open(berkas, "w", encoding="utf-8") as f:
        f.write(RK.halaman("Uji mundur", isi))
    with open(os.path.join(FOLDER, "hasil", "uji_backtest.json"), "w", encoding="utf-8") as f:
        json.dump({"harga": dict((k, v) for k, v in g_arah), "rr": dict(g_rr), "peluang": dict(g_pn),
                   "fundamental": dict(g_f), "hit": hit}, f, ensure_ascii=False, indent=1, default=str)
    print(f"Selesai: {berkas}")
    for nama, s in g_arah + g_rr + g_f:
        if s:
            print(f"  {nama:22} n={s['n']:5} rata {100 * s['rata']:+6.1f}% menang {100 * s['menang']:4.0f}% "
                  f"vs semua {100 * (s['lebih'] or 0):+5.1f}% risk {100 * s['mae']:+6.1f}% reward {100 * s['mfe']:+6.1f}% "
                  f"median vs semua {100 * (s['lebih_med'] or 0):+5.1f}%")


if __name__ == "__main__":
    main()
