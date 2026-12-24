@echo off
rem Dijalankan Task Scheduler tiap Senin-Jumat 16:30 WIB (setelah bursa tutup).
rem Hasil lengkap per hari ke folder hasil\, ringkasan ke riwayat.csv.
cd /d "%~dp0"
if not exist hasil mkdir hasil
set PYTHONIOENCODING=utf-8
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd"') do set TGL=%%i
"C:\Espressif\tools\python\python.exe" saham_ihsg.py --simpan > "hasil\%TGL%.txt" 2>&1
rem Laporan seluruh IHSG (data 15 tahun, uji pola terulang) -> hasil\laporan_<tgl>_15th.html
"C:\Espressif\tools\python\python.exe" laporan_ihsg.py --tahun 15 > "hasil\log_laporan_%TGL%.txt" 2>&1
rem Uji mundur (halaman gabungan + rapor di tiap kartu saham)
"C:\Espressif\tools\python\python.exe" skor_baru.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" uji_backtest.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" puncak.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" elliott.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" volume.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" takut_serakah.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" suasana_saham.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" dividen.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" siklus.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" potensi.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" salah_harga.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" keluar.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" kas.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" naik_turun.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" rebound.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" makro.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" pola.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" rencana.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" penutupan.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" grafik_sinyal.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" dasbor.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" aturan_hari_ini.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" pembanding.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" pagi.py --halaman >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" paket.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" candle.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" latihan.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" rapor_ramalan.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
"C:\Espressif\tools\python\python.exe" label_halus.py >> "hasil\log_laporan_%TGL%.txt" 2>&1
rem Hapus cache data lebih dari 7 hari
forfiles /p cache /d -7 /c "cmd /c if @isdir==TRUE rmdir /s /q @path" 2>nul
