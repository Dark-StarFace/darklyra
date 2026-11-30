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
- Timestamp overlay, contact sheet, brightness/contrast/sharpen
- ID/EN language switch · remembers settings locally
- Optional Windows `.exe` build

## Requirements

- Python 3.10+ (tested on 3.14)
- Windows recommended for the GUI drag-drop helper (`windnd`)

```bash
pip install -r requirements.txt
```

## Run (development)

```bash
# GUI
python darklyra_app.py

# or launcher
Buka Darklyra.bat

# CLI
python extract_sharp_thumbnails.py "path\to\video.mp4" -n 10
```

## Build Windows exe (optional)

```bash
pip install pyinstaller
python assets\build_assets.py
python -m PyInstaller --noconfirm --clean --windowed ^
  --name "Darklyra" --icon "assets\app_icon.ico" ^
  --add-data "assets;assets" --add-data "VERSION;." --add-data "LICENSE;." ^
  --collect-all customtkinter --collect-all windnd ^
  --hidden-import extract_sharp_thumbnails --hidden-import i18n ^
  --hidden-import export_ops --hidden-import scrub_window ^
  --hidden-import safe_windrop --hidden-import cv2 ^
  --hidden-import PIL --hidden-import PIL.Image darklyra_app.py
```

Output: `dist/Darklyra/Darklyra.exe`

Prebuilt binaries (when published) will appear under **GitHub Releases** as pre-releases while we are below `v1.0.0`.

## Project layout

| Path | Role |
|------|------|
| `darklyra_app.py` | Desktop UI |
| `extract_sharp_thumbnails.py` | Core scoring + CLI |
| `i18n.py` | ID/EN UI strings |
| `export_ops.py` | Crop / resize / adjust / WebP save |
| `scrub_window.py` | Manual frame scrubber |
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
