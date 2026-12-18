"""
Skenario arah harga per saham: kecenderungan, 3 kemungkinan (naik / mendatar /
turun) dengan batas harga, rentang waktu dan alasan; jejak akumulasi dari harga +
volume; ringkasan broker bila Anda menyediakan datanya; dan rapor: skenario lama
dicocokkan dengan harga yang benar-benar terjadi.

Cara kerja (semua dari sejarah saham itu sendiri, bukan ramalan):
- Batas harga = support/resistance dari titik balik 1 tahun terakhir (harga yang
  berkali-kali memantul), MA50, MA200, puncak/dasar 52 minggu.
- Peluang tiap skenario = "balapan" di masa lalu: pada hari-hari dengan keadaan
  tren yang sama (harga di atas/bawah MA200, MA200 naik/turun), seberapa sering
  harga menyentuh batas atas lebih dulu, batas bawah lebih dulu, atau tidak
  menyentuh keduanya dalam 3 bulan (63 hari bursa).
- Rentang waktu = median lama hari sampai batas itu tersentuh di masa lalu.
- Rentang harga 1/3/6 bulan = persentil 10-90 hasil masa lalu pada keadaan sama.

Data broker: Yahoo tidak punya data broker, dan situs BEI/KSEI tidak boleh
diakses program ini. Ekspor ringkasan broker (broker summary) dari aplikasi
sekuritas Anda ke broker/<KODE>_<YYYY-MM-DD>.csv dengan kolom:
  broker,beli_lot,beli_rata,jual_lot,jual_rata
(satu baris per broker; tanggal = akhir periode). Lihat broker/_format.csv.

PENTING: alat belajar, bukan nasihat investasi.
"""
import csv
import glob
import html
import math
import os
import statistics
from datetime import date, timedelta

import saham_ihsg as S

FOLDER = os.path.dirname(os.path.abspath(__file__))
RIWAYAT = os.path.join(FOLDER, "skenario_riwayat.csv")
KOLOM = ["tanggal", "kode", "harga", "atas", "bawah", "hari", "p_naik", "p_turun", "p_datar",
         "arah", "hasil", "tgl_hasil"]
H = 63                                   # 3 bulan bursa = jendela utama skenario

# kode broker asing yang umum (perkiraan, periksa ulang dengan aplikasi sekuritas Anda)
ASING_BAWAAN = {"AK": "UBS", "BK": "J.P. Morgan", "KZ": "CLSA", "RX": "Macquarie",
                "ZP": "Maybank", "YU": "CGS International", "CG": "Citigroup",
                "DP": "DBS Vickers", "MS": "Morgan Stanley", "ML": "Merrill Lynch",
                "CS": "Credit Suisse", "GW": "HSBC"}


# ---------------------------------------------------------------- batas harga
def titik_balik(b, lebar=5, hari=250):
    """Support/resistance: titik terendah/tertinggi lokal, dikelompokkan bila
    jaraknya < 3%. Kuat = berapa kali disentuh."""
    awal = max(lebar, len(b) - hari)
    titik = []
    for i in range(awal, len(b) - lebar):
        jendela = b[i - lebar:i + lebar + 1]
        if b[i]["l"] == min(x["l"] for x in jendela):
            titik.append(b[i]["l"])
        if b[i]["h"] == max(x["h"] for x in jendela):
            titik.append(b[i]["h"])
    titik.sort()
    grup = []
    for t in titik:
        if grup and t <= grup[-1][-1] * 1.03:
            grup[-1].append(t)
        else:
            grup.append([t])
    return [(statistics.mean(g), len(g)) for g in grup]


def batas_harga(b, ma50, ma200):
    c = b[-1]["c"]
    th = b[-250:]
    calon = [(v, f"titik balik ({n}x disentuh)", n) for v, n in titik_balik(b)]
    calon += [(max(x["h"] for x in th), "puncak 52 minggu", 3), (min(x["l"] for x in th), "dasar 52 minggu", 3)]
    if ma50:
        calon.append((ma50, "MA50", 2))
    if ma200:
        calon.append((ma200, "MA200", 3))
    atas = sorted([x for x in calon if x[0] > c * 1.01], key=lambda x: x[0])
    bawah = sorted([x for x in calon if x[0] < c * 0.99], key=lambda x: -x[0])

    def rapikan(xs):
        out = []
        for v, ket, n in xs:
            if out and abs(v / out[-1][0] - 1) < 0.02:
                if n > out[-1][2]:
                    out[-1] = (out[-1][0], ket, n)
                continue
            out.append((S.fraksi(v), ket, n))
        return out[:3]
    return rapikan(atas), rapikan(bawah)


# ---------------------------------------------------------------- sejarah
def keadaan(c, ma200, ma200_lalu):
    if ma200 is None or ma200_lalu is None:
        return None
    return (c > ma200, ma200 > ma200_lalu)


def NAMA_KEADAAN(k):
    return (("di atas" if k[0] else "di bawah") + " MA200, MA200 " + ("naik" if k[1] else "turun"))


