# Build Darklyra release artifacts:
#   1) PyInstaller onedir  -> dist\Darklyra\
#   2) Portable ZIP         -> release\Darklyra-Portable-<ver>.zip
#   3) Setup EXE (Inno)     -> release\Darklyra-Setup-<ver>.exe   (if ISCC available)
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\build_release.ps1
#   powershell -ExecutionPolicy Bypass -File .\build_release.ps1 -SkipInstaller

param(
    [switch]$SkipPyInstaller,
    [switch]$SkipInstaller,
    [switch]$SkipZip
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$Version = "0.3.0"
$verFile = Join-Path $Root "VERSION"
if (Test-Path -LiteralPath $verFile) {
    $Version = (Get-Content -LiteralPath $verFile -Raw).Trim()
}

$DistDir = Join-Path $Root "dist\Darklyra"
$ExePath = Join-Path $DistDir "Darklyra.exe"
$ReleaseDir = Join-Path $Root "release"
New-Item -ItemType Directory -Force -Path $ReleaseDir | Out-Null

Write-Host "== Darklyra release build v$Version ==" -ForegroundColor Cyan

# --- 1) PyInstaller ---
if (-not $SkipPyInstaller) {
    Write-Host "`n[1/3] PyInstaller onedir..." -ForegroundColor Yellow
    if (Test-Path (Join-Path $Root "assets\build_assets.py")) {
        python (Join-Path $Root "assets\build_assets.py")
    }
    python -m PyInstaller --noconfirm (Join-Path $Root "Darklyra.spec")
    if (-not (Test-Path -LiteralPath $ExePath)) {
        throw "Build failed — missing $ExePath"
    }
    Write-Host "  OK: $ExePath" -ForegroundColor Green
} else {
    Write-Host "`n[1/3] Skip PyInstaller" -ForegroundColor DarkYellow
    if (-not (Test-Path -LiteralPath $ExePath)) {
        throw "dist\Darklyra\Darklyra.exe not found. Run without -SkipPyInstaller first."
    }
}

# --- 2) Portable ZIP ---
$ZipPath = Join-Path $ReleaseDir "Darklyra-Portable-$Version.zip"
if (-not $SkipZip) {
    Write-Host "`n[2/3] Portable ZIP..." -ForegroundColor Yellow
    if (Test-Path -LiteralPath $ZipPath) { Remove-Item -LiteralPath $ZipPath -Force }
    Compress-Archive -Path (Join-Path $DistDir "*") -DestinationPath $ZipPath -CompressionLevel Optimal
    Write-Host "  OK: $ZipPath" -ForegroundColor Green
} else {
    Write-Host "`n[2/3] Skip ZIP" -ForegroundColor DarkYellow
}

# --- 3) Inno Setup installer ---
$SetupPath = Join-Path $ReleaseDir "Darklyra-Setup-$Version.exe"
if (-not $SkipInstaller) {
    Write-Host "`n[3/3] Inno Setup installer..." -ForegroundColor Yellow
    $isccCandidates = @(
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles}\Inno Setup 6\ISCC.exe",
        "${env:LocalAppData}\Programs\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
        "${env:ProgramFiles}\Inno Setup 7\ISCC.exe",
        (Get-Command iscc -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source)
    ) | Where-Object { $_ -and (Test-Path -LiteralPath $_) }

    $iscc = $isccCandidates | Select-Object -First 1
    if (-not $iscc) {
        Write-Host "  ISCC.exe not found." -ForegroundColor Red
        Write-Host "  Install Inno Setup, then re-run:" -ForegroundColor Yellow
        Write-Host "    winget install --id JRSoftware.InnoSetup -e" -ForegroundColor White
        Write-Host "  Or: build_release.ps1 -SkipInstaller" -ForegroundColor DarkYellow
    } else {
        Write-Host "  Using: $iscc"
        $iss = Join-Path $Root "installer\Darklyra.iss"
        & $iscc "/DMyAppVersion=$Version" $iss
        if (-not (Test-Path -LiteralPath $SetupPath)) {
            # Inno may write with different casing; search
            $found = Get-ChildItem -Path $ReleaseDir -Filter "Darklyra-Setup-*.exe" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
            if ($found) { $SetupPath = $found.FullName }
        }
        if (Test-Path -LiteralPath $SetupPath) {
            Write-Host "  OK: $SetupPath" -ForegroundColor Green
        } else {
            throw "Installer build finished but Setup exe not found in release\"
        }
    }
} else {
    Write-Host "`n[3/3] Skip installer" -ForegroundColor DarkYellow
}

Write-Host "`n== Done ==" -ForegroundColor Cyan
Write-Host "Artifacts in: $ReleaseDir"
Get-ChildItem $ReleaseDir | Format-Table Name, Length, LastWriteTime -AutoSize
Write-Host @"

Publish tip (GitHub Release):
  gh release create v$Version ``
    `"$ZipPath`" ``
    `"$SetupPath`" ``
    --title `"Darklyra v$Version`" ``
    --notes `"Windows installer + portable zip`"

Uninstall for end users:
  - Settings > Apps > Darklyra > Uninstall
  - or Start Menu > Darklyra > Uninstall Darklyra
  - or run unins000.exe inside the install folder

"@
