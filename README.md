# Sharp Thumbnails

**Status: early development (`v0.1.0`) — not a final release.**  
API, UI, and behavior may change.

Repo: [github.com/Dark-StarFace/sharp-thumbnails](https://github.com/Dark-StarFace/sharp-thumbnails) _(create this repo on GitHub if the link 404s)_

Desktop tool that scans a video, scores frames by sharpness (Laplacian variance), and exports the best thumbnail candidates. Optional face boost, dark/blur filters, drag-and-drop, multi-select, and collage export.

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![Status](https://img.shields.io/badge/status-wip-orange.svg)
![Platform](https://img.shields.io/badge/platform-Windows-lightgrey.svg)

## Features

- Auto-pick sharpest frames (not just fixed intervals)
- Drag & drop video + Browse
- Prefer faces / exclude dark / exclude blur
- Select favorites → copy or build a collage
- Remembers your settings locally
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
python sharp_thumbnails_app.py

# or launcher
Buka Sharp Thumbnails.bat

# CLI
python extract_sharp_thumbnails.py "path\to\video.mp4" -n 10
```

## Build Windows exe (optional)

```bash
pip install pyinstaller
python assets\build_assets.py
python -m PyInstaller --noconfirm --clean --windowed ^
  --name "Sharp Thumbnails" --icon "assets\app_icon.ico" ^
  --add-data "assets;assets" --collect-all customtkinter --collect-all windnd ^
  --hidden-import extract_sharp_thumbnails --hidden-import cv2 ^
  --hidden-import PIL --hidden-import PIL.Image sharp_thumbnails_app.py
```

Output: `dist/Sharp Thumbnails/Sharp Thumbnails.exe`

Prebuilt binaries (when published) will appear under **GitHub Releases** as pre-releases while we are below `v1.0.0`.

## Project layout

| Path | Role |
|------|------|
| `sharp_thumbnails_app.py` | Desktop UI |
| `extract_sharp_thumbnails.py` | Core scoring + CLI |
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
