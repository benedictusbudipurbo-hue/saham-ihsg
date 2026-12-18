"""
Sektor dan karakter saham untuk laporan_ihsg.py.

Tiap industri dinilai dengan ukuran yang berbeda:
- Bank: utang (DER) bukan ukuran risiko (simpanan nasabah tercatat sebagai utang);
  PBV tinggi wajar untuk bank dengan ROE tinggi; yang penting ROE dan laba stabil.
- Perusahaan investasi / holding (mis. EMTK, SRTG): laba naik-turun karena
  revaluasi investasi, jadi PER dan pertumbuhan laba hampir tak bermakna. Yang
  dipakai: PBV (diskon terhadap nilai buku/aset) dan pertumbuhan nilai buku.
- Energi & bahan baku (batu bara, nikel, emas, ...): siklikal, ikut harga
  komoditas. PER rendah sering justru tanda laba sedang di puncak siklus.
- Properti: PBV di bawah 1 sudah biasa; utang dan arus kas lebih penting.
- Infrastruktur: utang besar wajar (proyek jangka panjang), batas DER lebih longgar.
- Teknologi: banyak yang masih rugi; pertumbuhan pendapatan lebih dilihat.
- Konsumen primer / kesehatan: defensif, laba stabil dan dividen dihargai.

DAFTAR_INVESTASI bisa ditambah sendiri bila ada emiten investasi/holding lain.
"""
import statistics

# emiten yang usaha utamanya memegang saham/investasi di perusahaan lain
DAFTAR_INVESTASI = {"EMTK", "SRTG", "BHIT", "MLPL", "PNLF", "PNIN", "BNBR", "MCOR",
                    "ABMM", "BMTR", "MSIN", "PLAS", "GZCO", "SUGI", "MPRO"}
KATA_INVESTASI = ("Investama", "Investindo", "Holding", "Investment")

PROFIL = {
    "bank": {"nama": "Bank", "der": None, "pbv_maks": 4.0, "per_murah": 10,
             "catatan": "DER tidak dipakai (simpanan nasabah = utang). ROE dan laba stabil yang utama."},
    "investasi": {"nama": "Investasi / holding", "der": 1.5, "pbv_maks": 2.0,
                  "per_murah": None, "abaikan_laba": True,
                  "catatan": "Laba naik-turun karena revaluasi investasi; dinilai dari PBV "
                             "dan pertumbuhan nilai buku, bukan PER."},
    "siklikal": {"nama": "Siklikal komoditas", "der": 1.5, "pbv_maks": 4.0,
                 "per_murah": 6, "siklikal": True,
                 "catatan": "Laba ikut harga komoditas. PER sangat rendah bisa berarti laba "
                            "sedang di puncak siklus, bukan murah."},
    "properti": {"nama": "Properti", "der": 1.2, "pbv_maks": 2.5, "per_murah": 8,
                 "pbv_rendah_biasa": True,
                 "catatan": "PBV di bawah 1 sudah umum di sektor ini; utang diperhatikan."},
    "infrastruktur": {"nama": "Infrastruktur", "der": 3.0, "pbv_maks": 4.0, "per_murah": 12,
                      "catatan": "Utang besar wajar untuk proyek jangka panjang."},
    "teknologi": {"nama": "Teknologi", "der": 1.5, "pbv_maks": 8.0, "per_murah": 15,
                  "rugi_wajar": True,
                  "catatan": "Banyak yang masih rugi; pertumbuhan pendapatan lebih dilihat."},
    "defensif": {"nama": "Defensif (konsumen primer / kesehatan)", "der": 1.5,
                 "pbv_maks": 8.0, "per_murah": 14,
                 "catatan": "Permintaan stabil; laba konsisten dan dividen dihargai."},
    "umum": {"nama": "Umum", "der": 2.0, "pbv_maks": 6.0, "per_murah": 12, "catatan": ""},
}


