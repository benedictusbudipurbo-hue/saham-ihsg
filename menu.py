"""Bilah menu yang SAMA di semua halaman (pengguna 24 Des 2026: "revisi menu agar terlihat mudah digunakan dan mudah dimengerti").
Dijalankan sesudah buat_beranda.py. HP: menempel di bawah layar; laptop: di atas halaman. Aman dijalankan berulang (penanda MENU)."""
import glob, os, re
from multiprocessing.dummy import Pool
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hasil")
BUTIR = [("🏠", "Beranda", "index.html"), ("🔎", "Saham", "emiten/index.html"), ("📋", "Hari ini", "penutupan.html"), ("🎓", "Latihan", "index.html#latihan"), ("⚖️", "Bukti", "index.html#bukti")]
LATIHAN = {"latihan.html", "kerja_bulanan.html", "candle.html"}
BUKTI = {"yang_bertahan.html", "pembanding.html", "rapor.html", "uji_backtest.html", "skor_baru.html"}
GAYA = ("<style>html{scroll-padding-top:56px}.mnu{display:flex;max-width:1100px;margin:0 auto;background:#161b22;border-bottom:1px solid #30363d;font:14px/1.2 system-ui,sans-serif}.mnu a{flex:1;text-align:center;padding:11px 4px;color:#c9d1d9;text-decoration:none;white-space:nowrap}"
        ".mnu a:hover{background:#21262d}.mnu a[aria-current]{color:#fff;font-weight:700;box-shadow:inset 0 -3px #1f6feb}.mnu i{font-style:normal;margin-right:6px}"
        "@media(max-width:760px){.mnu{position:fixed;left:0;right:0;bottom:0;z-index:50;border:0;border-top:1px solid #30363d;padding-bottom:env(safe-area-inset-bottom)}.mnu a{padding:7px 2px 8px;font-size:12px}.mnu i{display:block;margin:0 0 2px;font-size:18px}.mnu a[aria-current]{box-shadow:inset 0 3px #1f6feb}body{padding-bottom:72px!important}}"
        "@media print{.mnu{display:none!important}body{padding-bottom:0!important}}</style>")
LAMA = re.compile(r"<!--MENU-->.*?<!--/MENU-->", re.S); BODI = re.compile(r"<body[^>]*>", re.I)


def aktif(rel):
    if rel == "index.html": return "Beranda"
    if rel.startswith("emiten/"): return "Saham"
    if rel == "penutupan.html": return "Hari ini"
    return "Latihan" if rel in LATIHAN else "Bukti" if rel in BUKTI else ""


def bilah(rel):
    d = "../" if "/" in rel else ""; ak = aktif(rel)
    return "<!--MENU-->" + GAYA + '<div class="mnu" role="navigation" aria-label="Menu utama">' + "".join(f'<a href="{d}{u}"{" aria-current=page" if n == ak else ""}><i aria-hidden="true">{i}</i>{n}</a>' for i, n, u in BUTIR) + "</div><!--/MENU-->"


def satu(p):
    rel = os.path.relpath(p, H).replace(os.sep, "/")
    with open(p, encoding="utf-8", newline="") as f:
        h = f.read()
    z = LAMA.sub("", h); m = BODI.search(z)
    if not m:
        return 0
    z = z[:m.end()] + bilah(rel) + z[m.end():]
    if z != h:
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(z)
    return 1


if __name__ == "__main__":
    P = glob.glob(os.path.join(H, "*.html")) + glob.glob(os.path.join(H, "emiten", "*.html"))
    with Pool(4) as pl:
        n = sum(pl.map(satu, P))
    print(f"Menu dipasang di {n} dari {len(P)} halaman.")
