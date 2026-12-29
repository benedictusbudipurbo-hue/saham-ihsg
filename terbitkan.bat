@echo off
rem Kirim perubahan ke GitHub lalu perbarui situs. Awan ikut menulis ke repo (riwayat, arsip), jadi selalu digabung dulu sebelum push.
setlocal
cd /d "%~dp0"
rem data yang dihitung ulang di laptop: versi awan yang dipakai
git checkout -- arsip_kuartal rebound_riwayat.csv riwayat.csv skenario_riwayat.csv >nul 2>&1
git checkout -- pagi.json >nul 2>&1
rem arsip baru yang belum tercatat di laptop bisa bentrok dengan versi awan: dipindah ke folder sementara, tidak dihapus
if not exist "%TEMP%\saham_arsip_laptop" mkdir "%TEMP%\saham_arsip_laptop"
for /f "delims=" %%F in ('git ls-files --others --exclude-standard arsip_kuartal arsip_skor') do move /y "%%~fF" "%TEMP%\saham_arsip_laptop\" >nul
set N=0
:ulang
set /a N+=1
echo [%N%] Menggabungkan catatan dari awan...
git pull --rebase --autostash -q
if errorlevel 1 goto bentrok
git push -q
if not errorlevel 1 goto jalan
if %N% LSS 4 goto ulang
echo GAGAL: push ditolak 4 kali. Situs TIDAK diperbarui. Beri tahu Claude.
exit /b 1
:bentrok
git rebase --abort >nul 2>&1
echo GAGAL: penggabungan bentrok atau internet putus. Situs TIDAK diperbarui. Beri tahu Claude.
exit /b 1
:jalan
echo Terkirim ke GitHub. Menjalankan pembaruan situs...
".alat\gh.exe" workflow run harian.yml -R benedictusbudipurbo-hue/saham-ihsg
if errorlevel 1 (echo Kode sudah terkirim, tetapi pembaruan situs gagal dijalankan. & exit /b 1)
echo SELESAI. Situs berubah sekitar 8-11 menit lagi.