def statistik_sejarah(b, naik_rel, turun_rel):
    """Dari setiap hari (tiap 2 hari) yang keadaannya sama dengan hari ini:
    balapan atas/bawah dalam H hari, lama sampai tersentuh, sebaran hasil 1/3/6 bln."""
    c = [x["c"] for x in b]
    m200 = S.sma(c, 200)
    kini = keadaan(c[-1], m200[-1], m200[-21])
    hasil = {"keadaan": kini, "atas": 0, "bawah": 0, "datar": 0, "hari_atas": [], "hari_bawah": [],
             "ret": {21: [], 63: [], 126: []}}
    sama = []
    for i in range(220, len(b) - 21, 2):
        if keadaan(c[i], m200[i], m200[i - 20]) == kini:
            sama.append(i)
    if len(sama) < 40:                    # terlalu sedikit: pakai semua hari
        sama = list(range(220, len(b) - 21, 2))
        hasil["semua_hari"] = True
    for i in sama:
        for n in (21, 63, 126):
            if i + n < len(b):
                hasil["ret"][n].append(c[i + n] / c[i] - 1)
        if i + H >= len(b):
            continue
        atas, bawah = c[i] * (1 + naik_rel), c[i] * (1 - turun_rel)
        for j in range(i + 1, i + H + 1):
            if b[j]["h"] >= atas:
                hasil["atas"] += 1
                hasil["hari_atas"].append(j - i)
                break
            if b[j]["l"] <= bawah:
                hasil["bawah"] += 1
                hasil["hari_bawah"].append(j - i)
                break
        else:
            hasil["datar"] += 1
    hasil["n"] = hasil["atas"] + hasil["bawah"] + hasil["datar"]
    return hasil


