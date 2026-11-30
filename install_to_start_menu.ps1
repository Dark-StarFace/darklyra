# Install Darklyra so it appears like a normal app (pin-able in Start).
# Copies the built exe folder → %LOCALAPPDATA%\Programs\Darklyra
# and creates a Start Menu shortcut to the .exe

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$SrcDir = Join-Path $Root "dist\Darklyra"
$SrcExe = Join-Path $SrcDir "Darklyra.exe"

if (-not (Test-Path -LiteralPath $SrcExe)) {
    Write-Host "EXE belum ada. Build dulu, atau pastikan folder dist\Darklyra ada." -ForegroundColor Yellow
    Write-Host "Path yang dicari: $SrcExe"
    exit 1
}

$DestDir = Join-Path $env:LOCALAPPDATA "Programs\Darklyra"
Write-Host "Menginstall ke: $DestDir"

New-Item -ItemType Directory -Force -Path $DestDir | Out-Null
# Mirror whole onedir build (_internal harus ikut)
robocopy $SrcDir $DestDir /MIR /NFL /NDL /NJH /NJS /nc /ns /np | Out-Null
$rc = $LASTEXITCODE
if ($rc -ge 8) {
    Write-Error "Robocopy gagal (exit $rc)"
    exit 1
}

# Copy VERSION if present (for About/footer)
$ver = Join-Path $Root "VERSION"
if (Test-Path -LiteralPath $ver) {
    Copy-Item -LiteralPath $ver -Destination (Join-Path $DestDir "VERSION") -Force
}

$DestExe = Join-Path $DestDir "Darklyra.exe"
$Icon = Join-Path $DestDir "assets\app_icon.ico"
if (-not (Test-Path -LiteralPath $Icon)) {
    $Icon = Join-Path $Root "assets\app_icon.ico"
}

$StartMenu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
New-Item -ItemType Directory -Force -Path $StartMenu | Out-Null
$LnkPath = Join-Path $StartMenu "Darklyra.lnk"

# Remove old Darklyra shortcut if present
$OldLnk = Join-Path $StartMenu "Darklyra.lnk"
if (Test-Path -LiteralPath $OldLnk) {
    Remove-Item -LiteralPath $OldLnk -Force
}

$Wsh = New-Object -ComObject WScript.Shell
$Sc = $Wsh.CreateShortcut($LnkPath)
$Sc.TargetPath = $DestExe
$Sc.WorkingDirectory = $DestDir
$Sc.Description = "Darklyra — best frames from video"
if (Test-Path -LiteralPath $Icon) {
    $Sc.IconLocation = "$Icon,0"
}
$Sc.Save()

Write-Host ""
Write-Host "Selesai." -ForegroundColor Green
Write-Host "  EXE     : $DestExe"
Write-Host "  Start   : $LnkPath"
Write-Host ""
Write-Host "Cara pin:"
Write-Host "  1) Buka Start Menu → cari 'Darklyra'"
Write-Host "  2) Klik kanan → Pin to Start  (atau Pin to taskbar)"
Write-Host ""
Write-Host "Atau buka folder install:"
Write-Host "  explorer `"$DestDir`""
