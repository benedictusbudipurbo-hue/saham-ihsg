# PROTOKOL_ulangtertinggal.txt. panel dulu: BUANG=1 HARI=60 uji_pencari.py panel <map>/x1_baru0.pkl luar negara2 negara3; lalu python uji_ulangtertinggal.py <map>
import os,sys
os.environ.update(BUANG="1",HARI="60",TURUN="1"); sys.path.insert(0,"alat_uji"); import uji_pencari as U
S=sys.argv[1]
def lihat(p,ms,k):
    P=U.muat(p); r=U.rinci(P,U.topeng(P,k),ms); print(" + ".join(U.nama(q) for q in k)); print("  ",U.tulis(r) if r else "kurang data")
X=[11,43,44]
for k in (X,[11,43]): lihat(S+"/x1_baru0.pkl",("NS","BK","SI","KS","JO","WA","IS","SA"),k)
