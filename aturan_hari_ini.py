"""DAFTAR ATURAN HARI INI (pengguna 22 Des 2026: "beri saran tiap hari harus beli apa dan jual apa dg alasan jelas dan logik").

Bukan saran pribadi: daftar ini hanya memakai aturan yang LOLOS uji mundur, dengan alasan per saham dan kekuatan buktinya.
  1. Gabungan "Mercy harga bemo" + fundamental kuat (bukti terkuat, sampel kecil)      -> beli bertahap, pegang 6-12 bulan
  2. Fundamental kuat (skor >= 4)                                                       -> beli bertahap, pegang 6-12 bulan
  3. Rebound: jenuh jual kuat + skor pendukung >= 2                                     -> jangka 10 hari (bukti lebih lemah)
  4. Fundamental lemah (skor < 0)                                                       -> hindari / pertimbangkan jual (RISIKO ambruk,
                                                                                           rata-rata tidak lebih buruk)
  0. Sehari sesudah lonjakan (naik >= 7%, volume >= 5x; lonjakan.py)                    -> jangan membeli di harga buka besok (bukti paling akurat)
  5. Lonjakan gorengan 5 hari terakhir (>= +30%, volume >= 5x)                          -> hindari mengejar
Perubahan sejak hari bursa sebelumnya dari arsip satu berkas per hari (`arsip_aturan/<tgl>.json`, ditulis awan saja;
laptop menulis ke hasil/arsip_aturan_lokal agar git pull tidak bentrok). Halaman: hasil/aturan.html.
Alat belajar, bukan nasihat investasi.
"""
import glob
import html
import json
import os
import statistics
from datetime import date

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
e = html.escape


def data_jelajah():
    s = open(os.path.join(HASIL, "emiten", "index.html"), encoding="utf-8").read()
    a = s.index("var DATA=") + 9
    return json.loads(s[a:s.index(";</script>", a)])