def profil_untuk(kode, nama, sektor):
    nama = nama or ""
    sektor = sektor or ""
    if kode in DAFTAR_INVESTASI or any(k in nama for k in KATA_INVESTASI):
        return "investasi"
    if sektor == "Financials" and "Bank" in nama:
        return "bank"
    if sektor in ("Energy", "Basic Materials"):
        return "siklikal"
    if sektor.startswith("Properties"):
        return "properti"
    if sektor == "Infrastructure":
        return "infrastruktur"
    if sektor == "Technology":
        return "teknologi"
    if sektor in ("Consumer Non-Cyclicals", "Healthcare"):
        return "defensif"
    return "umum"


# ---------------------------------------------------------------- karakter
def karakter(tahunan, atr_pct, nilai20, harga, profil):
    """Karakter dari sejarah harga sendiri. tahunan = [(tahun, %, berjalan)]."""
    penuh = [r for _, r, jalan in tahunan if not jalan]
    if len(penuh) < 4:
        return "baru", "Sejarah kurang dari 4 tahun penuh"
    naik = sum(1 for r in penuh if r > 0) / len(penuh)
    sebar = statistics.pstdev(penuh)
    if harga < 200 or nilai20 < 1e9 or atr_pct > 6:
        return "spekulatif", (f"Gerak harian ±{atr_pct:.1f}%, harga {harga:,.0f}, "
                              "transaksi tipis atau gerak sangat liar")
    if profil == "investasi":
        return "investasi", "Nilai ikut nilai investasi yang dipegang"
    if naik >= 0.65 and sebar < 30:
        return "tumbuh stabil", (f"Naik di {naik * 100:.0f}% tahun, naik-turun tahunan "
                                 f"rata-rata ±{sebar:.0f}%")
    if profil == "siklikal" or sebar >= 45:
        return "siklikal", f"Naik-turun tahunan besar (±{sebar:.0f}%), mengikuti siklus"
    return "campuran", f"Naik di {naik * 100:.0f}% tahun, sebaran ±{sebar:.0f}%"


def statistik_koreksi(b, hari_depan=250):
    """Sekarang harga X% di bawah puncak 52 minggu. Dulu, setiap kali harga
    sedalam itu (±5 poin), berapa persen naik 1 tahun kemudian dan rata-ratanya?
    Catatan: hari-hari berurutan saling tumpang tindih, jadi 'kali' dihitung per
    episode (jeda minimal 20 hari bursa) supaya tidak terlihat lebih pasti."""
    if len(b) < 300:
        return None
    from collections import deque
    jarak_list, dq = [], deque()            # puncak 250 hari bergulir (deque monoton)
    for i, x in enumerate(b):
        while dq and b[dq[-1]]["h"] <= x["h"]:
            dq.pop()
        dq.append(i)
        if dq[0] < i - 250:
            dq.popleft()
        jarak_list.append(100 * (x["c"] / b[dq[0]]["h"] - 1))
    jarak = jarak_list.__getitem__
    kini = jarak(len(b) - 1)
    if kini > -10:
        return {"kini": kini, "n": 0}
    hasil, terakhir = [], -999
    for i in range(250, len(b) - hari_depan):
        if i - terakhir < 20:
            continue
        if abs(jarak(i) - kini) <= 5:
            hasil.append(b[i + hari_depan]["c"] / b[i]["c"] - 1)
            terakhir = i
    if len(hasil) < 3:
        return {"kini": kini, "n": len(hasil)}
    return {"kini": kini, "n": len(hasil),
            "naik": 100 * sum(1 for r in hasil if r > 0) / len(hasil),
            "rata": 100 * statistics.mean(hasil), "median": 100 * statistics.median(hasil)}


# ---------------------------------------------------------------- antar-saham
def median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def kelompok(h):
    """Kelompok pembanding: bank dengan bank, holding dengan holding, sisanya per sektor."""
    if h["profil"] == "bank":
        return "Bank"
    if h["profil"] == "investasi":
        return "Investasi / holding"
    return h["sektor"] or "Lainnya"


