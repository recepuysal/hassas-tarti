@echo off
rem Hassas Tarti - yeni bilgisayarda bir kez calistir: Python 3.12 + CadQuery kurar.
rem KiCad 10 ayrica kurulmali (https://www.kicad.org) - sadece elektronik/sema icin gerekli.
cd /d "%~dp0"
if not exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
  echo Python 3.12 kuruluyor...
  winget install -e --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements --scope user
)
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist "%PY%" set "PY=python"
echo Paketler kuruluyor (birkac dakika surebilir)...
"%PY%" -m pip install --upgrade pip >nul
"%PY%" -m pip install -r requirements.txt
"%PY%" -c "import cadquery; print('CadQuery', cadquery.__version__, 'hazir')"
if not exist "C:\Program Files\KiCad" echo UYARI: KiCad bulunamadi. Sema uretmek icin KiCad 10 kur.
echo.
echo Bitti. Goruntule.bat ile proje sayfasini ac.
pause
