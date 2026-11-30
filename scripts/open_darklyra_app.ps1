# =============================================================================
#  Buka Darklyra (UI)
# =============================================================================
#  Cara pakai: dari repo root
#    powershell -ExecutionPolicy Bypass -File .\scripts\open_darklyra_app.ps1
# =============================================================================

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = Resolve-Path (Join-Path $ScriptDir "..")
$App = Join-Path $Root "darklyra_app.py"

if (-not (Test-Path -LiteralPath $App)) {
    Write-Error "App tidak ditemukan: $App"
    exit 1
}

python -c "import customtkinter, PIL, cv2" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Menginstall dependency (sekali saja)…" -ForegroundColor Yellow
    python -m pip install -r (Join-Path $Root "requirements.txt")
}

Write-Host "Membuka Darklyra…"
Set-Location -LiteralPath $Root
& python $App
exit $LASTEXITCODE
