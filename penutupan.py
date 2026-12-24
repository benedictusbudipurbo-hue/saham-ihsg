"""
DAFTAR PENUTUPAN: hasil semua saham tiap penutupan bursa + filter (pengguna 21 Des 2026: "buat list hasil semua saham
dg filter tiap penutupan bursa", "jangan overwritten hasil hari sebelumnya").

Satu berkas per hari bursa: arsip_penutupan/<tanggal>.json (di repo, ditulis awan). ATURAN KUNCI:
  - "final" = harganya diunduh sesudah 16:45 WIB hari itu (atau hari berikutnya) DAN data Yahoo sudah lengkap. Berkas final TIDAK
    PERNAH ditulis ulang, juga bila program dijalankan lagi atau rumus berubah.
  - Berkas belum final (dijalankan saat bursa buka, atau data Yahoo belum lengkap) boleh dilengkapi, labelnya tetap dibawa.
  - Berkas final tanpa label (langkah lain gagal) hanya boleh DITAMBAH label selama masih hari bursa terakhir.
Harga BACKFILL hari sebelum 21 Des 2026 dihitung dari data harga; sinyal/label hari-hari itu tidak pernah dicatat, jadi
dikosongkan (menghitungnya sekarang = memakai laporan keuangan yang waktu itu belum tentu ada).
Di laptop arsip ditulis ke hasil/arsip_penutupan_lokal supaya tidak bentrok dengan arsip awan saat git pull.
Alat belajar, bukan nasihat investasi.
"""
import csv
import label_halus as LH
import json
import math
import os
from datetime import datetime, timedelta, timezone

import rencana as RC
import ringkasan as RK
import uji_backtest as U

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
ARSIP = os.path.join(FOLDER, "arsip_penutupan")
TULIS = ARSIP if os.environ.get("GITHUB_ACTIONS") else os.path.join(HASIL, "arsip_penutupan_lokal")
MUNDUR = 60                 # hari bursa yang diisi balik saat arsip masih kosong
LENGKAP = 0.85              # porsi saham bertransaksi (dibanding median) supaya hari terakhir dianggap lengkap
WIB = timezone(timedelta(hours=7))
KOLOM = ["k", "h", "d", "t", "vr", "w", "m", "dp", "dr", "ma", "e", "tk", "s", "sg", "fl", "ha", "mk", "rb", "ub", "kc", "m5", "a5", "t5", "n5", "a2", "t2", "n2",
         "nb"]              # nb = skor_baru.py: 3 huruf A (cenderung unggul) / B (cenderung tertinggal) / - untuk 1, 5, 20 hari (sejak 23 Des 2026)
BARU = KOLOM[19:27]        # kolom yang ditambahkan sesudah 60 arsip pertama dikunci
LABEL = KOLOM[11:18] + ["nb"]


def bulat(v, n=1):
    return None if v is None else round(v, n)


def hitung(bar, i):
    """Angka harga saham pada bar ke-i, hanya dari bar <= i."""
    c = bar[i]["c"]
    lalu = lambda n: 100 * (c / bar[i - n]["c"] - 1) if i >= n else None
    v20 = [x["v"] or 0 for x in bar[max(0, i - 20):i]]
    rata = sum(v20) / len(v20) if len(v20) >= 10 else 0
    vr = (bar[i]["v"] or 0) / rata if rata else None
    e = ""
    dp = dr = ma = None
    if i >= 200:
        th = bar[max(0, i - 249):i]
        hi, lo = max(x["h"] or x["c"] for x in th), min(x["l"] or x["c"] for x in th)
        if hi > lo:
            e += "T" if c > hi else "R" if c < lo else ""
        dp, dr = 100 * (c / max(hi, c) - 1), 100 * (c / min(lo, c) - 1) if min(lo, c) else None
        m0 = sum(x["c"] for x in bar[i - 199:i + 1]) / 200
        m1 = sum(x["c"] for x in bar[i - 200:i]) / 200
        ma = 100 * (c / m0 - 1)
        if c > m0 and bar[i - 1]["c"] <= m1:
            e += "N"
        elif c < m0 and bar[i - 1]["c"] >= m1:
            e += "U"
    if vr is not None and vr >= 3:
        e += "V"
    return {"h": c, "d": bulat(lalu(1), 2), "t": round(c * (bar[i]["v"] or 0) / 1e6), "vr": bulat(vr), "w": bulat(lalu(5)),
            "m": bulat(lalu(21)), "dp": bulat(dp), "dr": bulat(dr), "ma": bulat(ma), "e": e}


