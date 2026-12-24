"""
DASBOR KARTU (pengguna 22 Des 2026, contoh tampilan aplikasi lain: "sepertinya bagus untuk mudah dicerna di kartu saham").
Kotak ringkas di kepala tiap kartu (<!--DASBOR-->): keputusan aturan + seberapa teruji, bisnis, kondisi harga (MA20/50/200,
gejolak), arah 3 bulan, transaksi hari ini, tanda pendek. Hanya MERANGKUM angka yang sudah dihitung modul lain (data jelajah
+ harga cache), tidak ada skor baru. Sengaja TANPA "confidence x/10": alat ini tidak punya angka keyakinan yang teruji.
Jalan paling akhir (sesudah grafik_sinyal.py). Alat belajar, bukan nasihat investasi.
"""
import json
import math
import os

import ringkasan as RK
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
EMITEN = os.path.join(FOLDER, "hasil", "emiten")
H, M, K, B, A = "#3fb950", "#f85149", "#d29922", "#58a6ff", "#8b949e"
WARNA_SG = {"BELI bertahap": H, "TAHAN / tunggu": K, "JUAL / hindari": M}
TERUJI = {"BELI bertahap": "Dalam uji sejak April 2025, 18% saham kelompok ini rugi lebih dari 30% setelah setahun (semua saham likuid 36%). Belum terbukti untungnya lebih besar.",
          "TAHAN / tunggu": "Dalam uji, kelompok ini setara saham biasa.",
          "JUAL / hindari": "Di uji mundur, 1 dari 10 saham kelompok ini ambruk ±80% dalam setahun. Ini peringatan risiko, bukan ramalan turun."}
GAYA = """<style>.dsb{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin:12px 0}.dsb .ku{grid-column:1/-1}
.dsb>div{background:var(--kotak);border:1px solid var(--garis);border-radius:12px;padding:11px 13px;min-width:0}
.dsb h5{margin:0 0 6px;font-size:13px;color:#c9d1d9;display:flex;justify-content:space-between;gap:6px;align-items:center}
.dsb h5 a{font-size:11px;color:#58a6ff;text-decoration:none;font-weight:400;white-space:nowrap}
.dsb .lbl{font-size:11px;font-weight:700;border-radius:10px;padding:1px 8px;border:1px solid;white-space:nowrap}
.dsb .br{display:flex;justify-content:space-between;gap:8px;font-size:12.5px;padding:3px 0;border-bottom:1px solid #262c36}.dsb .br:last-child{border:0}
.dsb .br span:first-child{color:#8b949e}.dsb .ub{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:4px 0 6px}
.dsb .ub div{background:#0d1117;border-radius:8px;padding:5px 7px}.dsb .ub span{display:block;font-size:10px;color:#8b949e}.dsb .ub b{font-size:14px}
.dsb .ck{display:flex;flex-wrap:wrap;gap:5px}.dsb .ck span{font-size:11.5px;border-radius:12px;padding:2px 8px;background:#0d1117}
.dsb .besar{font-size:22px;font-weight:800;letter-spacing:.5px}.dsb p{margin:4px 0;font-size:12.5px}
@media (max-width:560px){.dsb{grid-template-columns:1fr}.dsb .ub{grid-template-columns:repeat(2,1fr)}}</style>"""


def rp(v):
    return "–" if v is None else "Rp" + RK.ribu(v)


def pc(v, d=1):
    return "–" if v is None else f"{v:+.{d}f}%".replace(".", ",").replace("-", "−")


def lbl(teks, w):
    return f'<span class="lbl" style="color:{w};border-color:{w}">{teks}</span>'


def br(a, b):
    return f'<div class="br"><span>{a}</span><span>{b}</span></div>'


