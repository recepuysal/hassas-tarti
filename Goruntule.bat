@echo off
rem Hassas Tarti - proje sayfasini baslatir (http://127.0.0.1:8765)
cd /d "%~dp0"
set "PY="
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY where py >nul 2>nul && set "PY=py -3.12"
if not defined PY set "PY=python"
%PY% -c "import cadquery" 2>nul || (
  echo CadQuery bulunamadi. Once Kur.bat'i calistir.
  pause
  exit /b 1
)
%PY% goruntule.py
