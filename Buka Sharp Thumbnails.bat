@echo off
title Sharp Thumbnails
cd /d "%~dp0"

set "EXE=%~dp0dist\Sharp Thumbnails\Sharp Thumbnails.exe"

if exist "%EXE%" (
  start "" "%EXE%"
  exit /b 0
)

echo EXE belum ada, menjalankan via Python...
python -c "import customtkinter, PIL, cv2" 1>nul 2>nul
if errorlevel 1 (
  echo Menginstall dependency ^(sekali saja^)...
  python -m pip install -r "%~dp0requirements.txt"
)

python "%~dp0sharp_thumbnails_app.py"
if errorlevel 1 pause
