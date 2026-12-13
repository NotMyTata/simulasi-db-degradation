@echo off
setlocal

REM ============================================================
REM  Ubah baris ini sesuai lokasi JMeter di laptopmu
set "JMETER=D:\apache-jmeter-5.6.3\bin\jmeter.bat"
REM ============================================================

cd /d "%~dp0"

if "%~1"=="" (
  echo Pemakaian : run-test.bat NAMA_SKENARIO [opsi -J tambahan]
  echo Contoh    : run-test.bat baseline
  echo Uji coba  : run-test.bat baseline -Jusers=2 -Jduration=30
  echo Skenario  : baseline, moderate-load, high-concurrency, recovery, spike-war-tiket
  exit /b 1
)

set "SCEN=%~1"

if not exist "test-plans\%SCEN%.jmx" (
  echo File test-plans\%SCEN%.jmx tidak ditemukan.
  exit /b 1
)
if not exist "%JMETER%" (
  echo JMeter tidak ditemukan di %JMETER%
  echo Ubah baris "set JMETER=..." di bagian atas file ini.
  exit /b 1
)

for /f %%i in ('powershell -NoProfile -Command "(Get-Date).ToUniversalTime().ToString('yyyyMMdd-HHmmss')"') do set "STAMP=%%i"
for /f %%i in ('powershell -NoProfile -Command "(Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')"') do set "START_UTC=%%i"

set "NAME=%SCEN%_%STAMP%"
if not exist results mkdir results
if not exist reports mkdir reports
if not exist results\test-log.csv echo skenario,mulai_utc,selesai_utc,file_jtl,laporan_html,opsi> results\test-log.csv

echo.
echo === Mulai %SCEN% pada %START_UTC% (UTC) ===
echo.

call "%JMETER%" -n -t "test-plans\%SCEN%.jmx" -l "results\%NAME%.jtl" -j "results\%NAME%.log" -e -o "reports\%NAME%" %2 %3 %4 %5 %6 %7 %8 %9

for /f %%i in ('powershell -NoProfile -Command "(Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')"') do set "END_UTC=%%i"

echo %SCEN%,%START_UTC%,%END_UTC%,results\%NAME%.jtl,reports\%NAME%\index.html,%2 %3 %4 %5>> results\test-log.csv

echo.
echo === Selesai %SCEN% pada %END_UTC% (UTC) ===
echo Laporan HTML : reports\%NAME%\index.html
echo Waktu tes dicatat di results\test-log.csv (kirim ke tim monitoring)
endlocal