def kecenderungan(bar, i):
    """Dua huruf: arah 1 bulan (20 hari) dan 3 bulan (60 hari) sampai bar ke-i. N naik, T turun, S sideways, ? tidak dinilai.
    Ukurannya gerak harga dibanding gejolak harian saham itu sendiri: > +0,5 / < -0,5 x gejolak x akar(hari).
    Diuji 21 Des 2026 (ambang tidak disetel): TIDAK meramal arah berikutnya, jadi hanya gambaran keadaan sekarang."""
    if i < 60:
        return "??"
    c = [math.log(x["c"]) for x in bar[i - 60:i + 1]]
    r = [c[j] - c[j - 1] for j in range(1, 61)]
    m = sum(r) / 60
    s = math.sqrt(sum((x - m) ** 2 for x in r) / 59)
    if sum(1 for x in r if x == 0) >= 30 or not s:      # jarang bergerak
        return "??"
    z = [(c[-1] - c[-1 - n]) / (s * math.sqrt(n)) for n in (20, 60)]
    return "".join("N" if x > 0.5 else "T" if x < -0.5 else "S" for x in z)


def tembus(bar, i, n):
    """Tembus rata-rata n hari (MA50 / MA200) -> (jarak %, tanda, tanggal tembus terakhir, sudah berapa hari bursa; 0 = hari ini).
    Tanda: N1/N2 = di bawah MA, dengan laju 3 hari terakhir menembus naik dalam ±1/±2 hari; T1/T2 sebaliknya; ND/TD = dekat
    (jarak <= 1 gejolak harian). Uji 21 Des 2026: angkanya di penutupan_isi.html; tembus MA bukan tanda beli."""
    if i < n + 9:
        return None, None, None, None
    c = [x["c"] for x in bar[:i + 1]]
    P = [0]
    for x in c:
        P.append(P[-1] + x)
    beda = lambda j: c[j] / ((P[j + 1] - P[j + 1 - n]) / n) - 1
    jarak = beda(i)
    atas = jarak > 0
    tgl = lama = None
    for j in range(i, n - 1, -1):
        if (beda(j - 1) > 0) != atas:
            tgl, lama = bar[j]["t"], i - j
            break
    m = round(100 * jarak, 1)
    r = [math.log(c[j] / c[j - 1]) for j in range(i - 58, i + 1)]
    rr = sum(r) / len(r)
    s = math.sqrt(sum((x - rr) ** 2 for x in r) / (len(r) - 1))
    if lama == 0 or sum(1 for x in r if x == 0) >= 30 or not s:
        return m, None, tgl, lama
    laju = (jarak - beda(i - 3)) / 3 * (-1 if atas else 1)
    sisa = abs(jarak) / laju if laju > 0 else 99
    a = "1" if sisa <= 1 else "2" if sisa <= 2 else "D" if abs(jarak) <= s else ""
    return m, (("T" if atas else "N") + a if a else None), tgl, lama


def tambahan_harga(bar, i):
    m5, a5, t5, n5 = tembus(bar, i, 50)
    _, a2, t2, n2 = tembus(bar, i, 200)
    return {"kc": kecenderungan(bar, i), "m5": m5, "a5": a5, "t5": t5, "n5": n5, "a2": a2, "t2": t2, "n2": n2}


