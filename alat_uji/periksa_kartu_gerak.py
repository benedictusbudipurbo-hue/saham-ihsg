# Memeriksa kotak "Batas gerak harga" untuk semua saham + membuat hasil/emiten/EMTK_uji.html. python alat_uji/periksa_kartu_gerak.py <cache>
import csv, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import batas_gerak as B, pembanding as P
if __name__ == "__main__":
    Q, A, _ = B.hitung(sys.argv[1]); PP = {r["kode"]: r["papan"] for r in csv.DictReader(open("daftar_emiten.csv", encoding="utf-8"))}; n = e = 0; ak = max(x[0] for x in A.values())
    for k, x in A.items():
        w = B.batas_saham(Q, x)
        if w and x[0] == ak:
            n += 1; a, b = [int(z.replace(".", "")) for z in re.findall(r'<b class="(?:pos|neg)">Rp([\d.]+)', P.kotak_gerak(x, w, PP.get(k, "")))]
            if not (b <= x[1] <= a) or a / x[1] > 1.36: e += 1; print("aneh", k, x[1], a, b)
    print("kartu", n, "aneh", e); s = open("hasil/emiten/EMTK.html", encoding="utf-8").read()
    s = s if "<!--BATAS-->" in s else s.replace("</main>", "<!--BATAS--></main>", 1); open("hasil/emiten/EMTK_uji.html", "w", encoding="utf-8").write(s.replace("<!--BATAS-->", P.kotak_gerak(A["EMTK"], B.batas_saham(Q, A["EMTK"]), "Utama")))