def rincian(fp, fr):
    """Dari mana skor itu: poin plus/minus per alasan + penggaris lemah/netral/baik/kuat."""
    if fp is None or not fr:
        return ""
    x = max(0, min(100, 100 * (fp + 6) / 12))
    garis = (f'<div style="position:relative;height:8px;border-radius:4px;margin:8px 0 2px;background:linear-gradient(90deg,{M} 0 50%,{A} 50% 66.7%,{H} 66.7% 83.3%,#2ea043 83.3%)">'
             f'<i style="position:absolute;left:calc({x:.1f}% - 6px);top:-3px;width:12px;height:12px;border-radius:50%;background:#e6edf3;border:2px solid #0d1117"></i></div>'
             '<div style="display:flex;font-size:10px;color:#8b949e"><span style="width:50%">lemah (&lt; 0)</span><span style="width:16.7%">netral</span>'
             '<span style="width:16.7%">baik</span><span>kuat ≥ 4</span></div>')
    isi = sorted((x for x in fr if x[0]), key=lambda x: -x[0])
    nol = [x[1] for x in fr if not x[0] and not x[1].startswith("(laporan")]
    baris = "".join(f'<div class="br"><span>{RK.e(t)}</span><b style="color:{H if p > 0 else M}">{p:+d}</b></div>' for p, t in isi)
    return (garis + f'<details style="margin:4px 0"><summary style="cursor:pointer;color:#58a6ff;font-size:12px">{fp:+d} dari mana?</summary>'
            + (baris or '<p class="redup">Tidak ada poin plus atau minus.</p>')
            + (f'<p class="redup">Tidak menambah atau mengurangi: {RK.e("; ".join(nol))}.</p>' if nol else "")
            + '<p class="redup">Tiap hal yang bagus +1, yang buruk −1 (rugi bersih −2). Hanya golongan kuat (+4 ke atas) yang di uji mundur mengalahkan saham biasa.</p></details>')


def ukur(b):
    c = [x["c"] for x in b]
    ma = lambda n: sum(c[-n:]) / n if len(c) >= n else None
    r = [math.log(c[i] / c[i - 1]) for i in range(len(c) - 60, len(c)) if c[i - 1]]
    m = sum(r) / len(r)
    sig = math.sqrt(sum((x - m) ** 2 for x in r) / (len(r) - 1))
    v20 = [x["v"] or 0 for x in b[-21:-1]]
    return {"c": c[-1], "ma20": ma(20), "ma50": ma(50), "ma200": ma(200), "sig": 100 * sig,
            "v": b[-1]["v"] or 0, "v20": sum(v20) / len(v20), "t": b[-1]["t"]}