def sejarah_tembus(bar, n, hari=250):
    """Semua tembus dalam setahun terakhir: [(tanggal, naik?, hari bertahan atau None bila masih berjalan, gerak % sampai tembus
    berikutnya / sekarang)], lama ke baru; plus harga tutup BESOK yang persis di garis (tutup di atasnya = di atas MA)."""
    c = [x["c"] for x in bar]
    P = [0]
    for x in c:
        P.append(P[-1] + x)
    atas = lambda j: c[j] > (P[j + 1] - P[j + 1 - n]) / n
    mulai = max(n, len(c) - hari)
    if len(c) < n + 60:
        return None, None, None
    j = [i for i in range(mulai, len(c)) if atas(i) != atas(i - 1)]
    o = []
    for q, i in enumerate(j):
        akhir = j[q + 1] if q + 1 < len(j) else None
        ujung = akhir if akhir is not None else len(c) - 1
        o.append((bar[i]["t"], atas(i), akhir - i if akhir else None, 100 * (c[ujung] / c[i] - 1)))
    return o, (P[-1] - P[-n]) / (n - 1), (P[-1] - P[-1 - n]) / n


def tgl_id(t):
    y, m, d = t.split("-")
    return f"{int(d)} {'Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des'.split()[int(m) - 1]} {y}"


