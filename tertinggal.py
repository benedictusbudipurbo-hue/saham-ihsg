"""Tanda "tertinggal jauh saat pasar naik" (pengguna 28 Des 2026: "Ya, pasang"). CALON tanda JANGAN BELI, bukan alasan menjual. Dasar: PROTOKOL_pencari.txt (putaran 129, X1).

Definisi DIKUNCI 28 Des 2026, sama dengan alat_uji/uji_jauhpuncak.py X1: saham ramai (nilai tengah 60 hari >= Rp1 M, diperdagangkan >= 45 dari 60 hari, tanpa lompatan data 250 hari), sepertiga dengan transaksi terkecil dibuang, lalu
 1 harga / tutup tertinggi 250 hari di sepertiga terendah; 2 rata-rata 50 hari / rata-rata 200 hari di sepertiga terendah; 3 pasar naik.
PASAR NAIK harian: indeks rata-rata kenaikan saham ramai per 20 hari bursa, sekarang >= rata-rata 10 titik terakhirnya (di alat uji titiknya akhir bulan).
SELALU tampilkan: tidak berlaku saat pasar turun, 36 dari 100 tetap unggul, bukan alasan menjual.
Dipanggil naik_turun.py sesudah bendera; `python tertinggal.py` memasang ulang (pratinjau lokal).
"""
import glob, json, os, re, statistics as st
FOLDER = os.path.dirname(os.path.abspath(__file__)); HASIL = os.path.join(FOLDER, "hasil")


def layak(b, i):
    """saham ramai pada baris i"""
    return i >= 59 and st.median(x[2] for x in b[i-59:i+1]) >= 1e9 and sum(x[2] > 0 for x in b[i-59:i+1]) >= 45


def pasar(D, K):
    """(naik?, indeks sekarang / rata-rata 10 titik) dari 10 potongan 20 hari yang berakhir di hari terakhir K"""
    v = 1.0; L = []
    for z in range(9, -1, -1):
        t0, t1 = K[-1-20*(z+1)], K[-1-20*z]; g = []
        for b, ix in D.values():
            i, j = ix.get(t1), ix.get(t0)
            if i is not None and j is not None and layak(b, i) and .1 < b[i][1]/b[j][1] < 10: g.append(min(3, b[i][1]/b[j][1]))
        if len(g) < 30: return None
        v *= st.fmean(g); L.append(v)
    return L[-1] >= st.fmean(L), L[-1]/st.fmean(L)-1


