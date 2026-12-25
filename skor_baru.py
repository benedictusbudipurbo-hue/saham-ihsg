"""SKOR BARU (pengguna 23 Des 2026: "tingkatkan keakuratan, cari penyebabnya").

Penyebab skor teknikal lama setara tebakan (alat_uji/uji_akurasi.py, PROTOKOL_akurasi.txt): komponennya hampir semua mengukur tren yang sama
(MA50, MA20, RSI berkorelasi 0,5-0,65), bobotnya dikarang +1/-1, dan volume melonjak saat naik + MACD + RSI "sehat" justru berlawanan dengan
gerak besoknya. Skor baru = 13 ciri harga/volume dijadikan peringkat antar saham pada tanggal yang sama, bobotnya dari regresi data 2011-2018 SAJA
(bobot_skor.json, DIBEKUKAN), diuji sekali di 2019-2026. Ramalannya RELATIF: mengalahkan / kalah dari saham biasa, bukan "harga pasti naik".
Hanya dipakai pada saham likuid (median transaksi 60 hari >= Rp1 M). Harga hari ini yang diunduh < 16:45 WIB dibuang (bukan penutupan).
Hasil: hasil/skor_baru.html + skor_baru.json (dibaca rapor_ramalan.py); arsip_skor/<tgl>.json dikunci sekali per hari bursa (awan).
Alat belajar, bukan nasihat investasi.
"""
import glob, html, json, os, statistics as st
from datetime import datetime
from multiprocessing import Pool

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
HS = (1, 5, 20)
CIRI = ["r1", "r5", "r20", "r60", "mom12", "dd52", "vol60", "posisi", "volx", "ma50", "ma200", "nilai", "harga"]
MUNDUR = 80         # hari bursa terakhir yang dihitung (60 dinilai + 20 hari hasil)
# uji 2019-2026 (23 Des 2026, uji_akurasi.py): (atas, biasa, bawah, biasa, selisih rata-rata atas %)
UJI = {1: (54.0, 46.9, 52.6, 47.2, 0.13), 5: (55.4, 49.4, 54.8, 49.3, 0.05), 20: (56.7, 49.7, 56.3, 49.7, 0.19)}
LAMA = {1: (46.7, 46.8, 46.1, 47.3), 5: (49.8, 49.3, 49.3, 49.4), 20: (50.7, 49.7, 50.2, 49.7)}
e = html.escape


def muat(berkas):
    """bar terbaru dari beberapa folder cache; bar hari ini yang diunduh sebelum 16:45 dibuang."""
    terbaik = []
    for p in berkas:
        try:
            b = [x for x in json.load(open(p)) if x.get("c") and x.get("h") and x.get("l")]
            u = datetime.fromtimestamp(os.path.getmtime(p))
        except Exception:
            continue
        while b and b[-1]["t"] >= u.date().isoformat() and (u.hour, u.minute) < (16, 45):
            b.pop()
        if b and (not terbaik or b[-1]["t"] >= terbaik[-1]["t"]):
            terbaik = b
    return terbaik


def ciri(b, c, nl, i):
    """13 ciri pada bar i, hanya memakai data s.d. bar i. None bila tidak layak."""
    v = b[i].get("v") or 0
    if i < 260 or not v or abs(c[i] / c[i - 1] - 1) >= .35:
        return None
    med = st.median(nl[i - 59:i + 1])
    if med < 1e9:
        return None
    sg = st.pstdev([c[j] / c[j - 1] - 1 for j in range(i - 59, i + 1)])
    if not sg:
        return None
    h, l = b[i]["h"], b[i]["l"]
    v20 = sum((x.get("v") or 0) for x in b[i - 19:i + 1]) / 20
    return [c[i] / c[i - 1] - 1, c[i] / c[i - 5] - 1, c[i] / c[i - 20] - 1, c[i] / c[i - 60] - 1, c[i - 20] / c[i - 250] - 1,
            c[i] / max(c[i - 249:i + 1]), sg, (c[i] - l) / (h - l) if h > l else .5, v / v20 if v20 else 1,
            c[i] / (sum(c[i - 49:i + 1]) / 50), c[i] / (sum(c[i - 199:i + 1]) / 200), med, c[i]]