def ringkasan_sektor(semua, min_nilai, kunci=lambda h: h["sektor"] or "Lainnya"):
    """Median rasio dan kinerja per sektor/kelompok (saham likuid supaya tak bias)."""
    per_sektor = {}
    for h in semua:
        per_sektor.setdefault(kunci(h), []).append(h)
    out = {}
    for sk, xs in per_sektor.items():
        lik = [h for h in xs if h["nilai20"] >= min_nilai]
        if len(lik) < 3:
            lik = xs
        musim = []
        for m in range(12):
            v = [h["musim"][m]["rata"] for h in lik if h["musim"][m] and h["musim"][m]["n"] >= 5]
            musim.append(median(v))
        out[sk] = {"jumlah": len(xs), "likuid": len([h for h in xs if h["nilai20"] >= min_nilai]),
                   "r3m": median(h["r3m"] for h in lik), "r1m": median(h["r1m"] for h in lik),
                   "per": median(h["per"] for h in lik if h["per"] and h["per"] < 200),
                   "pbv": median(h["pbv"] for h in lik), "roe": median(h["roe"] for h in lik),
                   "yield": median(h["yield"] for h in lik),
                   "naik_th": median(h["naik_th_pct"] for h in lik), "musim": musim,
                   "teknikal": median(h["skor"] for h in lik)}
    return out


def nilai_sektor(h, rs, ihsg_r3m, nama_kel):
    """Skor -2..+2: posisi saham terhadap rekan sektor dan sektor terhadap IHSG."""
    s, a = 0, []
    p = PROFIL[h["profil"]]
    a.append(f"Sektor {h['sektor']} · dinilai sebagai: {p['nama']}. {p['catatan']}".strip())
    a.append(f"Karakter saham: {h['karakter']} ({h['karakter_ket']})")
    if rs["r3m"] is not None and ihsg_r3m is not None:
        beda = rs["r3m"] - ihsg_r3m
        a.append(f"Kelompok {nama_kel} 3 bulan {rs['r3m']:+.1f}% vs IHSG {ihsg_r3m:+.1f}% "
                 f"({'lebih kuat' if beda > 0 else 'lebih lemah'} dari pasar)")
        s += 1 if beda > 3 else -1 if beda < -3 else 0
    if h["r3m"] is not None and rs["r3m"] is not None:
        beda = h["r3m"] - rs["r3m"]
        a.append(f"Saham ini 3 bulan {h['r3m']:+.1f}% vs median kelompok {rs['r3m']:+.1f}%")
    murah = []
    if h["per"] and rs["per"] and not p.get("abaikan_laba"):
        murah.append(h["per"] / rs["per"])
        a.append(f"PER {h['per']:.1f}x vs median {nama_kel} {rs['per']:.1f}x")
    if h["pbv"] and rs["pbv"]:
        murah.append(h["pbv"] / rs["pbv"])
        a.append(f"PBV {h['pbv']:.2f}x vs median {nama_kel} {rs['pbv']:.2f}x")
    if h["roe"] is not None and rs["roe"] is not None and not p.get("abaikan_laba"):
        a.append(f"ROE {h['roe']:.0f}% vs median {nama_kel} {rs['roe']:.0f}%")
    if murah:
        r = statistics.mean(murah)
        kuat = h["roe"] is not None and rs["roe"] is not None and h["roe"] >= rs["roe"]
        if r < 0.75 and (kuat or p.get("abaikan_laba")):
            s += 1; a.append("Valuasi lebih murah dari rekan sekelompok dengan kualitas setara/lebih baik")
        elif r > 1.6 and not kuat:
            s -= 1; a.append("Valuasi lebih mahal dari rekan sekelompok tanpa ROE yang lebih tinggi")
    k = h.get("koreksi")
    if k and k.get("n", 0) >= 3:
        a.append(f"Harga {k['kini']:.0f}% di bawah puncak 52 minggu. Dulu, pada {k['n']} "
                 f"episode turun sedalam ini, 1 tahun kemudian naik {k['naik']:.0f}% kali "
                 f"(median {k['median']:+.0f}%)")
        if h["karakter"] == "tumbuh stabil" and k["naik"] >= 70:
            s += 1; a.append("Untuk saham bertipe tumbuh stabil, koreksi seperti ini dulu "
                             "lebih sering pulih (bukan jaminan)")
    elif k and k["kini"] <= -10:
        a.append(f"Harga {k['kini']:.0f}% di bawah puncak 52 minggu; kejadian serupa terlalu "
                 "jarang untuk disimpulkan")
    return max(-2, min(2, s)), a