def hitung(cache, sampai="9"):
    """-> (keadaan pasar, {kode: (kena?, dekat puncak, batas, MA50/200, batas)})"""
    D = {}; K = [x["t"] for x in json.load(open(os.path.join(cache, "IHSG_15th.json"))) if x.get("c") and x["t"] <= sampai]
    for p in glob.glob(os.path.join(cache, "*_15th.json")):
        k = os.path.basename(p)[:-10]
        if k == "IHSG": continue
        b = [(x["t"], x["c"], x["c"]*(x.get("v") or 0)) for x in json.load(open(p)) if x.get("c") and x["t"] <= sampai][-420:]
        if len(b) >= 251: D[k] = (b, {x[0]: i for i, x in enumerate(b)})
    X = {}
    for k, (b, _) in D.items():
        c = [x[1] for x in b[-250:]]
        if b[-1][0] < K[-6] or not layak(b, len(b)-1) or any(not .4 <= c[i]/c[i-1] <= 2.5 for i in range(1, 250)): continue
        X[k] = (c[-1]/max(c), st.fmean(c[-50:])/st.fmean(c[-200:]), st.fmean(x[2] for x in b[-60:]))
    if len(X) < 60: return None, {}
    A = sorted(X, key=lambda k: X[k][2])[len(X)//3:]; n = len(A)//3; j = sorted(A, key=lambda k: X[k][0]); m = sorted(A, key=lambda k: X[k][1]); J, M = set(j[:n]), set(m[:n])
    return pasar(D, K), {k: (k in J and k in M, X[k][0], X[j[n-1]][0], X[k][1], X[m[n-1]][1]) for k in A}


def kotak(x, ps):
    ya = ps[0]; q = lambda v: f"{100*v:.0f}%"; s = lambda v: f"{100*(v-1):+.0f}%".replace("-", "−")
    B = ((True, "Jauh dari puncak setahun", f"harganya {q(x[1])} dari harga tertinggi setahun; sepertiga terjauh berarti {q(x[2])} atau kurang"),
         (True, "Tren menengahnya paling lemah", f"rata-rata 50 hari {s(x[3])} dibanding rata-rata 200 hari; sepertiga terlemah berarti {s(x[4])} atau kurang"),
         (ya, "Pasar sedang naik", f"rata-rata saham ramai {q(abs(ps[1]))} di {'atas' if ps[1] >= 0 else 'bawah'} rata-rata 200 hari terakhirnya"))
    return ('<!--TERTINGGAL--><div class="kotak" id="tertinggal"><h3>Tertinggal jauh saat pasar naik: ' + ('<span style="color:#f0883e">berlaku sekarang</span>' if ya else '<span class="redup">belum berlaku</span>') + '</h3><ul style="list-style:none;padding:0;margin:8px 0">'
            + "".join(f'<li style="margin:7px 0">{"✔️" if a else "▫️"} {n}<br><span class="redup" style="font-size:12px">{t}</span></li>' for a, n, t in B) + "</ul>"
            + ("<p>Saat pasar naik, saham seperti ini <b>kalah dari rata-rata saham lain pada 64 dari 100 kejadian</b> dalam 60 hari. Selisihnya 3,8% di Indonesia 2004–2026. Harapan wajarnya lebih kecil: sekitar 1,4%, dan kalah pada 59 dari 100, menurut delapan bursa yang dipakai menguji ulang.</p><p>Gunanya: jangan membeli hanya karena sahamnya belum ikut naik.</p>" if ya
               else "<p>Saham ini memenuhi dua syarat pertama, tetapi <b>pasarnya sedang turun, dan pada keadaan itu tanda ini tidak berguna</b>. Bila pasar kembali naik dan saham ini tetap di sini, tandanya baru berlaku.</p>")
            + '<p class="redup">Status calon, bukan alasan menjual: 36 dari 100 tetap mengalahkan saham lain. Bukan saran. <a href="../pembanding.html#pencari">Buktinya</a></p></div><!--/TERTINGGAL-->')


def pasang(cache):
    ps, O = hitung(cache); n = lc = 0
    for p in glob.glob(os.path.join(HASIL, "emiten", "*.html")):
        k = os.path.basename(p)[:-5]
        if k == "index": continue
        h = open(p, encoding="utf-8", newline="").read(); b = re.sub(r"<!--TERTINGGAL-->.*?<!--/TERTINGGAL-->|<!--TERTINGGALL-->.*?<!--/TERTINGGALL-->", "", h, flags=re.S)
        if ps and k in O and O[k][0]:
            for j in ("<!--/BENDERA-->", "<!--/JATUH6-->"):
                if j in b: b = b.replace(j, j+kotak(O[k], ps), 1); n += 1; break
            if ps[0]: b, i = re.subn(r'(<div class="redup">[^<]+ · [^<]+</div>)', lambda m: m.group(1)+"<!--TERTINGGALL--><a href='#tertinggal' title='Saat pasar naik, saham seperti ini lebih sering tertinggal; bukan alasan menjual' style='display:inline-block;margin:6px 6px 0 0;padding:3px 10px;border-radius:12px;background:#2b2112;color:#f0b072;border:1px solid #f0883e;font-size:12px;text-decoration:none'>🐢 tertinggal saat pasar naik</a><!--/TERTINGGALL-->", b, count=1); lc += i
        if b != h:
            with open(p, "w", encoding="utf-8", newline="") as f: f.write(b)
    print(f"Tertinggal saat pasar naik: pasar {'NAIK' if ps and ps[0] else 'TURUN' if ps else '?'} {100*ps[1] if ps else 0:+.1f}%, {n} kartu, {lc} tanda di kepala")


if __name__ == "__main__":
    from aturan_hari_ini import cache_terbaru
    pasang(cache_terbaru())