def kotak(d, u):
    sg = d.get("sg") or "TAHAN / tunggu"
    w = WARNA_SG.get(sg, K)
    keputusan = (f'<div class="ku" style="border-left:4px solid {w}"><h5>Penilaian menurut aturan alat {lbl("bukan nasihat", A)}</h5>'
                 f'<div class="besar" style="color:{w}">{sg}</div><p>Karena {d.get("sa") or "-"}.</p>'
                 f'<p class="redup">{TERUJI.get(sg, "")} <a href="#grafik-sinyal">Lihat grafik dan sinyalnya</a></p></div>')
    # bisnis
    fl = d.get("fl") or "-"
    wf = {"kuat": H, "baik": H, "netral": A, "lemah": M}.get(fl, A)
    mk = {"bemo": ("🏷 Mercy harga bemo (bermutu + murah)", H), "mercy": ("bermutu, harganya tidak murah", A),
          "murah": ("murah tanpa mutu: awas jebakan", K)}.get(d.get("mk"))
    bisnis = (f'<div><h5>Bisnis (fundamental) {lbl(fl.upper(), wf)}</h5>'
              + br("Skor laporan + arah laba", "–" if d.get("fp") is None else f'<b>{d["fp"]:+d}</b> dari −6 sampai +6')
              + rincian(d.get("fp"), d.get("fr"))
              + br("ROE", "–" if d.get("roe") is None else f'{d["roe"]:.1f}%'.replace(".", ","))
              + br("PER · P/BV", ("–" if d.get("per") is None else f'{d["per"]:.1f}x'.replace(".", ",")) + " · " + ("–" if d.get("pbv") is None else f'{d["pbv"]:.2f}x'.replace(".", ",")))
              + br("Dividen setahun", "–" if not d.get("y") else f'{d["y"]:.1f}%'.replace(".", ","))
              + (br("Nilai wajar", f'{rp(d.get("mw"))} (<span style="color:{mk[1]}">{mk[0]}</span>)') if mk else "") + "</div>")
    # kondisi harga
    c = u["c"]
    cek = [("Harga > MA20", u["ma20"] and c > u["ma20"]), ("Harga > MA50", u["ma50"] and c > u["ma50"]),
           ("Harga > MA200", u["ma200"] and c > u["ma200"]), ("MA50 > MA200", u["ma50"] and u["ma200"] and u["ma50"] > u["ma200"])]
    n = sum(1 for _, v in cek if v)
    keadaan = ("NAIK", H) if n == 4 else ("TURUN", M) if n == 0 else ("CAMPUR", K)
    gj = ("rendah", H) if u["sig"] < 2 else ("sedang", K) if u["sig"] < 4 else ("tinggi", M)
    ub = "".join(f'<div><span>{a}</span><b>{"–" if v is None else RK.ribu(v)}</b></div>' for a, v in
                 (("Harga", c), ("MA20", u["ma20"]), ("MA50", u["ma50"]), ("MA200", u["ma200"])))
    harga = (f'<div><h5>Kondisi harga {lbl(keadaan[0], keadaan[1])}</h5><div class="ub">{ub}</div><div class="ck">'
             + "".join(f'<span style="color:{H if v else M}">{"✓" if v else "✗"} {a}</span>' for a, v in cek)
             + f'<span style="color:{gj[1]}">Gejolak {gj[0]} ({u["sig"]:.1f}%/hari)</span>'.replace(".", ",", 1) + "</div></div>")
    # arah 3 bulan
    ha = d.get("ha") or "-"
    wa = {"cenderung naik": B, "cenderung turun": M}.get(ha, A)
    arah = (f'<div><h5>Arah 3 bulan {lbl(ha.upper(), wa)}</h5>'
            + br("Peluang skenario naik", "–" if d.get("pn") is None else f'{d["pn"]}%')
            + br("Target naik", pc(d.get("up")))
            + f'<p class="redup">{d.get("wk") or ""}</p><p class="redup">Di uji mundur, arah 3 bulan hampir setara tebakan; dipakai hanya untuk cara masuk.</p></div>')
    # skor baru: perkiraan jangka pendek dibanding saham biasa (hanya saham likuid)
    skor = ""
    if d.get("nb"):
        S = {"A": ("cenderung unggul", H), "B": ("cenderung tertinggal", M), "-": ("tengah", A)}
        skor = ('<div><h5><a href="../skor_baru.html">Dibanding saham lain</a></h5>'
                + "".join(br(f"{h} hari", f'<b style="color:{S[x][1]}">{S[x][0]}</b>') for h, x in zip((1, 5, 20), d["nb"]))
                + f'<p class="redup">Skor baru, penutupan {d["nb_t"]}. Di uji 2019–2026 benar 53–57% (tebakan 47–50%). Unggul = lebih baik dari saham biasa, '
                  'bukan pasti naik; keunggulannya di bawah biaya jual-beli.</p></div>')
    # hari ini
    rasio = u["v"] / u["v20"] if u["v20"] else None
    ramai = ("SEPI", A) if rasio is not None and rasio < 0.5 else ("RAMAI", B) if rasio is not None and rasio >= 2 else ("BIASA", A)
    kl = d.get("kl")
    hari = (f'<div><h5>Transaksi {u["t"]:%d-%m-%Y} {lbl(ramai[0], ramai[1])}</h5>'
            + br("Volume hari itu", f'{RK.ribu(u["v"] / 100)} lot')
            + br("Rata-rata 20 hari", f'{RK.ribu(u["v20"] / 100)} lot' + ("" if rasio is None else f' ({rasio:.1f}x)'.replace(".", ",")))
            + br("Nilai transaksi/hari", "–" if d.get("t") is None else f'Rp{d["t"]:.1f} M'.replace(".", ","))
            + br('<a href="#keluar">Bisa keluar tanpa merusak harga</a>', "–" if kl is None else (f"≤ Rp{kl / 1000:.1f} M".replace(".", ",") if kl >= 1000 else f"≤ Rp{kl:,.0f} jt".replace(",", "."))) + "</div>")
    # tanda jangka pendek
    tanda = []
    for n_, m_, a_, t_, h_ in ((50, d.get("m5"), d.get("a5"), d.get("t5"), d.get("n5")), (200, d.get("m2"), d.get("a2"), d.get("t2"), d.get("n2"))):
        if m_ is None:
            continue
        atas = m_ > 0
        if h_ is not None and h_ <= 5:
            tanda.append((f'Tembus {"naik" if atas else "turun"} MA{n_} ' + ("hari ini" if h_ == 0 else f"{h_} hari lalu"), H if atas else M, "#tembus"))
        if a_:
            tanda.append((f'Bisa tembus {"turun" if atas else "naik"} MA{n_}' + ("" if a_[1] == "D" else f" ±{a_[1]} hari"), K, "#tembus"))
    bq = d.get("bq")
    if bq:
        tanda.append(("Bollinger sedang menyempit (harga diam, pita sempit)" if bq == "sempit" else
                      f"Bollinger menyempit lalu tembus {bq} " + (f"{d['bh']} hari lalu" if d.get("bh") else "hari ini"),
                      K if bq == "sempit" else H if bq == "atas" else M, "#grafik-sinyal"))
    rb = d.get("rb")
    if rb:
        tanda.append(({"kuat": f"Jenuh jual kuat (skor pendukung {d.get('rs')}/3)", "jenuh": "Jenuh jual", "beli": "Jenuh beli jangka pendek"}[rb],
                      "#bc8cff" if rb != "beli" else "#f0883e", "#rebound"))
    pendek = ('<div class="ku"><h5>Tanda jangka pendek <a href="#grafik-sinyal">grafik</a></h5>'
              + ("".join(f'<div class="br"><a href="{h}" style="color:{w};text-decoration:none">● {t}</a></div>' for t, w, h in tanda)
                 or '<p class="redup">Tidak ada tanda tembus MA atau jenuh jual/beli saat ini.</p>')
              + '<p class="redup">Tanda pendek hampir tidak meramal; baca keterangannya di kotak masing-masing.</p></div>')
    return (f'{GAYA}<div class="dsb" id="dasbor">{keputusan}{bisnis}{harga}{arah}{skor}{hari}{pendek}</div>')


