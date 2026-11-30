"""Clean app icon + UI glyphs: remove white/black mats, keep transparent alpha."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
ICONS = ROOT / "icons"


def remove_corner_white(img: Image.Image, threshold: int = 245) -> Image.Image:
    """Flood-fill near-white connected to image edges → transparent.
    Keeps white artwork inside colored regions (e.g. aperture on teal).
    """
    rgba = img.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()

    def is_mat(x: int, y: int) -> bool:
        r, g, b, a = px[x, y]
        if a < 10:
            return False
        return r >= threshold and g >= threshold and b >= threshold

    from collections import deque

    seen = [[False] * h for _ in range(w)]
    q: deque[tuple[int, int]] = deque()

    for x in range(w):
        for y in (0, h - 1):
            if is_mat(x, y):
                q.append((x, y))
                seen[x][y] = True
    for y in range(h):
        for x in (0, w - 1):
            if is_mat(x, y) and not seen[x][y]:
                q.append((x, y))
                seen[x][y] = True

    while q:
        x, y = q.popleft()
        px[x, y] = (0, 0, 0, 0)
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h and not seen[nx][ny] and is_mat(nx, ny):
                seen[nx][ny] = True
                q.append((nx, ny))

    return rgba


def apply_squircle_mask(img: Image.Image, radius_ratio: float = 0.22) -> Image.Image:
    """Soft clip to iOS-like rounded square (extra safety for corners)."""
    rgba = img.convert("RGBA")
    w, h = rgba.size
    rad = int(min(w, h) * radius_ratio)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=rad, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(0.6))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(rgba, (0, 0), mask)
    return out


def rebuild_app_icon() -> None:
    src = ROOT / "app_icon.png"
    img = Image.open(src)
    cleaned = remove_corner_white(img, threshold=242)
    cleaned = apply_squircle_mask(cleaned, radius_ratio=0.22)

    # Slight edge cleanup: kill residual near-white fringe outside teal
    px = cleaned.load()
    w, h = cleaned.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            # Outside content: very pale but not saturated teal
            sat = max(r, g, b) - min(r, g, b)
            if r > 230 and g > 230 and b > 230 and sat < 18:
                # only if near transparent neighbors (fringe)
                near_empty = False
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] < 20:
                        near_empty = True
                        break
                if near_empty:
                    px[x, y] = (0, 0, 0, 0)

    out_png = ROOT / "app_icon.png"
    cleaned.save(out_png)
    sizes = [16, 24, 32, 48, 64, 128, 256]
    frames = [cleaned.resize((s, s), Image.Resampling.LANCZOS) for s in sizes]
    frames[-1].save(ROOT / "app_icon.ico", format="ICO", sizes=[(s, s) for s in sizes])
    print("app_icon cleaned", out_png)


def black_mat_to_alpha(img: Image.Image, color: tuple[int, int, int]) -> Image.Image:
    """White/teal stroke on black → colored glyph with alpha from luminance."""
    rgba = img.convert("RGBA")
    w, h = rgba.size
    src = rgba.load()
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dst = out.load()
    cr, cg, cb = color
    for y in range(h):
        for x in range(w):
            r, g, b, _a = src[x, y]
            lum = max(r, g, b)
            # Also handle teal-ish pixels (not pure white)
            if r < 40 and g > 120 and b > 100:
                # already teal on black — use its brightness as alpha
                alpha = min(255, int(g * 1.05))
                dst[x, y] = (cr, cg, cb, alpha)
            elif lum > 12:
                alpha = min(255, int(lum * 1.05))
                dst[x, y] = (cr, cg, cb, alpha)
    return out


def redraw_lucide_transparent() -> None:
    """Re-rasterize SVGs onto transparent canvas (no black mat)."""
    # Import local builder pieces
    from build_assets import raster_lucide_svg

    colors = {
        "white": (248, 250, 252, 255),
        "teal": (45, 212, 191, 255),
        "muted": (148, 163, 184, 255),
    }
    for svg in ICONS.glob("*.svg"):
        for name, color in colors.items():
            # draw onto transparent via temporary then strip any leftover black
            tmp = ICONS / f"_tmp_{svg.stem}.png"
            raster_lucide_svg(svg, tmp, size=96, color=color)
            img = Image.open(tmp).convert("RGBA")
            # rasterizer draws opaque strokes on transparent already if we fix it;
            # also convert accidental black fill
            px = img.load()
            w, h = img.size
            for y in range(h):
                for x in range(w):
                    r, g, b, a = px[x, y]
                    if a > 0 and r < 20 and g < 20 and b < 20:
                        px[x, y] = (0, 0, 0, 0)
            out = ICONS / f"{svg.stem}_{name}.png"
            # If the raster still looks empty/weak, fall back to luminance remaps
            # from previous black-bg version if needed — primary path is clean draw
            img.save(out)
            tmp.unlink(missing_ok=True)
            print("ui", out.name)


def fix_existing_ui_icons() -> None:
    """Fallback cleaner for already-rendered black-backed PNGs."""
    mapping = {
        "white": (248, 250, 252),
        "teal": (45, 212, 191),
        "muted": (148, 163, 184),
    }
    for path in ICONS.glob("*_*.png"):
        if path.name.startswith("_tmp"):
            continue
        stem = path.stem
        if "_" not in stem:
            continue
        variant = stem.rsplit("_", 1)[-1]
        if variant not in mapping:
            continue
        img = Image.open(path)
        # Detect black mat: many near-black pixels
        rgba = img.convert("RGBA")
        sample = list(rgba.getdata())
        # Only count *opaque* near-black (transparent RGBA often stores RGB=0)
        blackish = sum(
            1 for r, g, b, a in sample if a > 200 and r < 25 and g < 25 and b < 25
        )
        if blackish / max(len(sample), 1) < 0.08:
            # already mostly transparent / non-black
            continue
        cleaned = black_mat_to_alpha(rgba, mapping[variant])
        cleaned.save(path)
        print("fixed", path.name)


def main() -> None:
    rebuild_app_icon()
    try:
        redraw_lucide_transparent()
    except Exception as exc:
        print("redraw failed, using black-mat fixer:", exc)
        fix_existing_ui_icons()
    else:
        # still run fixer in case any black slipped through
        fix_existing_ui_icons()


if __name__ == "__main__":
    main()