def kotak_kartu(bar):
    """(kotak, baris Sekilas) tembus MA50 / MA200 untuk kartu saham."""
    x = tambahan_harga(bar, len(bar) - 1)
    pc = lambda v: f"{v:+.1f}%".replace(".", ",").replace("-", "−")
    H, M, K = "#3fb950", "#f85149", "#d29922"
    baris, riwayat, sk = [], [], []
    for n, a, t, h in ((50, x["a5"], x["t5"], x["n5"]), (200, x["a2"], x["t2"], x["n2"])):
        o, besok, ma = sejarah_tembus(bar, n)
        if o is None:
            baris.append(f'<p><b>MA{n}</b>: data harga belum cukup.</p>')
            continue
        c = bar[-1]["c"]
        naik = c > ma
        sejak = (f'{"tembus naik" if naik else "tembus turun"} <b>{tgl_id(t)}</b>, ' + ("pada penutupan terakhir" if h == 0 else f"{h} hari bursa lalu")) if t else (
            f'di {"atas" if naik else "bawah"} sudah lama')
        dekat = "" if not a else ("dekat, " if a[1] == "D" else "") + f'bisa tembus {"turun" if naik else "naik"}' + ("" if a[1] == "D" else f" ±{a[1]} hari")
        baris.append(f'<div style="background:#0d1117;border-left:4px solid {H if naik else M};border-radius:8px;padding:9px 12px;margin:8px 0">'
                     f'<b>MA{n}</b> · Rp{RK.ribu(ma)} · harga <b style="color:{H if naik else M}">{pc(100 * (c / ma - 1))} {"di atas" if naik else "di bawah"}</b><br>'
                     f'{sejak[0].upper() + sejak[1:]}.' + (f'<br><span style="color:{K}">{dekat[0].upper() + dekat[1:]}.</span>' if dekat else "")
                     + f'<br><span class="redup">Hari bursa berikutnya: tembus {"turun" if naik else "naik"} bila tutup di {"bawah" if naik else "atas"} '
                       f'<b>Rp{RK.ribu(besok)}</b> ({pc(100 * (besok / c - 1))}).</span></div>')
        sk.append(f'MA{n}: <b style="color:{H if naik else M}">{"di atas" if naik else "di bawah"}</b>, {sejak}' + (f' (<span style="color:{K}">{dekat}</span>)' if dekat else ""))
        if o:
            selesai = sorted(z[2] for z in o if z[2])
            med = selesai[len(selesai) // 2] if selesai else None
            akhir = "".join(f'<li>{tgl_id(z[0])}: tembus <span style="color:{H if z[1] else M}">{"naik" if z[1] else "turun"}</span>, '
                            + (f'bertahan {z[2]} hari bursa' if z[2] else 'masih berjalan') + f', harga {pc(z[3])}</li>' for z in reversed(o[-4:]))
            riwayat.append(f'<p style="margin-bottom:2px"><b>MA{n}</b>: {len(o)} kali tembus dalam setahun terakhir'
                           + (f', biasanya bertahan {med} hari bursa (median)' if med else '') + f'.</p><ul class="akar">{akhir}</ul>')
        else:
            riwayat.append(f"<p><b>MA{n}</b>: tidak pernah ditembus dalam setahun terakhir.</p>")
    kotak = f"""<div class="kotak" id="tembus"><h4>Tembus MA50 dan MA200</h4>{''.join(baris)}
{''.join(riwayat)}
<p class="redup">Dihitung dari harga penutupan {tgl_id(bar[-1]["t"])}. MA50 / MA200 = rata-rata harga tutup 50 / 200 hari bursa. "Bisa tembus ±1 hari" benar menembus
keesokan harinya sekitar 3 dari 10 kali (uji 2019–2026). Tembus naik bukan tanda beli: 43–45% kembali ke bawah dalam 2 hari, dan 20 hari berikutnya
hasilnya 0,7% di bawah saham biasa. <a href="../penutupan.html#cari={{KODE}}" style="color:#58a6ff">Lihat di daftar penutupan</a></p></div>"""
    return kotak, (f"<li>{' · '.join(sk)}</li>" if sk else "")


def tempel_kartu(data):
    n = 0
    for k, (b, _) in data.items():
        p = os.path.join(HASIL, "emiten", k + ".html")
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            s = f.read()
        if "<!--TEMBUS-->" not in s:
            continue
        kotak, sk = kotak_kartu(b)
        with open(p, "w", encoding="utf-8") as f:
            f.write(s.replace("<!--TEMBUS-->", kotak.replace("{KODE}", k)).replace("<!--TEMBUS_SK-->", sk))
        n += 1
    return n


def tempel_jelajah(data):
    """Isi MA50 (m5/a5/t5/n5) dan MA200 (m2/a2/t2/n2) di DATA jelajah untuk filter m50/m200 (pengguna 21 Des)."""
    p = os.path.join(HASIL, "emiten", "index.html")
    with open(p, encoding="utf-8") as f:
        s = f.read()
    awal = s.index("<script>var DATA=") + len("<script>var DATA=")
    akhir = s.index(";</script>", awal)
    xs, n = json.loads(s[awal:akhir]), 0
    for d in xs:
        b = data.get(d["k"], (None,))[0]
        for m, h in ((50, "5"), (200, "2")):
            v = tembus(b, len(b) - 1, m) if b else (None,) * 4
            d.update(zip(("m" + h, "a" + h, "t" + h, "n" + h), v))
        n += d["m5"] is not None
    with open(p, "w", encoding="utf-8") as f:
        f.write(s[:awal] + json.dumps(xs, ensure_ascii=False).replace("</", "<\\/") + s[akhir:])
    return n


def baca_tambahan():
    """Kolom BARU untuk hari yang arsipnya dikunci sebelum kolom itu ada (berkas arsipnya sendiri tidak disentuh)."""
    o = {}
    for f in (TULIS, ARSIP):
        p = os.path.join(f, "tambahan", "kolom_baru.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as g:
                o.update(json.load(g))
    return o


def baca(t):
    for f in (ARSIP, TULIS):
        p = os.path.join(f, t + ".json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as g:
                d = json.load(g)
            return {**d, "xs": [dict(zip(d["kolom"], r)) for r in d["baris"]]}
    return None


def tulis(t, final, xs):
    os.makedirs(TULIS, exist_ok=True)
    p = os.path.join(TULIS, t + ".json")
    d = {"t": t, "final": final, "kolom": KOLOM, "baris": [[x.get(c) for c in KOLOM] for x in sorted(xs, key=lambda x: x["k"])]}
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"), ensure_ascii=False)
    os.replace(p + ".tmp", p)


def berlabel(xs):
    return any(x.get("sg") or x.get("tk") for x in xs)


def label_kini(t):
    """Label hari data terakhir saja. Label dari hari lain tidak dipakai."""
    o = {}
    p = os.path.join(HASIL, "skor_semua.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            skor = json.load(f)
        if max((v["t"] for v in skor.values()), default="") == t:
            for k, v in skor.items():
                o[k] = {"tk": v["tk"], "s": v["s"]}
            for k, v in RC.jelajah().items():
                kosong = lambda x: None if x in (None, "-", "lain") else x
                o.setdefault(k, {}).update(sg=v.get("sg"), fl=kosong(v.get("fl")), ha=kosong(v.get("ha")), mk=kosong(v.get("mk")), rb=v.get("rb"))
    return o


def skor_kini():
    """(tanggal, {kode: 3 huruf}) dari skor_baru.py. Tanggalnya selalu penutupan terakhir, jadi saat bursa buka = hari bursa sebelumnya."""
    try:
        with open(os.path.join(HASIL, "skor_baru_label.json"), encoding="utf-8") as f:
            d = json.load(f)
        return d["t"], d["l"]
    except (OSError, ValueError, KeyError):
        return None, {}


def ubah(x, lama):
    """Kalimat perubahan label terhadap hari bursa berlabel sebelumnya."""
    if not lama:
        return None
    p = []
    if x.get("sg") and lama.get("sg") and x["sg"] != lama["sg"]:
        p.append(f"{LH.NAMA.get(lama['sg'], lama['sg'])} → {LH.NAMA.get(x['sg'], x['sg'])}")
    a, b = (lama.get("nb") or "")[1:2], (x.get("nb") or "")[1:2]
    if a and b and a != b:
        nm = {"A": "unggul", "B": "tertinggal", "-": "tengah"}
        p.append(f"skor 5 hari: {nm[a]} → {nm[b]}")
    return "; ".join(p) or None


def main():
    cache = U.folder_cache()
    with open(os.path.join(FOLDER, "daftar_emiten.csv"), encoding="utf-8") as f:
        emiten = {r["kode"]: r for r in csv.DictReader(f)}
    data, n_hari, unduh = {}, {}, []
    for k in emiten:
        try:
            p = os.path.join(cache, k + "_15th.json")
            unduh.append(os.path.getmtime(p))
            with open(p, encoding="utf-8") as f:
                b = [x for x in json.load(f) if x.get("c")][-(MUNDUR + 460):]
        except Exception:
            continue
        if not b:
            continue
        idx = {x["t"]: i for i, x in enumerate(b)}
        data[k] = (b, idx)
        for t, i in idx.items():
            if b[i]["v"]:
                n_hari[t] = n_hari.get(t, 0) + 1
    hari = sorted(t for t, n in n_hari.items() if n >= 100)[-MUNDUR:]
    if not hari:
        print("Penutupan: tidak ada data harga.")
        return
    biasa = sorted(n_hari[t] for t in hari)[len(hari) // 2]
    # yang menentukan final = saat harga DIUNDUH, bukan saat program ini jalan (cache pagi bisa dipakai sore hari)
    kini = datetime.fromtimestamp(min(unduh), WIB)
    baru = lengkapi = 0
    t_nb, nb = skor_kini()
    lama = {}                                   # label hari bursa berlabel sebelumnya
    for t in hari:
        a = baca(t)
        terakhir = t == hari[-1]
        if a and a["final"] and (not terakhir or berlabel(a["xs"])):
            if berlabel(a["xs"]):
                lama = {x["k"]: x for x in a["xs"]}
            continue
        final = n_hari[t] >= LENGKAP * biasa and (t < kini.date().isoformat() or (kini.hour, kini.minute) >= (16, 45))
        final = final or t < hari[-1]           # sudah ada hari bursa sesudahnya: tidak akan bertambah lagi
        simpan = {x["k"]: {c: x.get(c) for c in LABEL} for x in a["xs"]} if a else {}
        lbl = (label_kini(t) if terakhir else {}) or simpan
        if a and a["final"]:                    # hanya menambah label, harga yang sudah dikunci tidak disentuh
            xs = a["xs"]
            if not lbl:
                continue
        else:
            xs = []
            for k, (b, idx) in data.items():
                i = idx.get(t)
                if i is not None and b[i]["v"]:
                    xs.append({"k": k, **hitung(b, i), **tambahan_harga(b, i)})
                else:                           # tidak ada transaksi hari itu: harga terakhir sebelumnya
                    j = next((j for j in range(len(b) - 1, -1, -1) if b[j]["t"] <= t), None)
                    if j is not None:
                        xs.append({"k": k, "h": b[j]["c"], "d": 0, "t": 0, "e": "-", **tambahan_harga(b, j)})
        for x in xs:
            x.update(lbl.get(x["k"], {}))
            if t == t_nb and not x.get("nb"):
                x["nb"] = nb.get(x["k"])
            x["ub"] = ubah(x, lama.get(x["k"]))
        tulis(t, final, xs)
        baru, lengkapi = baru + (not a), lengkapi + bool(a)
        if berlabel(xs):
            lama = {x["k"]: x for x in xs}

    # hari lama tanpa kolom BARU: dihitung sekali dari harga sampai hari itu, disimpan terpisah, lalu tidak diubah lagi
    tambahan, n0 = baca_tambahan(), 0
    for t in hari:
        a = baca(t)
        if t in tambahan or not a or "kc" in a["kolom"]:
            continue
        o = {}
        for k, (b, _) in data.items():
            j = next((j for j in range(len(b) - 1, -1, -1) if b[j]["t"] <= t), None)
            if j is not None:
                x = tambahan_harga(b, j)
                o[k] = [x[c] for c in BARU]
        tambahan[t], n0 = o, n0 + 1
    if n0:
        os.makedirs(os.path.join(TULIS, "tambahan"), exist_ok=True)
        with open(os.path.join(TULIS, "tambahan", "kolom_baru.json"), "w", encoding="utf-8") as f:
            json.dump(tambahan, f, separators=(",", ":"))

    # salin arsip ke situs + daftar tanggal
    tujuan = os.path.join(HASIL, "penutupan")
    os.makedirs(tujuan, exist_ok=True)
    semua = sorted({p[:-5] for f in (ARSIP, TULIS) if os.path.isdir(f) for p in os.listdir(f) if p.endswith(".json")}, reverse=True)
    tanggal, isi_akhir = [], None
    for t in semua:
        a = baca(t)
        xs = a.pop("xs")
        if "kc" not in a["kolom"] and t in tambahan:
            a["kolom"] = a["kolom"] + BARU
            a["baris"] = [r + (tambahan[t].get(r[0]) or [None] * len(BARU)) for r in a["baris"]]
        teks = json.dumps(a, separators=(",", ":"), ensure_ascii=False)
        with open(os.path.join(tujuan, t + ".json"), "w", encoding="utf-8") as f:
            f.write(teks)
        isi_akhir = isi_akhir or teks
        tanggal.append([t, 1 if a["final"] else 0, 1 if berlabel(xs) else 0])
    try:
        print(f"Tembus MA ditempel ke {tempel_kartu(data)} kartu.")
        print(f"Penjelajah: MA50/MA200 diisi untuk {tempel_jelajah(data)} saham.")
    except Exception as ex:                     # kartu gagal tidak boleh menggagalkan arsip hari ini
        print("Tembus MA di kartu gagal:", ex)
    kartu = {p[:-5] for p in os.listdir(os.path.join(HASIL, "emiten")) if p.endswith(".html")}
    meta = {k: [r["nama"], r["sektor"] or "lainnya", 1 if "Pemantauan" in (r["papan"] or "") else 0, 1 if k in kartu else 0] for k, r in emiten.items()}
    with open(os.path.join(FOLDER, "penutupan_isi.html"), encoding="utf-8") as f:
        isi = f.read()
    for tanda, nilai in (("/*TANGGAL*/[]", json.dumps(tanggal)), ("/*META*/{}", json.dumps(meta, ensure_ascii=False)), ("/*AKHIR*/null", isi_akhir)):
        assert tanda in isi
        isi = isi.replace(tanda, nilai.replace("</", "<\\/"))
    with open(os.path.join(HASIL, "penutupan.html"), "w", encoding="utf-8") as f:
        f.write(RK.halaman("Daftar penutupan semua saham", isi))
    print(f"hasil/penutupan.html: {len(data)} saham, {len(tanggal)} hari bursa ({semua[-1]} s.d. {semua[0]}); {baru} hari baru, {lengkapi} dilengkapi, sisanya terkunci.")


if __name__ == "__main__":
    main()
