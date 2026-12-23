"""LATIHAN (mock trading) DENGAN PANDUAN PROGRAM (pengguna 23 Des 2026: "bagaimana kalau kita buat mock trading untuk latihan", "dengan panduan program yang anda buat").

hasil/latihan.html (latihan_isi.html) + hasil/latihan.json (120 hari bursa terakhir: buka, tutup, MA200 tiap saham likuid + label panduan).
Uang dan order pengguna HANYA di browser (localStorage saham.latihan). Tidak ada order sungguhan, tidak terhubung ke sekuritas.
Aturan main: order dieksekusi di harga BUKA hari bursa pertama sesudah order dibuat, digeser 1 fraksi ke arah rugi, biaya beli 0,15% / jual 0,25%.

PORTOFOLIO PROGRAM (lawan latihan), aturan dibekukan 23 Des 2026: modal Rp100 juta, paling banyak 10 saham @10%. Beli: fundamental kuat, tutup di atas MA200,
skor baru 20 hari bukan "tertinggal", transaksi >= Rp1 M/hari, urut skor baru 20 hari. Jual: tutup di bawah MA200, atau fundamental jadi lemah. Sisa uang diam.
Catatan `arsip_latihan/program.json` ditulis awan (laptop: hasil/arsip_latihan_lokal). Alat belajar, bukan nasihat investasi.
"""
import glob, json, os
from multiprocessing import Pool

import rencana as RC
import skor_baru as SB

FOLDER = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(FOLDER, "hasil")
HARI = 120
BB, BJ, MODAL, SLOT = .0015, .0025, 100_000_000, 10


def fraksi(h):
    return 1 if h < 200 else 2 if h < 500 else 5 if h < 2000 else 10 if h < 5000 else 25


def baca(a):
    k, ps = a
    b = SB.muat(ps)[-(HARI + 205):]
    if len(b) < 60:
        return k, None
    ps_ = [0.0]
    for x in b:
        ps_.append(ps_[-1] + x["c"])
    return k, {x["t"]: (x.get("o") or x["c"], x["c"], (ps_[i + 1] - ps_[i - 199]) / 200 if i >= 199 else None, x.get("v") or 0) for i, x in enumerate(b)}


def ihsg():
    """tutup IHSG {tgl: c}; dari cache terbaru yang memuatnya, bar hari ini sebelum 16:45 dibuang."""
    o = {}
    for d in sorted(glob.glob(os.path.join(FOLDER, "cache", "20*")))[-2:]:
        p = os.path.join(d, "IHSG_15th.json")
        if os.path.exists(p):
            from datetime import datetime
            u = datetime.fromtimestamp(os.path.getmtime(p))
            for x in json.load(open(p))[-(HARI + 10):]:
                if x.get("c") and not (x["t"] >= u.date().isoformat() and (u.hour, u.minute) < (16, 45)):
                    o[x["t"]] = x["c"]
    return o