def main():
    cache = U.folder_cache()
    with open(os.path.join(EMITEN, "index.html"), encoding="utf-8") as f:
        s = f.read()
    a = s.index("<script>var DATA=") + len("<script>var DATA=")
    data = {d["k"]: d for d in json.loads(s[a:s.index(";</script>", a)])}
    try:
        with open(os.path.join(EMITEN, "_rincian_fundamental.json"), encoding="utf-8") as f:
            for k, v in json.load(f).items():
                if k in data:
                    data[k]["fr"] = v
    except OSError:
        pass
    try:
        with open(os.path.join(os.path.dirname(EMITEN), "skor_baru_label.json"), encoding="utf-8") as f:
            nb = json.load(f)
        for k, v in nb["l"].items():
            if k in data:
                data[k].update(nb=v, nb_t=nb["t"])
    except (OSError, ValueError):
        pass
    n = 0
    for k, d in data.items():
        p = os.path.join(EMITEN, k + ".html")
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            isi = f.read()
        if "<!--DASBOR-->" not in isi:
            continue
        try:
            kotak_ = kotak(d, ukur([x for x in U.muat(cache, k) if x["c"]]))
        except Exception as ex:
            print(f"  dasbor {k} gagal: {ex}")
            kotak_ = ""
        with open(p, "w", encoding="utf-8") as f:
            f.write(isi.replace("<!--DASBOR-->", kotak_))
        n += bool(kotak_)
    print(f"Dasbor ditempel ke {n} kartu.")


if __name__ == "__main__":
    main()