def persentil(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * p / 100
    f = math.floor(k)
    return xs[f] + (xs[min(f + 1, len(xs) - 1)] - xs[f]) * (k - f)


# ---------------------------------------------------------------- akumulasi
def jejak_akumulasi(b):
    """Tebakan kumpul/buang dari harga + volume (bukan data broker)."""
    a, skor = [], 0
    b60 = b[-60:]
    # OBV 60 hari vs harga
    obv, seri = 0, []
    for p, x in zip(b60, b60[1:]):
        obv += x["v"] if x["c"] > p["c"] else -x["v"] if x["c"] < p["c"] else 0
        seri.append(obv)
    vol60 = sum(x["v"] for x in b60)
    obv_rel = obv / vol60 if vol60 else 0
    harga60 = b60[-1]["c"] / b60[0]["c"] - 1
    if obv_rel > 0.08 and harga60 < 0.02:
        skor += 2; a.append(f"Harga {harga60 * 100:+.0f}% dalam 60 hari tetapi volume hari naik lebih "
                            "besar dari hari turun (OBV naik): pola diam-diam dikumpulkan")
    elif obv_rel < -0.08 and harga60 > -0.02:
        skor -= 2; a.append(f"Harga {harga60 * 100:+.0f}% dalam 60 hari tetapi volume hari turun lebih "
                            "besar (OBV turun): pola dibagikan/dibuang sambil harga ditahan")
    else:
        a.append(f"OBV 60 hari {'naik' if obv_rel > 0 else 'turun'} searah harga ({harga60 * 100:+.0f}%)")
    # Chaikin money flow 20 hari
    b20 = b[-20:]
    mfv = sum(((x["c"] - x["l"]) - (x["h"] - x["c"])) / (x["h"] - x["l"]) * x["v"]
              for x in b20 if x["h"] > x["l"])
    cmf = mfv / (sum(x["v"] for x in b20) or 1)
    if cmf > 0.1:
        skor += 1; a.append(f"Penutupan cenderung dekat harga tertinggi harian (CMF {cmf:+.2f}): pembeli menekan")
    elif cmf < -0.1:
        skor -= 1; a.append(f"Penutupan cenderung dekat harga terendah harian (CMF {cmf:+.2f}): penjual menekan")
    else:
        a.append(f"CMF 20 hari {cmf:+.2f} (seimbang)")
    # hari volume besar
    v_rata = statistics.mean(x["v"] for x in b[-80:-20]) or 1
    besar_naik = sum(1 for p, x in zip(b20, b20[1:]) if x["v"] > 2 * v_rata and x["c"] > p["c"])
    besar_turun = sum(1 for p, x in zip(b20, b20[1:]) if x["v"] > 2 * v_rata and x["c"] < p["c"])
    if besar_naik or besar_turun:
        a.append(f"Hari bervolume > 2x normal dalam 20 hari: {besar_naik} naik, {besar_turun} turun")
        skor += 1 if besar_naik > besar_turun else -1 if besar_turun > besar_naik else 0
    vol_rel = statistics.mean(x["v"] for x in b20) / v_rata
    a.append(f"Volume 20 hari {vol_rel:.1f}x rata-rata 3 bulan sebelumnya")
    label = ("akumulasi (dikumpulkan)" if skor >= 2 else "cenderung akumulasi" if skor == 1 else
             "distribusi (dibuang)" if skor <= -2 else "cenderung distribusi" if skor == -1 else "netral")
    return {"skor": skor, "label": label, "alasan": a, "obv": seri}


# ---------------------------------------------------------------- broker
def kode_asing():
    berkas = os.path.join(FOLDER, "broker", "kode_asing.txt")
    if os.path.exists(berkas):
        d = {}
        with open(berkas, encoding="utf-8") as f:
            for baris in f:
                baris = baris.split("#")[0].strip()
                if baris:
                    k, _, n = baris.partition(" ")
                    d[k.upper()] = n.strip()
        return d
    return ASING_BAWAAN


def baca_broker(kode, harga):
    """Ringkasan broker dari berkas yang Anda ekspor. None bila tidak ada."""
    berkas = sorted(glob.glob(os.path.join(FOLDER, "broker", f"{kode}_*.csv")))
    if not berkas:
        return None
    asing = kode_asing()
    periode = []
    for b in berkas:
        bersih = {}
        with open(b, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                try:
                    k = r["broker"].strip().upper()
                    bl, jl = float(r["beli_lot"] or 0), float(r["jual_lot"] or 0)
                    br, jr = float(r["beli_rata"] or 0), float(r["jual_rata"] or 0)
                except (KeyError, ValueError):
                    continue
                x = bersih.setdefault(k, {"beli": 0, "jual": 0, "nb": 0, "nj": 0})
                x["beli"] += bl; x["jual"] += jl; x["nb"] += bl * br; x["nj"] += jl * jr
        tgl = os.path.basename(b)[len(kode) + 1:-4]
        periode.append((tgl, bersih))
    tgl, akhir = periode[-1]
    total_beli = sum(x["beli"] for x in akhir.values()) or 1
    baris = []
    for k, x in akhir.items():
        net = x["beli"] - x["jual"]
        rata = (x["nb"] / x["beli"]) if x["beli"] else None
        baris.append({"broker": k, "asing": k in asing, "nama": asing.get(k, ""), "net": net,
                      "beli": x["beli"], "jual": x["jual"], "rata_beli": rata,
                      "untung": 100 * (harga / rata - 1) if rata else None})
    baris.sort(key=lambda x: -x["net"])
    pembeli = [x for x in baris if x["net"] > 0][:5]
    penjual = sorted([x for x in baris if x["net"] < 0], key=lambda x: x["net"])[:5]
    top3 = sum(x["beli"] for x in sorted(baris, key=lambda x: -x["beli"])[:3]) / total_beli
    net_asing = sum(x["net"] for x in baris if x["asing"])
    a = []
    if pembeli:
        jml = sum(x["net"] for x in pembeli)
        rata = sum((x["rata_beli"] or 0) * x["net"] for x in pembeli) / jml if jml else 0
        a.append(f"5 pembeli bersih terbesar mengumpulkan {jml:,.0f} lot di rata-rata ±{rata:,.0f} "
                 f"(harga sekarang {harga:,.0f}, {100 * (harga / rata - 1):+.0f}% dari modal mereka)" if rata else "")
        if rata and harga < rata * 0.97:
            a.append("Pengumpul sedang rugi: biasanya mereka bertahan/menambah, bukan membuang di harga ini")
        elif rata and harga > rata * 1.2:
            a.append("Pengumpul sudah untung > 20%: waspadai saat mereka mulai menjual (siap buang)")
    a.append(f"3 broker teratas menguasai {100 * top3:.0f}% pembelian"
             + (" (terkonsentrasi: ada pihak besar)" if top3 > 0.5 else ""))
    a.append(f"Broker asing (daftar perkiraan) net {'beli' if net_asing > 0 else 'jual'} {abs(net_asing):,.0f} lot")
    perubahan = []
    if len(periode) >= 2:
        _, lalu = periode[-2]
        for x in pembeli[:3] + penjual[:3]:
            y = lalu.get(x["broker"])
            if y:
                net_lalu = y["beli"] - y["jual"]
                if net_lalu > 0 > x["net"]:
                    perubahan.append(f"{x['broker']} dulu mengumpulkan, sekarang menjual (siap buang)")
                elif net_lalu < 0 < x["net"]:
                    perubahan.append(f"{x['broker']} dulu menjual, sekarang mengumpulkan")
                elif net_lalu > 0 and x["net"] > 0:
                    perubahan.append(f"{x['broker']} terus mengumpulkan dua periode")
    return {"tanggal": tgl, "jumlah_periode": len(periode), "pembeli": pembeli, "penjual": penjual,
            "alasan": [x for x in a if x] + perubahan}


# ---------------------------------------------------------------- skenario
def buat_skenario(h, b):
    """h = hasil analisa_satu (+ total dsb), b = data harian lengkap dengan indikator."""
    c = b[-1]["c"]
    tutup = [x["c"] for x in b]
    ma50 = b[-1]["s50"]
    m200 = S.sma(tutup, 200)
    ma200, ma200_lalu = m200[-1], m200[-21]
    atas, bawah = batas_harga(b, ma50, ma200)
    lr = [math.log(tutup[i] / tutup[i - 1]) for i in range(max(1, len(tutup) - 250), len(tutup))]
    sigma = statistics.pstdev(lr) if len(lr) > 20 else 0.02
    s3 = sigma * math.sqrt(H)
    # batas balapan: batas terdekat yang minimal 0,5 sigma 3 bulan (dan >= 5%) dari harga
    jarak_min = max(0.05, 0.5 * s3)
    r1 = next((x for x in atas if x[0] >= c * (1 + jarak_min)), None)
    s1 = next((x for x in bawah if x[0] <= c * (1 - jarak_min)), None)
    naik_t = r1[0] if r1 else S.fraksi(c * (1 + max(jarak_min, s3)))
    turun_t = s1[0] if s1 else S.fraksi(c * (1 - max(jarak_min, s3)))
    st = statistik_sejarah(b, naik_t / c - 1, 1 - turun_t / c)
    n = st["n"] or 1
    p_naik, p_turun, p_datar = (100 * st["atas"] / n, 100 * st["bawah"] / n, 100 * st["datar"] / n)
    hari_a = statistics.median(st["hari_atas"]) if st["hari_atas"] else None
    hari_b = statistics.median(st["hari_bawah"]) if st["hari_bawah"] else None
    akm = jejak_akumulasi(b)

    # kecenderungan: sebaran 3 bulan (simetris; peluang balapan tidak dipakai karena
    # jarak batas atas dan bawah berbeda) + tren MA200. Jejak akumulasi (OBV/CMF) TIDAK dipakai lagi
    # sejak 18 Des 2026: uji mundur 34.959 kejadian, akumulasi vs distribusi selisih -0,1% (tak berguna).
    r3 = st["ret"][63]
    naik3 = 100 * sum(1 for x in r3 if x > 0) / len(r3) if r3 else 50
    poin = (naik3 - 50) / 10 + (1 if c > (ma200 or c) else -1) + \
        (1 if ma200 and ma200_lalu and ma200 > ma200_lalu else -1)
    arah = ("cenderung naik" if poin >= 2.5 else "cenderung turun" if poin <= -2.5 else "mendatar / belum jelas")

    def minggu(hr):
        if hr is None:
            return "jarang terjadi"
        return f"±{hr / 5:.0f} minggu" if hr < 40 else f"±{hr / 21:.1f} bulan"

    r2 = next((x for x in atas if x[0] > naik_t * 1.02), None)
    s2 = next((x for x in bawah if x[0] < turun_t * 0.98), None)
    skenario = [
        {"nama": "Naik", "warna": "#1a7f37", "p": p_naik,
         "syarat": f"Harga menembus dan bertahan di atas {(atas[0][0] if atas else naik_t):,.0f} dengan volume di atas rata-rata",
         "target": f"{naik_t:,.0f}" + (f" lalu {r2[0]:,.0f}" if r2 else ""),
         "waktu": f"{minggu(hari_a)} (median sejarah sampai tersentuh)",
         "batal": f"Tutup di bawah {(bawah[0][0] if bawah else turun_t):,.0f}",
         "alasan": (f"Batas atas = {r1[1]}" if r1 else "Batas atas = 1 simpangan volatilitas 3 bulan")
         + f"; dulu tersentuh lebih dulu di {p_naik:.0f}% kejadian"},
        {"nama": "Mendatar", "warna": "#656d76", "p": p_datar,
         "syarat": f"Harga bergerak di antara {turun_t:,.0f} dan {naik_t:,.0f}",
         "target": f"{turun_t:,.0f} – {naik_t:,.0f}",
         "waktu": "3 bulan ke depan",
         "batal": f"Tembus salah satu batas",
         "alasan": f"Dalam {H} hari bursa tidak menyentuh kedua batas di {p_datar:.0f}% kejadian"},
        {"nama": "Turun", "warna": "#cf222e", "p": p_turun,
         "syarat": f"Harga tutup di bawah {(bawah[0][0] if bawah else turun_t):,.0f}",
         "target": f"{turun_t:,.0f}" + (f" lalu {s2[0]:,.0f}" if s2 else ""),
         "waktu": f"{minggu(hari_b)} (median sejarah sampai tersentuh)",
         "batal": f"Kembali di atas {(atas[0][0] if atas else naik_t):,.0f}",
         "alasan": (f"Batas bawah = {s1[1]}" if s1 else "Batas bawah = 1 simpangan volatilitas 3 bulan")
         + f"; dulu tersentuh lebih dulu di {p_turun:.0f}% kejadian"},
    ]
    rentang = {}
    for nh, lbl in ((21, "1 bulan"), (63, "3 bulan"), (126, "6 bulan")):
        xs = st["ret"][nh]
        if len(xs) >= 20:
            rentang[lbl] = {k: S.fraksi(c * (1 + persentil(xs, k))) for k in (10, 25, 50, 75, 90)}
            rentang[lbl]["naik"] = 100 * sum(1 for x in xs if x > 0) / len(xs)
            rentang[lbl]["n"] = len(xs)
    return {"harga": c, "tanggal": b[-1]["t"], "atas": atas, "bawah": bawah, "naik_t": naik_t,
            "turun_t": turun_t, "st": st, "skenario": skenario, "rentang": rentang, "akm": akm,
            "arah": arah, "poin": poin, "sigma": sigma, "ma50": ma50, "ma200": ma200,
            "broker": baca_broker(h["kode"], c)}


# ---------------------------------------------------------------- riwayat & rapor
def baca_riwayat():
    if not os.path.exists(RIWAYAT):
        return []
    with open(RIWAYAT, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def tulis_riwayat(baris):
    with open(RIWAYAT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=KOLOM)
        w.writeheader()
        w.writerows(baris)


def simpan_dan_nilai(hasil_hari_ini, muat_data):
    """Tambah skenario hari ini ke riwayat (sekali per tanggal+kode) dan nilai
    skenario lama yang sudah bisa dinilai. muat_data(kode) -> data harian."""
    rw = baca_riwayat()
    ada = {(r["tanggal"], r["kode"]) for r in rw}
    for kode, sk in hasil_hari_ini.items():
        k = (sk["tanggal"].isoformat(), kode)
        if k in ada:
            continue
        p = {s["nama"]: s["p"] for s in sk["skenario"]}
        rw.append({"tanggal": k[0], "kode": kode, "harga": f"{sk['harga']:.0f}",
                   "atas": f"{sk['naik_t']:.0f}", "bawah": f"{sk['turun_t']:.0f}", "hari": H,
                   "p_naik": f"{p['Naik']:.0f}", "p_turun": f"{p['Turun']:.0f}",
                   "p_datar": f"{p['Mendatar']:.0f}", "arah": sk["arah"], "hasil": "", "tgl_hasil": ""})
    cache_data = {}
    for r in rw:
        if r["hasil"]:
            continue
        mulai = date.fromisoformat(r["tanggal"])
        if r["kode"] not in cache_data:
            try:
                cache_data[r["kode"]] = muat_data(r["kode"])
            except Exception:
                cache_data[r["kode"]] = None
        b = cache_data[r["kode"]]
        if not b:
            continue
        sesudah = [x for x in b if x["t"] > mulai]
        atas, bawah = float(r["atas"]), float(r["bawah"])
        for j, x in enumerate(sesudah[:int(r["hari"])]):
            if x["h"] >= atas:
                r["hasil"], r["tgl_hasil"] = "Naik", x["t"].isoformat()
                break
            if x["l"] <= bawah:
                r["hasil"], r["tgl_hasil"] = "Turun", x["t"].isoformat()
                break
        else:
            if len(sesudah) >= int(r["hari"]):
                r["hasil"], r["tgl_hasil"] = "Mendatar", sesudah[int(r["hari"]) - 1]["t"].isoformat()
    tulis_riwayat(rw)
    return rw


def rapor(rw):
    selesai = [r for r in rw if r["hasil"]]
    menunggu = [r for r in rw if not r["hasil"]]
    if not selesai:
        return {"selesai": 0, "menunggu": len(menunggu), "baris": selesai}
    tepat = sum(1 for r in selesai if max(("Naik", float(r["p_naik"])), ("Turun", float(r["p_turun"])),
                                          ("Mendatar", float(r["p_datar"])), key=lambda x: x[1])[0] == r["hasil"])
    brier = statistics.mean(
        sum((float(r[k]) / 100 - (1 if r["hasil"] == n else 0)) ** 2
            for k, n in (("p_naik", "Naik"), ("p_turun", "Turun"), ("p_datar", "Mendatar")))
        for r in selesai)
    arah_ok = [r for r in selesai if r["arah"] != "mendatar / belum jelas"]
    arah_tepat = sum(1 for r in arah_ok if (r["arah"] == "cenderung naik") == (r["hasil"] == "Naik")
                     and r["hasil"] != "Mendatar")
    kal = []
    for nama, k in (("Naik", "p_naik"), ("Turun", "p_turun"), ("Mendatar", "p_datar")):
        kal.append((nama, statistics.mean(float(r[k]) for r in selesai),
                    100 * sum(1 for r in selesai if r["hasil"] == nama) / len(selesai)))
    return {"selesai": len(selesai), "menunggu": len(menunggu), "tepat": 100 * tepat / len(selesai),
            "brier": brier, "kalibrasi": kal, "arah_n": len(arah_ok),
            "arah_tepat": 100 * arah_tepat / len(arah_ok) if arah_ok else None, "baris": selesai}


def uji_mundur(b_list, tiap=40):
    """Rapor segera tanpa menunggu: skenario dibuat pada tanggal-tanggal lampau
    (hanya memakai data sebelum tanggal itu) lalu dicocokkan dengan kejadian sesudahnya."""
    baris = []
    for kode, b in b_list:
        for akhir in range(len(b) - 5 * 250, len(b) - H, tiap):
            if akhir < 600:
                continue
            potong = b[:akhir + 1]
            try:
                sk = buat_skenario({"kode": "_uji_"}, potong)
            except Exception:
                continue
            sesudah = b[akhir + 1:akhir + 1 + H]
            hasil = "Mendatar"
            for x in sesudah:
                if x["h"] >= sk["naik_t"]:
                    hasil = "Naik"; break
                if x["l"] <= sk["turun_t"]:
                    hasil = "Turun"; break
            p = {s["nama"]: s["p"] for s in sk["skenario"]}
            baris.append({"kode": kode, "tanggal": potong[-1]["t"].isoformat(), "p_naik": p["Naik"],
                          "p_turun": p["Turun"], "p_datar": p["Mendatar"], "arah": sk["arah"],
                          "hasil": hasil})
    r = rapor(baris)
    r.update(kode=sorted(k for k, _ in b_list), tiap=tiap)
    return r


# ---------------------------------------------------------------- grafik
def svg_skenario(b, sk):
    W, Ht, L, R = 900, 340, 52, 70
    hist = b[-250:]
    maju = 126
    n = len(hist) + maju
    X = lambda i: L + (W - L - R) * i / (n - 1)
    rg = sk["rentang"]
    vals = [x["h"] for x in hist] + [x["l"] for x in hist] + [sk["naik_t"], sk["turun_t"]]
    for r in rg.values():
        vals += [r[10], r[90]]
    lo, hi = min(vals) * 0.97, max(vals) * 1.03
    Y = lambda v: 14 + (Ht - 40) * (1 - (math.log(v) - math.log(lo)) / (math.log(hi) - math.log(lo)))
    i0 = len(hist) - 1
    s = [f'<svg viewBox="0 0 {W} {Ht}" class="grafik">']
    # kerucut sebaran masa lalu
    titik = [(0, sk["harga"], sk["harga"], sk["harga"], sk["harga"])]
    for lbl, hr in (("1 bulan", 21), ("3 bulan", 63), ("6 bulan", 126)):
        if lbl in rg:
            titik.append((hr, rg[lbl][10], rg[lbl][25], rg[lbl][75], rg[lbl][90]))
    if len(titik) > 1:
        luar = [(X(i0 + d), Y(p90)) for d, _, _, _, p90 in titik] + [(X(i0 + d), Y(p10)) for d, p10, _, _, _ in reversed(titik)]
        dalam = [(X(i0 + d), Y(p75)) for d, _, _, p75, _ in titik] + [(X(i0 + d), Y(p25)) for d, _, p25, _, _ in reversed(titik)]
        s.append('<polygon fill="#0969da" opacity=".10" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in luar) + '"/>')
        s.append('<polygon fill="#0969da" opacity=".18" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in dalam) + '"/>')
        for d, p10, p25, p75, p90 in titik[1:]:
            s.append(f'<text x="{X(i0 + d):.1f}" y="{Ht - 6}" class="lbl" text-anchor="middle">+{d // 21} bln</text>')
    # garis batas
    for v, ket, _ in sk["atas"]:
        s.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#1a7f37" stroke-dasharray="4 4" opacity=".6"/>'
                 f'<text x="{W - R + 4}" y="{Y(v) + 4:.1f}" class="lbl" style="fill:#1a7f37">{v:,.0f}</text>')
    for v, ket, _ in sk["bawah"]:
        s.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#cf222e" stroke-dasharray="4 4" opacity=".6"/>'
                 f'<text x="{W - R + 4}" y="{Y(v) + 4:.1f}" class="lbl" style="fill:#cf222e">{v:,.0f}</text>')
    # target balapan
    for v, w in ((sk["naik_t"], "#1a7f37"), (sk["turun_t"], "#cf222e")):
        s.append(f'<line x1="{X(i0):.1f}" x2="{X(i0 + 63):.1f}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{w}" stroke-width="2.5"/>')
    s.append(f'<line x1="{X(i0 + 63):.1f}" x2="{X(i0 + 63):.1f}" y1="14" y2="{Ht - 24}" stroke="#8c959f" stroke-dasharray="2 3"/>'
             f'<text x="{X(i0 + 63) + 3:.1f}" y="24" class="lbl">batas waktu skenario (3 bln)</text>')
    # bulan
    for i, x in enumerate(hist):
        if i and x["t"].month != hist[i - 1]["t"].month and x["t"].month % 2 == 1:
            s.append(f'<text x="{X(i):.1f}" y="{Ht - 6}" class="lbl" text-anchor="middle">{x["t"]:%m/%y}</text>')
    s.append('<polyline fill="none" stroke="#1f2328" stroke-width="1.5" points="'
             + " ".join(f"{X(i):.1f},{Y(x['c']):.1f}" for i, x in enumerate(hist)) + '"/>')
    m200 = S.sma([x["c"] for x in b], 200)[-250:]
    s.append('<polyline fill="none" stroke="#bc4c00" stroke-width="1" opacity=".7" points="'
             + " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(m200) if v) + '"/>')
    s.append(f'<circle cx="{X(i0):.1f}" cy="{Y(sk["harga"]):.1f}" r="3.5" fill="#1f2328"/></svg>')
    return "".join(s)


# ---------------------------------------------------------------- halaman
def kartu(h, b, sk):
    st = sk["st"]
    baris_sk = "".join(
        f'<tr><td class="kiri"><b style="color:{x["warna"]}">{x["nama"]}</b></td><td><b>{x["p"]:.0f}%</b></td>'
        f'<td class="kiri">{html.escape(x["syarat"])}</td><td class="kiri">{html.escape(x["target"])}</td>'
        f'<td class="kiri">{html.escape(x["waktu"])}</td><td class="kiri">{html.escape(x["batal"])}</td></tr>'
        f'<tr><td></td><td></td><td colspan="4" class="kiri kecilteks">{html.escape(x["alasan"])}</td></tr>'
        for x in sk["skenario"])
    baris_rg = "".join(
        f'<tr><td class="kiri">{k}</td><td>{v[10]:,.0f}</td><td>{v[25]:,.0f}</td><td><b>{v[50]:,.0f}</b></td>'
        f'<td>{v[75]:,.0f}</td><td>{v[90]:,.0f}</td><td>{v["naik"]:.0f}%</td></tr>' for k, v in sk["rentang"].items())
    lv = lambda xs: "".join(f'<li><b>{v:,.0f}</b> ({100 * (v / sk["harga"] - 1):+.0f}%) · {html.escape(k)}</li>' for v, k, _ in xs) or "<li>-</li>"
    br = sk["broker"]
    if br:
        tb = lambda xs: "".join(
            f'<tr><td class="kiri"><b>{x["broker"]}</b>{" (asing" + (": " + x["nama"] if x["nama"] else "") + ")" if x["asing"] else ""}</td>'
            f'<td>{x["net"]:+,.0f}</td><td>{(x["rata_beli"] or 0):,.0f}</td>'
            f'<td>{(x["untung"] or 0):+.0f}%</td></tr>' for x in xs)
        bagian_broker = (f'<p>Data dari berkas Anda, periode s/d {br["tanggal"]} ({br["jumlah_periode"]} periode).</p>'
                         f'<div class="dua"><div><b>Pengumpul (net beli)</b><table><tr><th class="kiri">Broker</th><th>Net lot</th><th>Rata beli</th><th>Untung/rugi</th></tr>{tb(br["pembeli"])}</table></div>'
                         f'<div><b>Pelepas (net jual)</b><table><tr><th class="kiri">Broker</th><th>Net lot</th><th>Rata beli</th><th>Untung/rugi</th></tr>{tb(br["penjual"])}</table></div></div>'
                         f'<ul>{"".join(f"<li>{html.escape(a)}</li>" for a in br["alasan"])}</ul>')
    else:
        bagian_broker = (f'<p class="kecilteks">Belum ada data broker untuk {h["kode"]}. Ekspor ringkasan broker '
                         f'(broker summary) dari aplikasi sekuritas ke <code>broker/{h["kode"]}_YYYY-MM-DD.csv</code> '
                         f'dengan kolom <code>broker,beli_lot,beli_rata,jual_lot,jual_rata</code>. Satu berkas per '
                         f'periode (mis. 1 bulan); dengan 2+ berkas terlihat siapa yang berbalik dari mengumpulkan '
                         f'ke menjual (siap buang).</p>')
    warna_arah = {"cenderung naik": "#1a7f37", "cenderung turun": "#cf222e"}.get(sk["arah"], "#656d76")
    ket_keadaan = NAMA_KEADAAN(st["keadaan"]) if st["keadaan"] else "-"
    return f"""<div class="kartu" id="{h['kode']}"><div class="judul"><b>{h['kode']}</b><span class="nama">{html.escape(h['nama'])}</span>
<span class="harga">{sk['harga']:,.0f}</span></div>
<p><span class="label" style="background:{warna_arah}">{sk['arah'].upper()}</span>
Keadaan sekarang: {ket_keadaan}. Dibandingkan dengan {st['n']} hari di sejarah dengan keadaan {'yang sama' if not st.get('semua_hari') else '(semua hari, karena keadaan sama terlalu jarang)'}.
Volatilitas harian ±{100 * sk['sigma']:.1f}%.</p>
{svg_skenario(b, sk)}
<p class="kecilteks">Garis hitam: harga 1 tahun; oranye: MA200; garis putus hijau/merah: resistance/support;
garis tebal: batas skenario; area biru: sebaran harga masa lalu dari keadaan yang sama (gelap = 50% tengah,
terang = 80% tengah) untuk 1, 3 dan 6 bulan ke depan.</p>
<h3>Tiga kemungkinan dalam 3 bulan</h3>
<table><tr><th class="kiri">Skenario</th><th>Peluang</th><th class="kiri">Syarat / pemicu</th><th class="kiri">Target harga</th>
<th class="kiri">Waktu</th><th class="kiri">Batal bila</th></tr>{baris_sk}</table>
<h3>Rentang harga menurut waktu (sejarah keadaan sama)</h3>
<table><tr><th class="kiri">Waktu</th><th>Buruk (10%)</th><th>Agak buruk (25%)</th><th>Tengah</th><th>Agak baik (75%)</th><th>Baik (90%)</th><th>Kali naik</th></tr>{baris_rg}</table>
<div class="dua"><div><h3>Resistance (penghalang naik)</h3><ul>{lv(sk['atas'])}</ul></div>
<div><h3>Support (penahan turun)</h3><ul>{lv(sk['bawah'])}</ul></div></div>
<h3>Jejak kumpul / buang dari harga + volume: {sk['akm']['label']}</h3>
<p class="kecilteks">Hanya informasi: sejak 18 Des 2026 tidak dipakai untuk arah karena di uji mundur tidak berguna (lihat Handbook).</p>
<ul>{''.join(f'<li>{html.escape(a)}</li>' for a in sk['akm']['alasan'])}</ul>
<h3>Ringkasan broker (siapa simpan, siapa buang)</h3>{bagian_broker}</div>"""


def tulis_halaman(daftar, rp_nyata, rp_mundur, berkas):
    """daftar = [(h, b, sk)]"""
    def blok_rapor(r, judul, ket):
        if not r or not r["selesai"]:
            return f'<h3>{judul}</h3><p>{ket} Belum ada skenario yang bisa dinilai' + \
                   (f' ({r["menunggu"]} menunggu batas waktunya).' if r else '.') + '</p>'
        kal = "".join(f'<tr><td class="kiri">{n}</td><td>{p:.0f}%</td><td>{a:.0f}%</td></tr>' for n, p, a in r["kalibrasi"])
        return (f'<h3>{judul}</h3><p>{ket}</p><div class="angka"><div>Skenario dinilai<b>{r["selesai"]}</b></div>'
                f'<div>Skenario terbesar tepat<b>{r["tepat"]:.0f}%</b><span class="kecilteks">tebak acak ±33%</span></div>'
                f'<div>Arah tepat<b>{(str(round(r["arah_tepat"])) + "%") if r["arah_tepat"] is not None else "-"}</b>'
                f'<span class="kecilteks">dari {r["arah_n"]} yang berarah</span></div>'
                f'<div>Skor Brier<b>{r["brier"]:.2f}</b><span class="kecilteks">0 = sempurna, 0,67 = tebak rata</span></div></div>'
                f'<table style="width:auto"><tr><th class="kiri">Skenario</th><th>Peluang rata-rata yang ditulis</th>'
                f'<th>Yang benar terjadi</th></tr>{kal}</table>'
                f'<p class="kecilteks">Bila dua kolom ini dekat, angka peluang bisa dipercaya sebagai peluang (terkalibrasi).</p>')
    riwayat_terakhir = "".join(
        f'<tr><td>{r["tanggal"]}</td><td><b>{r["kode"]}</b></td><td>{float(r["harga"]):,.0f}</td>'
        f'<td>{float(r["bawah"]):,.0f} – {float(r["atas"]):,.0f}</td><td>{r["p_naik"]}/{r["p_datar"]}/{r["p_turun"]}%</td>'
        f'<td class="kiri">{r["arah"]}</td><td class="kiri"><b>{r["hasil"]}</b> {r["tgl_hasil"]}</td></tr>'
        for r in sorted(rp_nyata["baris"], key=lambda r: r["tgl_hasil"], reverse=True)[:30]) if rp_nyata else ""
    tgl = max(sk["tanggal"] for _, _, sk in daftar)
    isi = f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Skenario Harga {tgl}</title><style>
body{{font:15px/1.55 system-ui,sans-serif;margin:0;background:#f6f7f9;color:#1f2328}} main{{max-width:960px;margin:auto;padding:16px}}
h1{{font-size:26px;margin:8px 0}} h2{{margin-top:34px;padding-top:10px;border-top:2px solid #d8dee4}} h3{{font-size:15px;margin:16px 0 4px}}
.peringatan{{background:#fff4e5;border-left:4px solid #e8834a;padding:10px 14px;border-radius:6px}}
.kartu{{background:#fff;border:1px solid #d8dee4;border-radius:10px;padding:12px 14px;margin:16px 0}}
.judul{{display:flex;gap:10px;align-items:baseline}} .judul b{{font-size:22px}} .nama{{flex:1;color:#656d76}} .harga{{font-weight:600;font-size:20px}}
.grafik{{width:100%;height:auto;background:#fafbfc;border-radius:8px}} .lbl{{font-size:11px;fill:#656d76}}
table{{border-collapse:collapse;width:100%;font-size:13px;background:#fff}} th,td{{padding:4px 7px;border-bottom:1px solid #eaeef2;text-align:right}}
th{{background:#eef1f4}} .kiri{{text-align:left}} .kecilteks{{font-size:12px;color:#656d76}}
.label{{color:#fff;border-radius:10px;padding:2px 10px;font-size:12px;font-weight:600}}
.dua{{display:flex;flex-wrap:wrap;gap:16px}} .dua>div{{flex:1;min-width:280px}}
.angka{{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px;margin:10px 0}}
.angka div{{background:#fff;border:1px solid #d8dee4;border-radius:8px;padding:8px 10px}} .angka b{{display:block;font-size:20px}}
nav a{{margin-right:10px}}
</style></head><body><main>
<h1>Skenario Arah Harga · {tgl:%d-%m-%Y}</h1>
<p class="peringatan"><b>Alat belajar, bukan nasihat investasi.</b> Peluang dan rentang dihitung dari sejarah saham
itu sendiri pada keadaan tren yang sama. Itu bukan ramalan: berita, laporan keuangan atau kejadian besar bisa
membuat harga keluar dari semua skenario. Gunakan rapor di bawah untuk menilai sendiri seberapa sering cara ini benar.</p>
<nav>{' '.join(f'<a href="#{h["kode"]}">{h["kode"]}</a>' for h, _, _ in daftar)} · <a href="#rapor">Rapor ketepatan</a></nav>
{''.join(kartu(h, b, sk) for h, b, sk in daftar)}
<h2 id="rapor">Rapor: skenario dicocokkan dengan kejadian nyata</h2>
<p>Setiap hari skenario disimpan di <code>skenario_riwayat.csv</code>. Setelah harga menyentuh batas atas
(= Naik), batas bawah (= Turun), atau 63 hari bursa lewat tanpa menyentuh keduanya (= Mendatar), hasilnya
dicatat dan dihitung di sini.</p>
{blok_rapor(rp_nyata, "Rapor nyata (skenario yang dibuat sejak alat ini berjalan)", "")}
{('<table><tr><th>Dibuat</th><th>Kode</th><th>Harga</th><th>Batas</th><th>Peluang N/D/T</th><th class="kiri">Arah</th><th class="kiri">Hasil</th></tr>' + riwayat_terakhir + '</table>') if riwayat_terakhir else ''}
{blok_rapor(rp_mundur, "Uji mundur 5 tahun (sambil menunggu rapor nyata)", "Skenario dibuat ulang pada tanggal-tanggal lampau (tiap " + str(rp_mundur.get("tiap", "")) + " hari bursa) hanya dengan data sebelum tanggal itu, lalu dicocokkan dengan yang terjadi sesudahnya. Saham yang diuji: " + ", ".join(rp_mundur.get("kode", [])) + ". Mendatar dihitung salah untuk tebakan arah.")}
<p class="kecilteks">Dibuat {date.today()} oleh skenario.py. Data: Yahoo Finance.</p>
</main></body></html>"""
    with open(berkas, "w", encoding="utf-8") as f:
        f.write(isi)