def program(hari, H, L, t_label, skor):
    """Lanjutkan portofolio program sampai hari penutupan terakhir. skor = {kode: skor baru 20 hari}."""
    awan = bool(os.environ.get("GITHUB_ACTIONS"))
    f_repo = os.path.join(FOLDER, "arsip_latihan", "program.json")
    f = f_repo if awan else os.path.join(HASIL, "arsip_latihan_lokal", "program.json")
    S = None
    for p in (f_repo, f):
        if os.path.exists(p):
            S = json.load(open(p, encoding="utf-8")); break
    akhir = hari[-1]
    if not S:
        S = {"mulai": akhir, "modal": MODAL, "kas": MODAL, "pos": {}, "order": [], "nav": [[akhir, MODAL]], "log": [], "terakhir": akhir, "pilih": ""}
    harga = lambda k, t: next((H[k][d][1] for d in reversed(hari) if d <= t and k in H and d in H[k]), S["pos"].get(k, {}).get("harga", 0))
    for t in [d for d in hari if d > S["terakhir"]]:
        sisa = []
        for od in S["order"]:                       # 1. eksekusi di harga buka
            k = od["k"]; x = H.get(k, {}).get(t)
            if not x or not x[3]:
                if od["a"] == "jual":
                    sisa.append(od)
                continue
            if od["a"] == "jual" and k in S["pos"]:
                p = S["pos"].pop(k); h = x[0] - fraksi(x[0]); u = p["lot"] * 100 * h * (1 - BJ); S["kas"] += u
                S["log"].append([t, "jual", k, p["lot"], h, od["w"], round(u / (p["lot"] * 100 * p["harga"] * (1 + BB)) - 1, 4)])
            elif od["a"] == "beli" and k not in S["pos"]:
                h = x[0] + fraksi(x[0]); lot = int(min(od["rp"], S["kas"]) / (100 * h * (1 + BB)))
                if lot > 0:
                    S["kas"] -= lot * 100 * h * (1 + BB); S["pos"][k] = {"lot": lot, "harga": h, "t": t}
                    S["log"].append([t, "beli", k, lot, h, od["w"], None])
        S["order"] = sisa
        S["nav"].append([t, round(S["kas"] + sum(p["lot"] * 100 * harga(k, t) for k, p in S["pos"].items()))])
        for k in S["pos"]:                          # 2. aturan keluar
            x = H.get(k, {}).get(t)
            if x and x[2] and x[1] < x[2] and not any(o["k"] == k for o in S["order"]):
                S["order"].append({"k": k, "a": "jual", "w": "tutup di bawah MA200"})
        S["terakhir"] = t
    if t_label == akhir and S["pilih"] != akhir:    # 3. pilih hanya sekali per hari, dengan label hari itu
        S["pilih"] = akhir
        for k in S["pos"]:
            if L.get(k, {}).get("fl") == "lemah" and not any(o["k"] == k for o in S["order"]):
                S["order"].append({"k": k, "a": "jual", "w": "fundamental menjadi lemah"})
        jual = {o["k"] for o in S["order"] if o["a"] == "jual"}
        kosong = SLOT - len(S["pos"]) + len(jual) - sum(o["a"] == "beli" for o in S["order"])
        calon = [k for k, d in L.items() if d["fl"] == "kuat" and d["t"] >= 1 and len(d["nb"]) == 3 and d["nb"][2] != "B" and k not in S["pos"]
                 and akhir in H.get(k, {}) and H[k][akhir][2] and H[k][akhir][1] > H[k][akhir][2]]
        for k in sorted(calon, key=lambda k: -skor.get(k, -9))[:max(0, kosong)]:
            S["order"].append({"k": k, "a": "beli", "rp": round(S["nav"][-1][1] / SLOT), "w": "fundamental kuat, di atas MA200, skor 20 hari tidak tertinggal"})
    os.makedirs(os.path.dirname(f), exist_ok=True)
    json.dump(S, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return S


def main():
    J = RC.jelajah()
    try:
        nb = json.load(open(os.path.join(HASIL, "skor_baru_label.json")))
    except OSError:
        nb = {"t": "", "l": {}}
    ds = sorted(glob.glob(os.path.join(FOLDER, "cache", "20*")))[-2:]
    with Pool(max(2, (os.cpu_count() or 2) - 1)) as pl:
        H = {k: v for k, v in pl.map(baca, [(k, [p for d in ds for p in [os.path.join(d, k + "_15th.json")] if os.path.exists(p)]) for k in J], chunksize=8) if v}
    n = {}
    for v in H.values():
        for t, x in v.items():
            n[t] = n.get(t, 0) + (x[3] > 0)
    hari = sorted(t for t, m in n.items() if m >= .5 * len(H))[-HARI:]
    I = ihsg(); w = None; ih = []
    for t in hari:
        w = I.get(t, w); ih.append(w)
    L = {k: {"n": d.get("n", ""), "fl": d.get("fl") or "-", "sg": d.get("sg") or "-", "mk": d.get("mk"), "t": d.get("t") or 0, "kl": d.get("kl"), "nb": nb["l"].get(k, "")} for k, d in J.items()}
    skor = json.load(open(os.path.join(HASIL, "skor_baru_nilai.json"))) if os.path.exists(os.path.join(HASIL, "skor_baru_nilai.json")) else {}
    P = program(hari, H, L, nb["t"], skor)
    b = lambda v: None if v is None else round(v, 1) if v < 100 else round(v)
    s = {}
    for k, v in H.items():
        c = None; o_, c_, m_ = [], [], []
        for t in hari:
            x = v.get(t); c = x[1] if x else c
            o_.append(b(x[0]) if x and x[3] else None); c_.append(b(c)); m_.append(b(x[2]) if x else None)
        s[k] = {**{a: L[k][a] for a in ("n", "fl", "sg", "mk", "t", "kl", "nb")}, "o": o_, "c": c_, "m": m_}
    json.dump({"hari": hari, "ihsg": ih, "label": nb["t"], "s": s, "program": P}, open(os.path.join(HASIL, "latihan.json"), "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)
    import ringkasan as RK
    isi = open(os.path.join(FOLDER, "latihan_isi.html"), encoding="utf-8").read()
    kode = [k for k in s if os.path.exists(os.path.join(HASIL, "rencana", k + ".json"))]
    import candle
    isi = isi.replace("/*CANDLE*/null", json.dumps(candle.ringkas(), ensure_ascii=False)).replace("/*KODE*/[]", json.dumps(kode)).replace("<!--OPSI-->", "".join(f'<option value="{k}">' for k in sorted(s)))
    open(os.path.join(HASIL, "latihan.html"), "w", encoding="utf-8").write(RK.halaman("Latihan trading", isi))
    print(f"Latihan: {len(s)} saham, {hari[0]} s.d. {hari[-1]}; program: {len(P['pos'])} saham, {len(P['order'])} order, nilai Rp{P['nav'][-1][1]:,.0f}")


if __name__ == "__main__":
    main()
