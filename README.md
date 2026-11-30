# Darklyra

**Status: early development (`v0.3.0`) — not a final release.**  
API, UI, and behavior may change.

Repo: [github.com/Dark-StarFace/darklyra](https://github.com/Dark-StarFace/darklyra)

**Darklyra** picks the best stills from a video — multi-score ranking (sharpness, exposure, contrast, color), face boost, crop presets, scrub, contact sheets, and WebP export. Built with OpenCV + CustomTkinter.

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![Status](https://img.shields.io/badge/status-wip-orange.svg)
![Platform](https://img.shields.io/badge/platform-Windows-lightgrey.svg)

## Features

- Multi-score frame ranking (sharpness + exposure + contrast + colorfulness)
- Drag & drop video + Browse + manual scrub
- Prefer faces / exclude dark / exclude blur
- Crop presets (16:9 / 1:1 / 9:16), resize, WebP/JPG/PNG
- Timestamp overlay, contact sheet, manual capture + video preview
- ID/EN language switch · remembers settings locally
- Windows installer + portable zip (no Python required for end users)

## Requirements

**End users (installer / portable):** Windows 10/11 x64 — no Python needed.

**Developers:**

- Python 3.10+ (tested on 3.14)
- Windows recommended for the GUI drag-drop helper (`windnd`)

```bash
pip install -r requirements.txt
```

## Install (end users)

From [GitHub Releases](https://github.com/Dark-StarFace/darklyra/releases):

| Artifact | What it is |
|----------|------------|
| `Darklyra-Setup-x.y.z.exe` | Installer — pick folder, Start Menu / desktop shortcuts, uninstall via Windows Settings |
| `Darklyra-Portable-x.y.z.zip` | Unzip anywhere and run `Darklyra.exe` (no installer) |

**Uninstall (Setup build):**

1. Windows **Settings → Apps → Darklyra → Uninstall**, or
2. Start Menu → Darklyra → **Uninstall Darklyra**, or
3. Run `unins000.exe` inside the install folder

App settings live in `%LOCALAPPDATA%\Darklyra` and are kept after uninstall (delete that folder manually if you want a clean slate).

## Run (development)

```bash
# GUI
python darklyra_app.py

# or launcher
Buka Darklyra.bat

# CLI
python extract_sharp_thumbnails.py "path\to\video.mp4" -n 10
```

## Build Windows release

```bash
pip install pyinstaller
# one-shot: exe folder + portable zip + Setup.exe
powershell -ExecutionPolicy Bypass -File .\build_release.ps1
```

Needs [Inno Setup](https://jrsoftware.org/isinfo.php) for the installer (optional):

```bash
winget install --id JRSoftware.InnoSetup -e
```

Outputs in `release/`:

- `Darklyra-Setup-<ver>.exe` — Windows installer (Apps & Features uninstall)
- `Darklyra-Portable-<ver>.zip` — portable onedir

Or PyInstaller only: `python -m PyInstaller --noconfirm Darklyra.spec` → `dist/Darklyra/Darklyra.exe`

Prebuilt binaries (when published) appear under **GitHub Releases** as pre-releases while we are below `v1.0.0`.

## Project layout

| Path | Role |
|------|------|
| `darklyra_app.py` | Desktop UI |
| `extract_sharp_thumbnails.py` | Core scoring + CLI |
| `i18n.py` | ID/EN UI strings |
| `export_ops.py` | Crop / resize / adjust / WebP save |
| `video_pane.py` | Embedded video preview + fullscreen |
| `scrub_window.py` | Legacy scrub window (optional) |
| `installer/Darklyra.iss` | Inno Setup script |
| `build_release.ps1` | Build exe + zip + Setup |
| `assets/` | Icon, fonts, Lucide glyphs |
| `VERSION` | Semver (`0.x` = unstable) |

## Versioning

We follow semver loosely during `0.x`:

- `0.1.x` — usable prototype, expect breakage
- `1.0.0` — first “stable enough” public release

## License

MIT — see [LICENSE](LICENSE).  
Third-party notices: [NOTICE](NOTICE).

## Contributing

Issues and PRs welcome. Because this is still early:

1. Keep changes focused
2. Test GUI + CLI on a short sample video
3. Don’t commit `dist/`, `build/`, or personal videos

---

Made for local, offline thumbnail hunting.
