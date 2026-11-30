"""Regenerate transparent UI icons + cleaned app icon."""
from __future__ import annotations

import time
from pathlib import Path

from PIL import Image

from build_assets import raster_lucide_svg
from clean_icons import rebuild_app_icon

ROOT = Path(__file__).resolve().parent
ICONS = ROOT / "icons"
COLORS = {
    "white": (248, 250, 252, 255),
    "teal": (45, 212, 191, 255),
    "muted": (148, 163, 184, 255),
}


def _save_retry(img: Image.Image, path: Path, tries: int = 5) -> None:
    for i in range(tries):
        try:
            img.save(path)
            return
        except OSError:
            time.sleep(0.2 * (i + 1))
    img.save(path)


def main() -> None:
    for svg in sorted(ICONS.glob("*.svg")):
        for name, color in COLORS.items():
            out = ICONS / f"{svg.stem}_{name}.png"
            raster_lucide_svg(svg, out, size=96, color=color)
            im = Image.open(out).convert("RGBA")
            px = im.load()
            w, h = im.size
            for y in range(h):
                for x in range(w):
                    r, g, b, a = px[x, y]
                    if a > 0 and r < 18 and g < 18 and b < 18:
                        px[x, y] = (0, 0, 0, 0)
            _save_retry(im, out)
        print("ok", svg.stem)

    rebuild_app_icon()
    print("all clean")


if __name__ == "__main__":
    main()
