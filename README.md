# Darklyra

<p align="center">
  <img src="assets/app_icon.png" alt="Darklyra" width="72" height="72" />
</p>

<p align="center">
  <strong>Pick the best stills from a video</strong> — sharp, well-exposed frames with a calm Windows UI.
</p>

<p align="center">
  <a href="https://github.com/Dark-StarFace/darklyra/releases/latest"><img src="https://img.shields.io/badge/download-v2.0.0-0D9488?style=for-the-badge" alt="Download v2.0.0" /></a>
  <img src="https://img.shields.io/badge/platform-Windows-1E293B?style=for-the-badge" alt="Windows" />
  <img src="https://img.shields.io/badge/license-MIT-3B82F6?style=for-the-badge" alt="MIT" />
</p>

<p align="center">
  <a href="https://github.com/Dark-StarFace/darklyra/releases/latest"><strong>Download installer / portable →</strong></a>
  ·
  <a href="docs/CHANGELOG.md">Changelog</a>
</p>

---

## At a glance

| Landing | Processing | Results |
|:---:|:---:|:---:|
| ![Landing](docs/screenshots/hero.png) | ![Processing](docs/screenshots/processing.png) | ![Results](docs/screenshots/results.png) |

1. Drop a video  
2. Wait while Darklyra scans (you can switch apps)  
3. Review the filmstrip, then save what you need  

Built with OpenCV + CustomTkinter. Runs offline.

---

## What’s new in v2

Compared with the `0.x` prototypes:

- Upload-first home screen, then results workspace  
- Processing overlay with cancel  
- Quality presets: Fast / Balanced / Thorough  
- Save all, right-click filmstrip actions, clearer settings tooltips  
- Lighter during scan (no live seek spam) + drop-same-file fix  

Full notes: [docs/CHANGELOG.md](docs/CHANGELOG.md)

---

## Features

- Multi-score ranking (sharpness, exposure, contrast, color)  
- Face boost + dark/blur filters  
- Crop / resize / WebP·JPG·PNG on export  
- Manual capture + fullscreen video preview  
- Indonesian / English UI · local settings  

---

## Install (Windows)

From [Releases](https://github.com/Dark-StarFace/darklyra/releases):

| File | Use |
|------|-----|
| `Darklyra-Setup-2.0.0.exe` | Installer · Start Menu · uninstall via Settings |
| `Darklyra-Portable-2.0.0.zip` | Unzip and run `Darklyra.exe` |

Settings live in `%LOCALAPPDATA%\Darklyra` (kept after uninstall).

### Windows SmartScreen / Defender

Darklyra is **not code-signed** yet, so Windows may show a SmartScreen or Defender warning the first time you open the Setup or `.exe`. That does **not** mean the download is malware.

1. Download **only** from the official [GitHub Releases](https://github.com/Dark-StarFace/darklyra/releases) page.  
2. If SmartScreen appears: **More info** → **Run anyway**.  
3. Optional: right-click the file → **Properties** → enable **Unblock** (if shown) → Apply.

We keep the project open source (MIT) so you can inspect the code and build it yourself if you prefer.

---

## Develop

```bash
pip install -r requirements.txt
python darklyra_app.py
# or: scripts\Buka Darklyra.bat
```

```bash
python extract_sharp_thumbnails.py "path\to\video.mp4" -n 10
```

### Build release

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build_release.ps1
```

Optional: [Inno Setup](https://jrsoftware.org/isinfo.php) for the Setup.exe.

---

## Layout

```
Darklyra/
  darklyra_app.py          # UI
  extract_sharp_thumbnails.py
  video_pane.py / export_ops.py / i18n.py
  assets/                  # icons & fonts
  docs/                    # changelog + screenshots
  scripts/                 # build, install, launchers
  installer/               # Inno Setup
```

---

## Versioning

| Kind | Example | When |
|------|---------|------|
| Major | `2.0.0` | Big UX / breaking flow |
| Minor | `2.1.0` | New features, same flow |
| Patch | `2.0.1` | Fixes, copy, small perf |

Prototype tags (`v0.1`–`v0.4`) are historical only.

---

## License

MIT — [LICENSE](LICENSE) · notices — [NOTICE](NOTICE)

Issues and PRs welcome. Keep changes focused; don’t commit `dist/`, `build/`, or personal videos.