def satu(a):
    k, berkas = a
    b = muat(berkas)[-(MUNDUR + 262):]
    c = [x["c"] for x in b]; nl = [(x.get("v") or 0) * x["c"] for x in b]; out = []
    for i in range(max(260, len(b) - MUNDUR), len(b)):
        f = ciri(b, c, nl, i)
        if f:
            out.append((b[i]["t"], k, c[i], f, [c[i + h] / c[i] - 1 if i + h < len(b) else None for h in HS]))
    return out


def rank(xs):
    n = len(xs); o = sorted(range(n), key=xs.__getitem__); r = [0.0] * n; i = 0
    while i < n:
        j = i
        while j + 1 < n and xs[o[j + 1]] == xs[o[i]]:
            j += 1
        for q in range(i, j + 1):
            r[o[q]] = (i + j) / 2 / (n - 1) - .5
        i = j + 1
    return r


def hitung():
    """{tgl: [{k, c, s: {h: skor}, l: {h: 'A'/'B'/''}, y: {h: hasil}}]} untuk hari-hari terakhir."""
    W = json.load(open(os.path.join(FOLDER, "bobot_skor.json")))
    fs = {}
    for d in sorted(glob.glob(os.path.join(FOLDER, "cache", "20*")))[-2:]:
        for p in glob.glob(os.path.join(d, "*_15th.json")):
            k = os.path.basename(p)[:-10]
            if k != "IHSG":
                fs.setdefault(k, []).append(p)
    with Pool(max(2, (os.cpu_count() or 2) - 1)) as pl:
        hs = pl.map(satu, sorted(fs.items()), chunksize=12)
    per = {}
    for x in (y for h in hs for y in h):
        per.setdefault(x[0], []).append(x)
    out = {}
    for t, xs in sorted(per.items()):
        if len(xs) < 100:
            continue
        R = list(zip(*[rank([x[3][j] for x in xs]) for j in range(len(CIRI))]))
        rows = [{"k": x[1], "c": x[2], "s": {}, "l": {}, "y": dict(zip(HS, x[4])), "r": r, "sg": x[3][6]} for x, r in zip(xs, R)]
        for h in HS:
            w = [W[str(h)][c] for c in CIRI]
            s = [sum(a * b for a, b in zip(w, r)) for r in R]; u = sorted(s); q = len(s) // 5
            for z, v in zip(rows, s):
                z["s"][h] = v; z["l"][h] = "A" if v >= u[-q] else "B" if v <= u[q - 1] else ""
        out[t] = rows
    return out


def tulis_label(H):
    """hasil/skor_baru_label.json {t, l: {kode: 3 huruf A/B/- untuk 1/5/20 hari}}; dibaca laporan_ihsg, penutupan dan dasbor."""
    t = max(H); d = {"t": t, "l": {z["k"]: "".join(z["l"][h] or "-" for h in HS) for z in H[t]}}
    os.makedirs(HASIL, exist_ok=True)
    with open(os.path.join(HASIL, "skor_baru_label.json"), "w") as f:
        json.dump(d, f)
    with open(os.path.join(HASIL, "skor_baru_nilai.json"), "w") as f:      # skor 20 hari untuk urutan portofolio program (latihan.py)
        json.dump({z["k"]: round(z["s"][20], 5) for z in H[t]}, f)
    with open(os.path.join(HASIL, "gejolak_tingkat.json"), "w") as f:      # tingkat gejolak 0-4 antar saham likuid + gejolak harian (naik_turun.py)
        json.dump({"t": t, "l": {z["k"]: [min(4, int((z["r"][6] + .5) * 5)), round(z["sg"], 5)] for z in H[t]}}, f)
    return d


def nilai(H, h, ts):
    n = [0, 0, 0, 0]; pa, pb, tg, ua = [], [], 0, []
    for t in ts:
        d = [z for z in H[t] if z["y"][h] is not None]
        if len(d) < 100:
            continue
        y = [z["y"][h] for z in d]; m = st.median(y); tg += 1
        A = [z for z in d if z["l"][h] == "A"]; B = [z for z in d if z["l"][h] == "B"]
        n[0] += sum(z["y"][h] > m for z in A); n[1] += len(A); n[2] += sum(z["y"][h] < m for z in B); n[3] += len(B)
        pa.append(sum(v > m for v in y) / len(y)); pb.append(sum(v < m for v in y) / len(y))
        if A:
            ua.append(st.fmean(z["y"][h] for z in A) - st.fmean(y))
    if not tg or not n[1] or not n[3]:
        return None
    return {"tgl": tg, "n_atas": n[1], "atas": n[0] / n[1], "atas_biasa": st.fmean(pa), "n_bawah": n[3], "bawah": n[2] / n[3],
            "bawah_biasa": st.fmean(pb), "unggul": st.fmean(ua)}


