# PROTOKOL_pencarisepuluh.txt. HARI=60|120 python uji_pencarisepuluh.py <panel 10 bursa> <panel 8 bursa baru> <benih 0..> <aturan.json>
import json, os, random, sys, time
os.environ["BUANG"] = "1"; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uji_pencari as U
U.CR = ("CA", "QA", "VN", "HK", "SZ", "CM", "SR", "SS", "KL", "TW"); U.UJ = BR = ("NS", "BK", "SI", "KS", "JO", "WA", "IS", "SA"); U.MINC = U.MINU = 1.5; U.TC = 3.5; U.TU = 2.5; U.KBC = 8; U.KBU = 6; U.KASAR = .7
if __name__ == "__main__":
    a, b, benih, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; w = time.time(); P = U.muat(a)
    if benih:
        R = random.Random(benih)
        for m, t, i, j in P["L"]: z = P["Y"][i:j]; R.shuffle(z); P["Y"][i:j] = z
    nA, nH, nL, K = U.cari(P); Q = U.muat(b); K = [(k, r, U.rinci(Q, U.topeng(Q, k), BR)) for k, r, _ in K]; ok = [z for z in K if U.lolos(z[2])]
    print(f"HARI {U.HARI} benih {benih}: aturan {nA} saringan {nH} lolos pencari {nL} daftar pendek {len(K)} lolos penguji {len(ok)} ({time.time()-w:.0f} dtk)")
    if not benih:
        for k, r, u in K: print(("LOLOS " if U.lolos(u) else "      ")+" + ".join(U.nama(q) for q in k)); print("   cari", U.tulis(r)); print("   uji ", U.tulis(u) if u else "kurang data")
        json.dump([k for k, r, u in sorted(ok, key=lambda z: -z[2]["t"])[:2]], open(out, "w"))