def baca_json(p, bawaan=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return bawaan


def cache_terbaru():
    xs = sorted(d for d in glob.glob(os.path.join(FOLDER, "cache", "20*")) if os.path.exists(os.path.join(d, "IHSG_15th.json")))
    def akhir(d):
        try:
            return json.load(open(os.path.join(d, "IHSG_15th.json")))[-1]["t"]
        except Exception:
            return ""
    return max(xs, key=lambda d: (akhir(d), d)) if xs else None


def lonjakan(cache, nama):
    """Saham yang dalam 5 hari bursa terakhir naik >= 30% dengan volume rata-rata 5 hari >= 5x biasa (aturan pola.gorengan)."""
    out = []
    for p in glob.glob(os.path.join(cache, "*_15th.json")):
        k = os.path.basename(p)[:-10]
        if k == "IHSG":
            continue
        try:
            b = [x for x in json.load(open(p)) if x.get("c")]
        except Exception:
            continue
        if len(b) < 70:
            continue
        c = [x["c"] for x in b]; v = [x.get("v") or 0 for x in b]
        for i in range(len(b) - 5, len(b)):          # kejadian di salah satu dari 5 hari terakhir
            if c[i - 5] <= 50 or c[i] / c[i - 5] - 1 < 0.30:
                continue
            v5 = sum(v[i - 4:i + 1]) / 5; v60 = sum(v[i - 65:i - 5]) / 60
            nilai5 = sum(v[j] * c[j] for j in range(i - 4, i + 1)) / 5
            if v60 and v5 >= 5 * v60 and nilai5 >= 1e9:
                out.append({"k": k, "n": nama.get(k, ""), "t": b[i]["t"], "naik5": c[i] / c[i - 5] - 1, "kali": v5 / v60,
                            "h": c[-1], "nilai": nilai5, "sejak": c[-1] / c[i] - 1})
                break
    return sorted(out, key=lambda x: -x["naik5"])


def poin_teratas(fr, tanda, n=2):
    xs = [(p, a) for p, a in (fr or []) if (p > 0 if tanda > 0 else p < 0)]
    xs.sort(key=lambda z: -abs(z[0]))
    return [f"{a} ({'+' if p > 0 else '−'}{abs(p)})" for p, a in xs[:n]]


def angka(x, d=0):
    return f"{x:,.{d}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def pc(x, d=1, tanda=True):
    if x is None:
        return "–"
    return (f"{x:+.{d}f}" if tanda else f"{x:.{d}f}").replace(".", ",").replace("-", "−") + "%"


def main():
    D = data_jelajah()
    rinci = baca_json(os.path.join(HASIL, "emiten", "_rincian_fundamental.json"), {})
    ub = baca_json(os.path.join(HASIL, "uji_backtest.json"), {}) or {}
    pola = baca_json(os.path.join(HASIL, "pola.json"), {}) or {}
    cache = cache_terbaru()
    nama = {d["k"]: d["n"] for d in D}
    try:
        import csv
        with open(os.path.join(FOLDER, "daftar_emiten.csv"), encoding="utf-8") as f:
            for r in csv.DictReader(f):
                nama.setdefault(r["kode"], r["nama"])
    except Exception:
        pass
    tgl = json.load(open(os.path.join(cache, "IHSG_15th.json")))[-1]["t"] if cache else date.today().isoformat()
    likuid = [d for d in D if (d.get("t") or 0) >= 1]          # nilai transaksi >= Rp1 M/hari

    gab = [d for d in likuid if d.get("mk") == "bemo" and d.get("fl") == "kuat"]
    beli = [d for d in likuid if d.get("fl") == "kuat" and d not in gab]
    reb = [d for d in likuid if d.get("rb") == "kuat" and (d.get("rs") or 0) >= 2]
    hindar = [d for d in likuid if d.get("fl") == "lemah"]
    gor = lonjakan(cache, nama) if cache else []
    kode_gor = {g["k"] for g in gor}
    import lonjakan as LJ
    akhir, lj, lj_lalu = LJ.hitung(cache, nama) if cache else (tgl, [], []); kode_lj = {x["k"] for x in lj}
    for xs in (gab, beli, hindar):
        xs.sort(key=lambda d: (-(d.get("fp") or 0), d["k"]))

    # ---------- arsip harian + perubahan
    awan = os.environ.get("GITHUB_ACTIONS") == "true"
    folder_ars = os.path.join(FOLDER, "arsip_aturan") if awan else os.path.join(HASIL, "arsip_aturan_lokal")
    os.makedirs(folder_ars, exist_ok=True)
    kini = {"gabungan": [d["k"] for d in gab], "beli": [d["k"] for d in beli], "rebound": [d["k"] for d in reb],
            "hindari": [d["k"] for d in hindar], "gorengan": [g["k"] for g in gor], "lonjakan": [x["k"] for x in lj]}
    json.dump({"tanggal": tgl, **kini}, open(os.path.join(folder_ars, f"{tgl}.json"), "w", encoding="utf-8"), ensure_ascii=False)
    semua_ars = set(glob.glob(os.path.join(FOLDER, "arsip_aturan", "20*.json"))) | set(glob.glob(os.path.join(HASIL, "arsip_aturan_lokal", "20*.json")))
    lama = sorted((p for p in semua_ars if os.path.basename(p)[:10] < tgl), key=os.path.basename)
    sebelum = baca_json(lama[-1], None) if lama else None

    # ---------- bukti dari uji (angka terbaru bila ada, bila tidak angka uji 18-20 Des)
    s12 = ub.get("sinyal12", {})
    b12, j12 = s12.get("BELI bertahap") or {}, s12.get("JUAL / hindari") or {}
    def ambil(dct, k, bawaan):
        v = dct.get(k)
        return bawaan if v is None else v
    fu = ub.get("fundamental", {})
    fk = next((v for k, v in fu.items() if k.startswith("kuat")), {}) or {}
    fl = next((v for k, v in fu.items() if k.startswith("lemah")), {}) or {}
    bukti_beli = (f"Uji fundamental tahunan (laporan dinilai tiap April, ditahan 12 bulan, {fk.get('n', '±76')} kejadian): median "
                  f"{pc(100 * ambil(fk, 'lebih_med', 0.129))} di atas saham biasa, menang {pc(100 * ambil(fk, 'menang', 0.53), 0, False)}, "
                  f"10% terburuk sempat turun {pc(100 * ambil(fk, 'mae_buruk', -0.36), 0)}. Uji sinyal di 30 tanggal ({b12.get('n', '±164')} kejadian) lebih lemah: "
                  f"median {pc(100 * ambil(b12, 'lebih_med', 0.014))} di atas saham biasa, 10% terburuk {pc(100 * ambil(b12, 'mae_buruk', -0.43), 0)}. "
                  "Keunggulan yang paling konsisten adalah risiko ambruk yang lebih kecil, bukan untung yang pasti lebih besar.")
    bukti_hindar = (f"Uji fundamental tahunan ({fl.get('n', '±323')} kejadian): median {pc(100 * ambil(fl, 'median', -0.07))} (harga sendiri), 10% terburuk "
                    f"{pc(100 * ambil(fl, 'mae_buruk', -0.76), 0)}; rata-ratanya justru {pc(100 * ambil(fl, 'rata', 0.94), 0)} karena beberapa melonjak ratusan persen. "
                    f"Uji sinyal di 30 tanggal: median {pc(100 * ambil(j12, 'lebih_med', 0.074))} di atas saham biasa, tetapi 10% terburuk {pc(100 * ambil(j12, 'mae_buruk', -0.69), 0)}.")
    G = pola.get("G", {})
    jat = [g["jatuh"] for y, d in G.items() if y >= "2021" for uk, g in d.items() if uk != "aktif" and g.get("n", 0) >= 5]
    bukti_gor = (f"Sejak 2021, sesudah lonjakan seperti ini {pc(100 * min(jat), 0, False)}–{pc(100 * max(jat), 0, False)} kejadian jatuh ≥ 20% dalam 60 hari "
                 "(per ukuran saham per tahun).") if jat else "Sesudah lonjakan seperti ini, 50–80% kejadian jatuh ≥ 20% dalam 60 hari."

    # ---------- halaman
    gaya = """<style>.at td,.at th{padding:6px 8px;border-bottom:1px solid #30363d;text-align:right;font-size:13px;vertical-align:top}.at .ki{text-align:left}
.at{border-collapse:collapse;width:100%}.gulir{overflow-x:auto}.pos{color:#3fb950}.neg{color:#f85149}.kun{color:#d29922}.redup{color:#8b949e}
.kotak{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px 16px;margin:14px 0}.kotak h3{margin:0 0 6px;font-size:18px}
.bukti{font-size:13px;color:#c9d1d9;background:#0d1117;border-left:3px solid #30363d;padding:6px 10px;margin:6px 0 10px}
.cip{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12px;border:1px solid #30363d;margin:1px}.baru{color:#3fb950;border-color:#3fb950}
.keluar{color:#f85149;border-color:#f85149}.ringkas{display:flex;flex-wrap:wrap;gap:8px}.ringkas div{background:#0d1117;border:1px solid #30363d;
border-radius:8px;padding:8px 12px;min-width:120px}.ringkas b{font-size:22px;display:block}
@media(max-width:640px){.at tr:first-child{display:none}.at tr{display:block;border-bottom:1px solid #30363d;padding:6px 0}
.at td{display:inline-block;border:0;padding:2px 10px 2px 0;text-align:left}.at td.ki{display:block}
.at td[data-l]::before{content:attr(data-l) " ";color:#8b949e;font-size:11px}}</style>"""
    o = [gaya, '<nav><a href="index.html">&#8962; beranda</a> · <a href="petunjuk.html">cara pakai</a> · <a href="emiten/index.html">semua saham</a> · <a href="rapor.html">rapor ramalan</a></nav>',
         f'<h2 style="font-size:24px;margin:8px 0">Daftar aturan hari ini · {e(tgl)}</h2>',
         '<p class="redup">Daftar menurut aturan, <b>bukan perintah beli atau jual</b>. Uji terbaru: tidak ada daftar di sini yang terbukti lebih untung sesudah biaya; bisnis kuat hanya lebih jarang jatuh dalam. Hanya saham likuid (transaksi ≥ Rp1 M/hari). Ini keluaran aturan yang sama untuk semua saham, '
         '<b>bukan saran pribadi</b>: modal, tujuan dan risiko yang sanggup Anda tanggung tidak diketahui alat ini.</p>']
    o.append('<div class="ringkas">' + "".join(f'<div><b>{len(x)}</b>{nm}</div>' for x, nm in
             ((gab, "gabungan terbaik"), (beli, "bisnis kuat"), (reb, "rebound 10 hari"), (hindar, "risiko tinggi"), (gor, "lonjakan gorengan"), (lj, "baru melonjak"))) + '</div>')

    # perubahan
    if sebelum:
        o.append(f'<div class="kotak"><h3>Berubah sejak {e(sebelum["tanggal"])}</h3>')
        ada = False
        for kk, nm in (("gabungan", "Gabungan terbaik"), ("beli", "Bisnis kuat"), ("rebound", "Rebound 10 hari"), ("hindari", "Risiko tinggi"), ("gorengan", "Lonjakan gorengan")):
            masuk = [k for k in kini[kk] if k not in sebelum.get(kk, [])]
            keluar = [k for k in sebelum.get(kk, []) if k not in kini[kk]]
            if masuk or keluar:
                ada = True
                o.append(f'<p><b>{nm}:</b> ' + " ".join(f'<a class="cip baru" href="emiten/{e(k)}.html">+ {e(k)}</a>' for k in masuk)
                         + " ".join(f'<a class="cip keluar" href="emiten/{e(k)}.html">− {e(k)}</a>' for k in keluar) + '</p>')
        if not ada:
            o.append('<p class="redup">Tidak ada yang berubah. Wajar: aturan yang teruji memakai laporan keuangan, jadi daftar biasanya berubah saat laporan kuartal baru keluar.</p>')
        o.append('<p class="redup">Saham keluar dari daftar = alasan awalnya hilang (mis. skor turun sesudah laporan baru). Aturan keluar ini belum diuji terpisah.</p></div>')

    o.append('<div class="kotak"><h3>Cara memakai</h3><ol style="margin:4px 0 0 18px;padding:0">'
             '<li><b>Jangka</b>: uji memakai pegangan 12 bulan, jadi ini bukan untuk jual-beli harian. Membeli bertahap meredam ayunan, tetapi di <a href="paket.html">uji paket lengkap</a> tidak menaikkan hasil.</li>'
             '<li><b>Keluar</b>: untuk saham yang dibeli di atas MA200, menjual saat tutup di bawah MA200 adalah satu-satunya aturan keluar yang membantu di semua ujian 3 dan 6 bulan. Target untung +20% justru menurunkan hasil.</li>'
             '<li><b>Batas bukti</b>: dibanding saham acak pada masa yang sama, fundamental kuat belum terbukti untung lebih besar; yang terlihat adalah kasus rugi besar yang lebih ringan (sejak April 2025, sampel sedikit).</li>'
             '<li><b>Latih dulu</b> dengan uang pura-pura di <a href="latihan.html">Latihan trading</a>.</li>'
             '<li><b>Ukuran</b>: jangan melebihi kolom "Mudah keluar" (perkiraan nilai yang bisa dijual dalam 3 hari tanpa merusak harga), dan sebar ke beberapa saham/sektor.</li>'
             '<li><b>Batas rugi dan target</b>: hitung di halaman Rencana (tautan tiap saham): peluang target dulu atau stop dulu, biaya dan jumlah lot.</li>'
             '<li><b>Tinjau</b> saat laporan kuartal keluar: bila saham keluar dari daftar, alasan awalnya hilang.</li>'
             '<li>Jual-beli tiap hari tidak dianjurkan oleh hasil uji: tanda harian hampir tidak meramal dan biaya ±0,4% per putaran.</li></ol></div>')

    def tabel(xs, jenis):
        if not xs:
            return '<p class="redup">Tidak ada saham yang memenuhi hari ini.</p>'
        r = ['<div class="gulir"><table class="at"><tr><th class="ki">Saham</th><th>Harga</th><th class="ki">Alasan menurut aturan</th>'
             '<th>Skor</th><th>vs MA200</th><th>Dividen</th><th>Mudah keluar (3 hari)</th><th class="ki">Perhatikan</th></tr>']
        for d in xs:
            fr = (rinci.get(d["k"]) or {}).get("fr") if isinstance(rinci.get(d["k"]), dict) else rinci.get(d["k"])
            if jenis == "hindar":
                al = poin_teratas(fr, -1, 3) or ["skor laporan keuangan negatif"]
            else:
                al = poin_teratas(fr, 1, 3)
            if jenis == "gab":
                al = [f"murah terhadap nilai wajar (margin aman {d.get('ma')}%) dan bermutu"] + al
            if jenis == "reb":
                al = [f"jatuh jauh di bawah rata-rata 20 hari ({angka(d.get('rz') or 0, 1)} σ), skor pendukung {d.get('rs')} dari 3"]
            catat = []
            if d["k"] in kode_lj:
                catat.append('<span class="neg">baru melonjak: jangan beli di harga buka besok</span>')
            if d["k"] in kode_gor:
                catat.append('<span class="kun">baru melonjak seperti gorengan</span>')
            if jenis != "reb" and d.get("rb") in ("kuat", "jenuh"):
                catat.append("sedang jenuh jual (harga jatuh cepat)")
            if d.get("ff") is not None and d["ff"] < 15:
                catat.append(f'<span class="neg">free float hanya {angka(d["ff"], 1)}%</span>')
            if d.get("kd") == "rapuh":
                catat.append('<span class="kun">ruang gerak keuangan lebih sempit dari industrinya</span>')
            if (d.get("tr") or 0) < -40:
                catat.append("jauh di bawah MA200")
            if d.get("lk") and d["lk"] != "likuid":
                catat.append(f"keluar: {e(str(d['lk']))}")
            r.append(f'<tr><td class="ki"><a href="emiten/{e(d["k"])}.html"><b>{e(d["k"])}</b></a><br><span class="redup" style="font-size:12px">{e(d["n"][:28])}<br>{e(d.get("g") or "")}</span></td>'
                     f'<td data-l="Harga">{angka(d["h"])}</td><td class="ki" style="font-size:12px">{"<br>".join(e(a) for a in al)}</td>'
                     f'<td data-l="Skor">{"+" if (d.get("fp") or 0) > 0 else ""}{d.get("fp")}</td><td data-l="vs MA200" class="{"pos" if (d.get("tr") or 0) > 0 else "neg"}">{pc(d.get("tr"), 0)}</td>'
                     f'<td data-l="Dividen">{pc(d.get("y"), 1, False) if d.get("y") is not None else "–"}</td><td data-l="Mudah keluar">{"Rp" + angka((d.get("kl") or 0) / 1000, 1) + " M" if d.get("kl") else "–"}</td>'
                     f'<td class="ki" style="font-size:12px">{"<br>".join(catat)}<br><a href="rencana.html#{e(d["k"])}">rencana</a></td></tr>')
        r.append('</table></div>')
        return "".join(r)

    o.append(LJ.bagian(lj, lj_lalu, akhir, e, angka))
    if cache:
        o.append(LJ.bagian_calon(cache, nama, e))
    o.append('<div class="kotak"><h3>1. Gabungan terbaik: bermutu + murah + fundamental kuat</h3>'
             '<div class="bukti"><b>Bukti:</b> di uji (laporan 2022–2025, mulai April 2023) golongan ini 12 bulan kemudian rata-rata +31% di atas saham biasa, '
             'menang 83%, <b>tetapi hanya ±10 saham</b> dan sebagian hasil dari beberapa saham yang naik ratusan persen. Bukti terkuat, sampel terkecil.</div>'
             + tabel(gab, "gab") + '</div>')
    o.append('<div class="kotak"><h3>2. Bisnis kuat: skor fundamental ≥ +4 (bukan perintah beli)</h3>'
             f'<div class="bukti"><b>Bukti:</b> {e(bukti_beli)} Aturan ini memakai laporan keuangan per industri; harga tidak ikut menentukan '
             '(versi yang memakai harga gagal di uji). Diurutkan dari skor tertinggi.</div>' + tabel(beli, "beli") + '</div>')
    o.append('<div class="kotak"><h3>3. Rebound teknikal 10 hari (jenuh jual kuat + skor pendukung ≥ 2)</h3>'
             '<div class="bukti"><b>Bukti lebih lemah:</b> 10 hari sesudahnya rata-rata +0,9–1,2% di atas saham biasa (menang ±54%), sebelum biaya ±0,4%. '
             'Saringannya dipilih sambil melihat dua periode, jadi bukti bersihnya menunggu rapor nyata harian (halaman Rebound). Jangka pendek, bukan untuk dipegang.</div>'
             + tabel(reb, "reb") + '</div>')
    o.append('<div class="kotak"><h3>4. Risiko tinggi: skor fundamental &lt; 0</h3>'
             f'<div class="bukti"><b>Bukti:</b> {e(bukti_hindar)} Jadi alasannya <b>menghindari kerugian besar</b>, bukan karena harganya pasti turun.</div>'
             + tabel(hindar, "hindar") + '</div>')
    # gorengan
    o.append('<div class="kotak"><h3>5. Lonjakan gorengan 5 hari terakhir: hindari mengejar</h3>'
             f'<div class="bukti"><b>Bukti:</b> {e(bukti_gor)} Ukurannya: naik ≥ 30% dalam 5 hari dengan volume ≥ 5 kali biasa (transaksi ≥ Rp1 M/hari).</div>')
    if gor:
        o.append('<div class="gulir"><table class="at"><tr><th class="ki">Saham</th><th>Tanggal</th><th>Naik 5 hari</th><th>Volume</th><th>Sejak itu</th><th>Harga</th></tr>'
                 + "".join(f'<tr><td class="ki"><b>{e(g["k"])}</b><br><span class="redup" style="font-size:12px">{e(g["n"][:28])}</span></td><td>{e(g["t"])}</td>'
                           f'<td class="pos">{pc(100 * g["naik5"], 0)}</td><td>{angka(g["kali"], 0)}x</td><td class="{"pos" if g["sejak"] >= 0 else "neg"}">{pc(100 * g["sejak"], 0)}</td>'
                           f'<td>{angka(g["h"])}</td></tr>' for g in gor) + '</table></div>')
    else:
        o.append('<p class="redup">Tidak ada lonjakan seperti itu dalam 5 hari terakhir.</p>')
    o.append('</div>')
    o.append('<p class="redup">Alat belajar, bukan nasihat investasi. Saya (program ini) bukan penasihat berlisensi; daftar ini keluaran aturan dan data Yahoo '
             'yang bisa terlambat atau salah. Cocokkan dengan laporan resmi emiten.</p>')
    import ringkasan as RK
    with open(os.path.join(HASIL, "aturan.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Daftar aturan hari ini", "".join(o)))
    print(f"Daftar aturan {tgl}: gabungan {len(gab)}, beli {len(beli)}, rebound {len(reb)}, hindari {len(hindar)}, gorengan {len(gor)}, baru melonjak {len(lj)} (dinilai {len(lj_lalu)}).")


if __name__ == "__main__":
    main()
