# Changelog

All notable changes to Darklyra are documented here.

## Versioning policy

- **Major (`X.0.0`)** — large UX/flow changes or breaking behavior
- **Minor (`X.Y.0`)** — new features that keep the same overall flow
- **Patch (`X.Y.Z`)** — bug fixes, copy polish, performance tweaks

Prototype builds used `0.x`. Product releases start at **2.0.0**.

---

## [2.0.0] — 2026-11-30

First major product release after the `0.1–0.4` prototypes.

### What’s new vs 0.x

- **Upload-first landing** — start with a clean drop zone (iLovePDF-style); video preview + filmstrip appear after processing
- **Ready state** — after you choose a video, upload prompts hide and a thumbnail + duration appear, with **Change** / **Cancel upload**
- **Processing overlay** — CapCut-like wait screen; work continues in the background
- **Cancel** — stop an in-progress scan; partial temp files are cleaned up
- **Quality presets** — Fast / Balanced / Thorough
- **Save all** — export every result without selecting one by one
- **Filmstrip UX** — reliable double-click preview, right-click menu (preview / select / delete)
- **Settings help** — clearer labels (`Result count`, `Scan density`, …) with **?** hover tooltips
- **Copy** — calmer Indonesian/English strings
- **How to** — visual steps with icon chips + a processing tip (duration / quality)
- **Stability** — fixed Tk `pyimage` crash when dropping the same video again
- **Repo layout** — launchers and build scripts live under `scripts/`; docs under `docs/`

### Performance

- No live video seeking during scan
- Video decoder released while processing
- Throttled progress UI updates
- Smaller filmstrip thumbs; chunked card build
- Safer image reference handling in preview/landing

### Downloads

- `Darklyra-Setup-2.0.0.exe` — Windows installer
- `Darklyra-Portable-2.0.0.zip` — portable folder

---

## Earlier prototypes (summary)

| Tag | Notes |
|-----|--------|
| `v0.3.0` | Installer + portable packaging |
| `v0.2.0` | Capture-first layout, filmstrip |
| `v0.1.0` | First public prototype |