ALASAN = {"r5": ("sudah turun 5 hari", "sudah naik 5 hari"), "dd52": ("jauh dari puncak 52 minggu", "dekat puncak 52 minggu"),
          "vol60": ("gejolak rendah", "gejolak tinggi"), "posisi": ("tutup dekat harga terendah hari itu", "tutup dekat harga tertinggi hari itu"),
          "ma200": ("di bawah MA200", "di atas MA200"), "mom12": ("lemah 12 bulan", "kuat 12 bulan"), "r20": ("turun 20 hari", "naik 20 hari"),
          "volx": ("volume sepi", "volume ramai"), "nilai": ("transaksi relatif kecil", "transaksi besar"), "r1": ("turun hari itu", "naik hari itu")}


def alasan(z, h, W):
    x = sorted(((W[str(h)][c] * r, c, r) for c, r in zip(CIRI, z["r"]) if c in ALASAN), reverse=z["l"][h] == "A")[:3]
    return ", ".join(ALASAN[c][1 if r > 0 else 0] for _, c, r in x)


def pasar_biasa(H):
    """Skor pasar biasa (calon, bobot_biasa.json dikunci 24 Des 2026, PROTOKOL_anomali.txt HD): hanya untuk hari ketika pasar TIDAK tegang.
    -> (halaman, data arsip). Nilai nyata = 20% teratas dikurangi rata-rata saham likuid, 20 hari, hanya hari sejak dikunci."""
    import pasar_tegang as PT
    I = [x for x in json.load(open(max(glob.glob(os.path.join(FOLDER, "cache", "20*", "IHSG_15th.json"))))) if x.get("c")]; c = [x["c"] for x in I]; ix = {x["t"]: i for i, x in enumerate(I)}
    w = list(json.load(open(os.path.join(FOLDER, "bobot_biasa.json")))["20"].values()); akhir = max(H); tg, g, b, d = PT.rinci(c, ix.get(akhir, len(c) - 1))
    atas = lambda t: sorted(H[t], key=lambda z: -sum(p * q for p, q in zip(w, z["r"])))[:len(H[t]) // 5]; R = {True: [], False: []}
    for t in H:
        if t >= "2026-12-24" and t in ix:
            y = [z["y"][20] for z in H[t] if z["y"][20] is not None]; a = [z["y"][20] for z in atas(t) if z["y"][20] is not None]
            if len(y) >= 50 and a:
                R[PT.rinci(c, ix[t])[0]].append(sum(a) / len(a) - sum(y) / len(y))
    pk = lambda x, n=1: f"{x:+.{n}f}".replace(".", ",").replace("-", "−"); xs = atas(akhir)
    o = [f'<div class="kotak" id="biasa"><h3>Keadaan pasar: {"tegang" if tg else "biasa"}</h3><p>Gejolak IHSG 20 hari {pk(g).lstrip("+")}% per hari (batas tegang {pk(b).lstrip("+")}%), dan IHSG {pk(d, 0)}% dari puncak setahun (batas −15%).</p>'
         '<p><b>Skor pasar biasa (calon kuat).</b> Belajar hanya dari hari ketika pasar tidak tegang. Dalam uji 2019–2026, 20% saham teratas unggul rata-rata 1,3% dalam 20 hari dari saham likuid lain saat pasar biasa, atau ±0,7% sesudah biaya. '
         'Saat pasar tegang keunggulannya hilang (0,1%). Aturan portofolionya: tiap awal bulan, pegang 20% teratas bila pasar biasa, uang tunai bila tegang (<a href="pembanding.html#portofolio">hasil uji dan kelemahannya</a>). Uang tunai di sini meredam penurunan, bukan menambah hasil (<a href="pembanding.html#jumlah">rinciannya</a>).</p>']
    if tg:
        o.append('<p><b>Sekarang pasar tegang: menurut aturan ini posisinya uang tunai, jadi daftar sahamnya tidak ditampilkan.</b> Daftar muncul sendiri bila keadaan kembali biasa.</p>')
    else:
        o.append('<p>20% teratas hari ini: ' + ", ".join(f'<a href="emiten/{e(z["k"])}.html">{e(z["k"])}</a>' for z in xs) + '. "Unggul" dibanding saham lain, bukan pasti naik.</p>')
    n = {k: (f"{pk(100 * sum(v) / len(v))}% dari {len(v)} hari" if v else "belum ada hasil") for k, v in R.items()}
    o.append(f'<p class="redup">Rapor nyata sejak 24 Des 2026: pasar biasa {n[False]}; pasar tegang {n[True]}. <a href="pembanding.html#anomali">Hasil uji</a>. Bukan saran.</p></div>')
    return "".join(o), {"tegang": tg, "atas": [z["k"] for z in xs]}


def status_gugur():
    try:
        import penilai
        return penilai.kalimat()
    except Exception as x:
        print("Penilai gagal:", x); return "penilai gagal dihitung hari ini"


def dekat_puncak(H):
    """Aturan dekat puncak setahun (PEMBANDING, DIKUNCI 24 Des 2026, PROTOKOL_nyata.txt ND, diturunkan di PROTOKOL_puncak.txt): 20% saham likuid dengan harga tutup / puncak tutup 250 hari tertinggi.
    -> (halaman, daftar untuk arsip). Nilai nyata 20 hari bursa hanya untuk hari sejak dikunci."""
    I = [x for x in json.load(open(max(glob.glob(os.path.join(FOLDER, "cache", "20*", "IHSG_15th.json"))))) if x.get("c")]; c = [x["c"] for x in I]; ix = {x["t"]: i for i, x in enumerate(I)}
    j = CIRI.index("dd52"); akhir = max(H); atas = lambda t: sorted(H[t], key=lambda z: (-z["r"][j], z["k"]))[:len(H[t]) // 5]; A, B = [], []
    for t in H:
        if t >= "2026-12-24" and t in ix and ix[t] + 20 < len(c):
            y = [z["y"][20] for z in H[t] if z["y"][20] is not None]; a = [z["y"][20] for z in atas(t) if z["y"][20] is not None]
            if len(y) >= 50 and a:
                A.append(sum(a) / len(a) - sum(y) / len(y)); B.append(sum(a) / len(a) - c[ix[t] + 20] / c[ix[t]] + 1)
    pk = lambda x: f"{100 * x:+.1f}".replace(".", ",").replace("-", "−"); xs = atas(akhir)
    ny = f"rata-rata {pk(sum(A) / len(A))}% terhadap saham likuid lain dan {pk(sum(B) / len(B))}% terhadap IHSG dalam 20 hari bursa, dari {len(A)} hari" if A else "belum ada yang genap 20 hari bursa"
    return ('<div class="kotak" id="puncak"><h3>Dekat puncak setahun (pembanding, paling mendekati lolos)</h3><p><b>Aturan:</b> tiap bulan pegang 20% saham likuid yang harganya paling dekat dengan puncak tutup setahun. Hanya satu angka, tanpa rumus gabungan. '
            'Dalam uji sesudah biaya ia mengalahkan IHSG pada 15 dari 16 percobaan sejak 2004 dan mengalahkan skor 13 ciri pada 14 dari 16 (<a href="pembanding.html#nyata">hasil dan kelemahannya</a>).</p>'
            f'<p><b>Rapor nyata sejak dikunci 24 Des 2026:</b> {ny}. Hasil beberapa bulan belum membuktikan apa pun; perlu sekitar 3 sampai 7 tahun, dan <a href="pembanding.html#penilai">batas gugurnya</a> sudah dikunci: {status_gugur()}.</p><p><a href="kerja_bulanan.html">Jalankan sebagai latihan bulanan</a>: tahan, jual, beli, dan jumlah lotnya.</p><details><summary>{len(xs)} saham yang memenuhi pada {akhir}</summary><p>' + ", ".join(f'<a href="emiten/{e(z["k"])}.html">{e(z["k"])}</a>' for z in xs) + '</p></details>'
            '<p class="redup">Belum terbukti: aturan ini dipilih sesudah melihat hasil uji, dan <a href="pembanding.html#kokoh">uji kerapuhannya</a> meleset tipis di dua syarat. Dalam uji keunggulannya muncul saat pasar biasa, dan hampir tidak ada saat pasar tegang. Keunggulannya milik kelompok besar selama bertahun-tahun, bukan tiap saham; dalam uji nilainya pernah turun lebih dari 30%. Bukan saran beli.</p></div>'), [z["k"] for z in xs]


def main():
    H = hitung(); lbl = tulis_label(H); ts = sorted(H); akhir = ts[-1]; W = json.load(open(os.path.join(FOLDER, "bobot_skor.json")))
    pc = lambda x: f"{100 * x:.0f}%"; pk = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")
    nm = {1: "1 hari", 5: "5 hari", 20: "20 hari"}
    nyata = {h: nilai(H, h, ts) for h in HS}
    kem = {h: next(((t, r) for t in reversed(ts) for r in [nilai(H, h, [t])] if r), None) for h in HS}
    try:
        hal_b, ars_b = pasar_biasa(H)
    except Exception as x:
        hal_b, ars_b = "", None; print("Pasar biasa gagal:", x)
    try:
        hal_p, ars_p = dekat_puncak(H); hal_b += hal_p
    except Exception as x:
        ars_p = None; print("Dekat puncak gagal:", x)
    try:
        import pilih250
        ars_250 = pilih250.pilih(ars_p or [], akhir)
    except Exception as x:
        ars_250 = None; print("Pilih 250 gagal:", x)
    # arsip dikunci
    f = os.path.join(FOLDER, "arsip_skor") if os.environ.get("GITHUB_ACTIONS") else os.path.join(HASIL, "arsip_skor_lokal")
    os.makedirs(f, exist_ok=True); p = os.path.join(f, akhir + ".json")
    if not os.path.exists(p):
        json.dump({"t": akhir, "dibuat": datetime.now().isoformat(timespec="minutes"),
                   "label": lbl["l"], "biasa": ars_b, "puncak": ars_p, "puncak250": ars_250}, open(p, "w"), indent=0)
    o = ["""<style>.sb{border-collapse:collapse;width:100%}.sb td,.sb th{padding:6px 8px;border-bottom:1px solid #30363d;text-align:right;font-size:13px}.sb .ki{text-align:left}
.gulir{overflow-x:auto}.redup{color:#8b949e}.kotak{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px 16px;margin:14px 0}.kotak h3{margin:0 0 6px;font-size:18px}</style>""",
         '<nav><a href="index.html">&#8962; beranda</a> · <a href="rapor.html">rapor ramalan</a> · <a href="petunjuk.html">cara pakai</a></nav>',
         f'<h2 style="font-size:24px;margin:8px 0">Skor baru: saham mana yang cenderung unggul</h2><p class="redup">Harga penutupan {akhir}, {len(H[akhir])} saham likuid. '
         'Skor ini membandingkan saham dengan saham lain pada hari yang sama. "Unggul" = geraknya di atas saham biasa (median); bila seluruh pasar turun, saham unggul pun bisa turun.</p>',
         '<div class="kotak"><h3>Seberapa tepat</h3><div class="gulir"><table class="sb"><tr><th class="ki">Jangka</th><th>20% teratas unggul</th><th>Tebakan</th><th>20% terbawah tertinggal</th><th>Tebakan</th><th class="ki">Sumber</th></tr>']
    for h in HS:
        u, l, r = UJI[h], LAMA[h], nyata[h]
        o.append(f'<tr><td class="ki"><b>{nm[h]}</b></td><td><b>{pk(u[0])}%</b></td><td class="redup">{pk(u[1])}%</td><td><b>{pk(u[2])}%</b></td><td class="redup">{pk(u[3])}%</td><td class="ki">uji 2019–2026 (bobot dari 2011–2018)</td></tr>')
        if r:
            o.append(f'<tr><td class="ki"></td><td>{pc(r["atas"])}</td><td class="redup">{pc(r["atas_biasa"])}</td><td>{pc(r["bawah"])}</td><td class="redup">{pc(r["bawah_biasa"])}</td><td class="ki">{r["tgl"]} hari bursa terakhir</td></tr>')
        o.append(f'<tr class="redup"><td class="ki"></td><td>{pk(l[0])}%</td><td>{pk(l[1])}%</td><td>{pk(l[2])}%</td><td>{pk(l[3])}%</td><td class="ki">skor teknikal lama, uji yang sama</td></tr>')
    o.append('</table></div><p><b>Lebih tepat bukan berarti untung.</b> Rata-rata keunggulan 20% teratas di uji hanya '
             + ", ".join(f'+{pk(UJI[h][4], 2)}% ({nm[h]})' for h in HS) + ', di bawah biaya jual-beli ±0,4%. Pakai sebagai pertimbangan waktu untuk saham yang memang sudah dipilih, bukan alasan jual-beli harian.</p></div>')
    o.append(hal_b)
    if kem[1]:
        t, r = kem[1]
        o.append(f'<div class="kotak"><h3>Label {t} → penutupan sesudahnya</h3><p>20% teratas ({r["n_atas"]} saham): <b>{pc(r["atas"])}</b> unggul, tebakan {pc(r["atas_biasa"])}. '
                 f'20% terbawah ({r["n_bawah"]} saham): <b>{pc(r["bawah"])}</b> tertinggal, tebakan {pc(r["bawah_biasa"])}. Satu hari saja; hasilnya naik turun.</p></div>')
    o.append('<div class="kotak"><h3>Mengapa skor lama tidak tepat</h3><ol style="margin:4px 0 0 18px;padding:0"><li>Lima komponennya hampir semua mengukur tren yang sama, jadi satu pendapat dihitung berkali-kali.</li>'
             '<li>Beberapa tandanya terbalik untuk besok: volume melonjak saat naik, RSI "sehat" dan MACD positif justru diikuti gerak yang sedikit lebih lemah.</li>'
             '<li>Bobotnya +1/−1, tidak pernah dicocokkan dengan data.</li><li>Ia menebak arah mutlak, padahal arah harian terutama ditentukan seluruh pasar: pada hari buruk 19% saham naik, pada hari baik 61%.</li></ol></div>')
    for h in HS:
        xs = sorted(H[akhir], key=lambda z: -z["s"][h])
        for jd, ys in ((f"{nm[h]}: 15 skor tertinggi (cenderung unggul)", xs[:15]), (f"{nm[h]}: 15 skor terendah (cenderung tertinggal)", xs[::-1][:15])):
            o.append(f'<details class="kotak"{" open" if h == 5 else ""}><summary><b>{jd}</b></summary><div class="gulir"><table class="sb"><tr><th class="ki">Saham</th><th>Harga</th><th class="ki">Ciri yang paling menentukan</th></tr>'
                     + "".join(f'<tr><td class="ki"><a href="emiten/{e(z["k"])}.html">{e(z["k"])}</a></td><td>{z["c"]:,.0f}</td><td class="ki">{e(alasan(z, h, W))}</td></tr>'.replace(",", ".", 1 if z["c"] >= 1000 else 0) for z in ys)
                     + '</table></div></details>')
    o.append('<p class="redup">Keterbatasan: uji hanya memuat saham yang masih tercatat sekarang. Bobot dibekukan dan tidak disetel ulang dari hasil harian. Alat belajar, bukan nasihat investasi; program ini bukan penasihat berlisensi.</p>')
    import ringkasan as RK
    open(os.path.join(HASIL, "skor_baru.html"), "w", encoding="utf-8").write(RK.halaman("Skor baru", "".join(o)))
    json.dump({"t": akhir, "nyata": nyata, "kemarin": kem, "uji": UJI, "lama": LAMA}, open(os.path.join(HASIL, "skor_baru.json"), "w"), indent=0)
    print(f"Skor baru: {akhir}, {len(H[akhir])} saham;", "; ".join(f"{nm[h]} atas {pc(r['atas'])} vs {pc(r['atas_biasa'])}, bawah {pc(r['bawah'])} vs {pc(r['bawah_biasa'])} ({r['tgl']} hari)" for h, r in nyata.items() if r))


if __name__ == "__main__":
    main()
