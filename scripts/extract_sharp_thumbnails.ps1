# =============================================================================
#  SHARP THUMBNAILS — Wrapper PowerShell
# =============================================================================
#  Cara pakai paling gampang:
#    1. Scroll ke bagian "CONFIG" di bawah (setelah baris param)
#    2. Ganti $DefaultVideo = "..." ke path video kamu
#    3. Run: klik kanan → Run with PowerShell
#       atau di terminal:  .\extract_sharp_thumbnails.ps1
#
#  Alternatif: drag & drop file video ke script ini
#  (path drag-drop otomatis dipakai, mengalahkan $DefaultVideo)
# =============================================================================

param(
    # Biasanya dikosongkan — isi lewat $DefaultVideo di CONFIG.
    # Terisi otomatis kalau kamu drag & drop video ke script.
    [Parameter(Mandatory = $false, Position = 0)]
    [string]$Video = "",

    # Biarkan -1 supaya nilai dari CONFIG yang dipakai.
    # Boleh override dari terminal:  .\extract_sharp_thumbnails.ps1 -Top 15
    [int]$Top = -1,
    [int]$Every = -1,
    [double]$MinGap = -1,
    [switch]$Jpg
)

# =============================================================================
#  >>> CONFIG — EDIT DI SINI SAJA <<<
# =============================================================================

# [WAJIB diubah] Path video yang mau diambil thumbnail-nya.
#    Ganti teks di dalam tanda kutip. Contoh:
#    $DefaultVideo = "D:\Recording\podcast_ep12.mp4"
$DefaultVideo = "D:\path\ke\videomu.mp4"

# [OPSIONAL] Jumlah thumbnail terbaik yang diekspor.
$DefaultTop = 10

# [OPSIONAL] Sample tiap berapa frame.
#    1 = semua frame (paling akurat, lebih lambat)
#    2 = setiap 2 frame (lebih cepat) ← rekomendasi default
#    3+ = lebih cepat lagi untuk video panjang
$DefaultEvery = 2

# [OPSIONAL] Jarak minimum antar thumbnail terpilih (detik).
#    Biar hasilnya tidak banyak frame mirip yang berdekatan.
$DefaultMinGap = 1.5

# [OPSIONAL] Format output.
#    $false = PNG (lebih tajam / file lebih besar)
#    $true  = JPG (lebih kecil)
$DefaultJpg = $false

# =============================================================================
#  >>> JANGAN EDIT DARI SINI KE BAWAH <<<
#  Mesin runner. Kalau diubah, tool bisa rusak.
# =============================================================================

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = Resolve-Path (Join-Path $ScriptDir "..")
$Py = Join-Path $Root "extract_sharp_thumbnails.py"

# CLI / drag-drop menang; kalau kosong, pakai CONFIG
$VideoPath = if ($Video -and $Video.Trim().Length -gt 0) { $Video } else { $DefaultVideo }
if ($Top -lt 1) { $Top = $DefaultTop }
if ($Every -lt 1) { $Every = $DefaultEvery }
if ($MinGap -lt 0) { $MinGap = $DefaultMinGap }
if (-not $Jpg) { $Jpg = $DefaultJpg }

$looksLikePlaceholder = $VideoPath -like "*\path\ke\*" -or $VideoPath -like "*/path/ke/*"

if (-not $VideoPath -or $VideoPath.Trim().Length -eq 0 -or $looksLikePlaceholder) {
    Write-Host ""
    Write-Host "Belum ada path video yang valid." -ForegroundColor Yellow
    Write-Host "  1) Buka file: extract_sharp_thumbnails.ps1"
    Write-Host "  2) Cari bagian CONFIG → baris `$DefaultVideo"
    Write-Host "  3) Ganti ke path file video kamu"
    Write-Host "  ATAU drag & drop file video ke script ini."
    Write-Host ""
    exit 1
}

if (-not (Test-Path -LiteralPath $VideoPath)) {
    Write-Error "File tidak ditemukan: $VideoPath"
    exit 1
}

if (-not (Test-Path -LiteralPath $Py)) {
    Write-Error "File Python tidak ditemukan: $Py"
    exit 1
}

$argsList = @(
    $Py,
    (Resolve-Path -LiteralPath $VideoPath).Path,
    "-n", $Top,
    "--every", $Every,
    "--min-gap", $MinGap
)
if ($Jpg) { $argsList += "--jpg" }

Write-Host "Menjalankan sharp-thumbnail extractor…"
Write-Host "  Video : $VideoPath"
Write-Host "  Top   : $Top | Every: $Every | MinGap: $MinGap | JPG: $Jpg"
Write-Host ""
& python @argsList
exit $LASTEXITCODE
