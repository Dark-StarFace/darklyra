# =============================================================================
#  Buka Sharp Thumbnails (UI)
# =============================================================================
#  Cara pakai: klik kanan → Run with PowerShell
#              atau double-click kalau ExecutionPolicy mengizinkan
# =============================================================================

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$App = Join-Path $ScriptDir "sharp_thumbnails_app.py"

if (-not (Test-Path -LiteralPath $App)) {
    Write-Error "App tidak ditemukan: $App"
    exit 1
}

# Pastikan dependency UI ada (aman & cepat kalau sudah terpasang)
python -c "import customtkinter, PIL, cv2" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Menginstall dependency (sekali saja)…" -ForegroundColor Yellow
    python -m pip install -r (Join-Path $ScriptDir "requirements.txt")
}

Write-Host "Membuka Sharp Thumbnails…"
Set-Location -LiteralPath $ScriptDir
& python $App
exit $LASTEXITCODE
