@echo off
title Darklyra
cd /d "%~dp0.."

set "EXE=%cd%\dist\Darklyra\Darklyra.exe"

if exist "%EXE%" (
  start "" "%EXE%"
  exit /b 0
)

echo EXE belum ada, menjalankan via Python...
python -c "import customtkinter, PIL, cv2" 1>nul 2>nul
if errorlevel 1 (
  echo Menginstall dependency ^(sekali saja^)...
  python -m pip install -r "%cd%\requirements.txt"
)

python "%cd%\darklyra_app.py"
if errorlevel 1 pause
