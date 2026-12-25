# PROTOKOL_pulihpasar.txt. python uji_pulihpasar.py <indeks> <jkse_lama> <cache/tgl>
import json, os, statistics as st, sys
from collections import defaultdict, deque
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "..")]
from uji_porsi import ihsg
f = st.fmean; HZ = (245, 735, 1225)
BK = dict(Tiongkok="000001.SS", Malaysia="_KLSE", Singapura="_STI", India="_BSESN", Korea="_KS11", Taiwan="_TWII", HongKong="_HSI", Turki="XU100.IS", Brasil="_BVSP", Meksiko="_MXX", Israel="_TA125.TA", Yunani="GD.AT")
MJ = dict(Jepang="_N225", AS="_GSPC", Jerman="_GDAXI", Inggris="_FTSE", Prancis="_FCHI", Australia="_AXJO", Austria="_ATX", Spanyol="_IBEX", Italia="FTSEMIB.MI", Belanda="_AEX", Belgia="_BFX", Swedia="_OMX", Swiss="_SSMI", SelandiaBaru="_NZ50", Kanada="_GSPTSE")
def dd(c, w=1225):
    q = deque(); o = []
    for i, x in enumerate(c):
        while q and c[q[-1]] <= x: q.pop()
        q.append(i)
        while q[0] <= i-w: q.popleft()
        o.append((x/c[q[0]]-1, c[q[0]]))
    return o
def kejadian(T, c, a):
    D = dd(c); siap = True; o = []
    for i in range(250, len(c)-1):
        if siap and D[i][0] <= -a:
            j = i+1; pk = D[i][1]; siap = False; r = next((k for k in range(j, len(c)) if c[k] >= pk), None)
            o.append({"t": T[i], "h": [c[j+h]/c[j]-1 if j+h < len(c) else None for h in HZ], "lanjut": min(c[j:j+246])/c[j]-1, "penuh": j+245 < len(c), "pulih": (r-j)/245 if r else None, "sisa": (len(c)-j)/245})
        elif not siap and D[i][0] >= -.1: siap = True
    return o
def dasar(c, h): r = [c[i+h] > c[i] for i in range(250, len(c)-h, 5)]; return f(r) if r else None
if __name__ == "__main__":
    DI = sys.argv[1]; H = {g: {k: [x for x in json.load(open(os.path.join(DI, s+".json")))] for k, s in L.items()} for g, L in (("BERKEMBANG", BK), ("MAJU", MJ))}
    for a in (.3, .4, .5):
        print(f"== turun >= {100*a:.0f}%")
        for g, L in H.items():
            E = []; B = defaultdict(list)
            for k, b in L.items():
                T, c = zip(*b)
                for e in kejadian(T, c, a): e["b"] = [dasar(c, h) for h in HZ]; e["k"] = k; E.append(e)
            o = []
            for z, h in enumerate(HZ):
                X = [e for e in E if e["h"][z] is not None]
                if not X: continue
                Y = defaultdict(list); [Y[e["t"][:4]].append(e["h"][z] > 0) for e in X]; o.append(f"{(1,3,5)[z]} th: untung {100*f(e['h'][z] > 0 for e in X):.0f}% (n {len(X)}, biasa {100*f(e['b'][z] for e in X):.0f}%, bobot tahun {100*f(f(v) for v in Y.values()):.0f}% dari {len(Y)} tahun) tengah {100*st.median(e['h'][z] for e in X):+.0f}% terburuk {100*min(e['h'][z] for e in X):.0f}%")
            print(f" {g}: {len(E)} kejadian | "+" | ".join(o)); P = [e for e in E if e["penuh"]]; l5, l10 = ([e for e in E if e["sisa"] >= n] for n in (5, 10)); print(f"   turun lagi dalam setahun, tengah {100*st.median(e['lanjut'] for e in P):.0f}%, terburuk {100*min(e['lanjut'] for e in P):.0f}% | kembali ke puncak <=5 th {100*f(bool(e['pulih'] and e['pulih'] <= 5) for e in l5):.0f}% (n {len(l5)}), <=10 th {100*f(bool(e['pulih'] and e['pulih'] <= 10) for e in l10):.0f}% (n {len(l10)})")
            if a == .3: print("   rugi sesudah 3 th:", ", ".join(f"{e['k']} {e['t'][:7]} {100*e['h'][1]:.0f}%" for e in E if e["h"][1] is not None and e["h"][1] <= 0))
    I = ihsg(*sys.argv[2:4]); T = sorted(I); c = [I[t] for t in T]; D = dd(c); print("== INDONESIA biasa untung 1/3/5 th:", " ".join(f"{100*dasar(c, h):.0f}%" for h in HZ))
    for a in (.3, .4): [print(f" -{100*a:.0f}% {e['t']}: 1/3/5 th", " ".join("-" if x is None else f"{100*x:+.0f}%" for x in e["h"]), f"| turun lagi setahun {100*e['lanjut']:.0f}% | kembali ke puncak", f"{e['pulih']:.1f} th" if e["pulih"] else f"belum ({e['sisa']:.1f} th)") for e in kejadian(T, c, a)]
    print("sekarang", T[-1], round(c[-1]), f"{100*D[-1][0]:.0f}% dari tertinggi 5 tahun {D[-1][1]:.0f} ({T[max(i for i in range(len(c)) if c[i] == D[-1][1])]})")
