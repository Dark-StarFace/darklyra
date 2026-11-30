"""Build app .ico and raster Lucide-style UI icons."""
from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
ICONS = ROOT / "icons"


def make_app_icon() -> None:
    src_candidates = [
        Path(r"C:\Users\fikaf\.cursor\projects\d-Tools-from-Cursor-Sharp-Thumbnails\assets\app_icon_source.jpg"),
        Path(r"C:\Users\fikaf\.cursor\projects\d-Tools-from-Cursor-Sharp-Thumbnails\assets\app_icon_source.png"),
        ROOT / "app_icon_source.jpg",
        ROOT / "app_icon_source.png",
    ]
    src = next((p for p in src_candidates if p.exists()), None)
    if src:
        img = Image.open(src).convert("RGBA")
        w, h = img.size
        side = min(w, h)
        left = (w - side) // 2
        top = (h - side) // 2
        img = img.crop((left, top, left + side, top + side))
        img = img.resize((512, 512), Image.Resampling.LANCZOS)
    else:
        img = _fallback_icon(512)

    # Always strip white canvas outside the rounded icon
    from clean_icons import apply_squircle_mask, remove_corner_white

    img = remove_corner_white(img, threshold=242)
    img = apply_squircle_mask(img, radius_ratio=0.22)

    img.save(ROOT / "app_icon.png")
    sizes = [16, 24, 32, 48, 64, 128, 256]
    frames = [img.resize((s, s), Image.Resampling.LANCZOS) for s in sizes]
    frames[-1].save(
        ROOT / "app_icon.ico",
        format="ICO",
        sizes=[(s, s) for s in sizes],
    )
    print("app_icon ok", src)


def _fallback_icon(size: int) -> Image.Image:
    base = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    grad = Image.new("RGBA", (size, size))
    px = grad.load()
    for y in range(size):
        t = y / max(size - 1, 1)
        r = int(15 + (34 - 15) * t)
        g = int(118 + (211 - 118) * t)
        b = int(110 + (238 - 110) * t)
        for x in range(size):
            px[x, y] = (r, g, b, 255)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, size - 1, size - 1], radius=size // 5, fill=255
    )
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(out)
    cx = cy = size // 2
    for rad in (180, 140, 100, 60):
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(255, 255, 255, 230), width=10)
    for i in range(6):
        a = math.radians(i * 60 - 15)
        x2 = cx + int(math.cos(a) * 170)
        y2 = cy + int(math.sin(a) * 170)
        d.line([(cx, cy), (x2, y2)], fill=(255, 255, 255, 210), width=8)
    d.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=(255, 255, 255, 255))
    return out


def _parse_path_d(d: str) -> list[tuple[str, list[float]]]:
    """Very small SVG path tokenizer for Lucide (M/L/H/V/C/Z only, absolute+relative)."""
    import re

    num_re = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
    commands: list[tuple[str, list[float]]] = []
    i = 0
    while i < len(d):
        ch = d[i]
        if ch.isalpha():
            cmd = ch
            i += 1
            nums: list[float] = []
            while i < len(d):
                while i < len(d) and d[i] in " ,\t\n\r":
                    i += 1
                if i >= len(d) or d[i].isalpha():
                    break
                m = num_re.match(d, i)
                if not m:
                    break
                nums.append(float(m.group(0)))
                i = m.end()
            commands.append((cmd, nums))
        else:
            i += 1
    return commands


def raster_lucide_svg(svg_path: Path, out_png: Path, size: int = 64, color=(255, 255, 255, 255)) -> None:
    """Rasterize simple Lucide stroke SVGs with Pillow (transparent bg, supersampled)."""
    tree = ET.parse(svg_path)
    root = tree.getroot()
    paths = root.findall(".//{http://www.w3.org/2000/svg}path") or root.findall(".//path")
    circles = root.findall(".//{http://www.w3.org/2000/svg}circle") or root.findall(".//circle")
    lines = root.findall(".//{http://www.w3.org/2000/svg}line") or root.findall(".//line")
    polylines = root.findall(".//{http://www.w3.org/2000/svg}polyline") or root.findall(".//polyline")
    rects = root.findall(".//{http://www.w3.org/2000/svg}rect") or root.findall(".//rect")

    # Supersample for smoother edges, then downscale with LANCZOS
    ss = 4
    big = size * ss
    scale = big / 24.0
    stroke = max(ss * 2, int(2 * scale))
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    def S(x: float, y: float) -> tuple[float, float]:
        return x * scale, y * scale

    for c in circles:
        cx = float(c.get("cx", 0))
        cy = float(c.get("cy", 0))
        r = float(c.get("r", 0))
        x0, y0 = S(cx - r, cy - r)
        x1, y1 = S(cx + r, cy + r)
        draw.ellipse([x0, y0, x1, y1], outline=color, width=stroke)

    for ln in lines:
        x1, y1 = S(float(ln.get("x1", 0)), float(ln.get("y1", 0)))
        x2, y2 = S(float(ln.get("x2", 0)), float(ln.get("y2", 0)))
        draw.line([x1, y1, x2, y2], fill=color, width=stroke)

    for pl in polylines:
        pts_raw = (pl.get("points") or "").replace(",", " ").split()
        coords = [float(v) for v in pts_raw]
        pts = [S(coords[i], coords[i + 1]) for i in range(0, len(coords) - 1, 2)]
        if len(pts) >= 2:
            draw.line(pts, fill=color, width=stroke, joint="curve")

    for rc in rects:
        x = float(rc.get("x", 0))
        y = float(rc.get("y", 0))
        w = float(rc.get("width", 0))
        h = float(rc.get("height", 0))
        rx = float(rc.get("rx", 0))
        x0, y0 = S(x, y)
        x1, y1 = S(x + w, y + h)
        if rx:
            draw.rounded_rectangle([x0, y0, x1, y1], radius=rx * scale, outline=color, width=stroke)
        else:
            draw.rectangle([x0, y0, x1, y1], outline=color, width=stroke)

    for p in paths:
        d = p.get("d") or ""
        cmds = _parse_path_d(d)
        cx = cy = 0.0
        start = (0.0, 0.0)
        for cmd, nums in cmds:
            if cmd == "M" and len(nums) >= 2:
                cx, cy = nums[0], nums[1]
                start = (cx, cy)
                # poly move pairs
                i = 2
                while i + 1 < len(nums):
                    nx, ny = nums[i], nums[i + 1]
                    draw.line([S(cx, cy), S(nx, ny)], fill=color, width=stroke)
                    cx, cy = nx, ny
                    i += 2
            elif cmd == "m" and len(nums) >= 2:
                cx += nums[0]
                cy += nums[1]
                start = (cx, cy)
                i = 2
                while i + 1 < len(nums):
                    nx, ny = cx + nums[i], cy + nums[i + 1]
                    draw.line([S(cx, cy), S(nx, ny)], fill=color, width=stroke)
                    cx, cy = nx, ny
                    i += 2
            elif cmd == "L" and len(nums) >= 2:
                i = 0
                while i + 1 < len(nums):
                    nx, ny = nums[i], nums[i + 1]
                    draw.line([S(cx, cy), S(nx, ny)], fill=color, width=stroke)
                    cx, cy = nx, ny
                    i += 2
            elif cmd == "l" and len(nums) >= 2:
                i = 0
                while i + 1 < len(nums):
                    nx, ny = cx + nums[i], cy + nums[i + 1]
                    draw.line([S(cx, cy), S(nx, ny)], fill=color, width=stroke)
                    cx, cy = nx, ny
                    i += 2
            elif cmd == "H" and nums:
                nx = nums[0]
                draw.line([S(cx, cy), S(nx, cy)], fill=color, width=stroke)
                cx = nx
            elif cmd == "h" and nums:
                nx = cx + nums[0]
                draw.line([S(cx, cy), S(nx, cy)], fill=color, width=stroke)
                cx = nx
            elif cmd == "V" and nums:
                ny = nums[0]
                draw.line([S(cx, cy), S(cx, ny)], fill=color, width=stroke)
                cy = ny
            elif cmd == "v" and nums:
                ny = cy + nums[0]
                draw.line([S(cx, cy), S(cx, ny)], fill=color, width=stroke)
                cy = ny
            elif cmd in ("C", "c") and len(nums) >= 6:
                # approximate cubic as polyline samples
                i = 0
                while i + 5 < len(nums):
                    if cmd == "C":
                        x1, y1, x2, y2, x3, y3 = nums[i : i + 6]
                    else:
                        x1, y1 = cx + nums[i], cy + nums[i + 1]
                        x2, y2 = cx + nums[i + 2], cy + nums[i + 3]
                        x3, y3 = cx + nums[i + 4], cy + nums[i + 5]
                    pts = []
                    for t_i in range(0, 11):
                        t = t_i / 10
                        mt = 1 - t
                        bx = mt**3 * cx + 3 * mt**2 * t * x1 + 3 * mt * t**2 * x2 + t**3 * x3
                        by = mt**3 * cy + 3 * mt**2 * t * y1 + 3 * mt * t**2 * y2 + t**3 * y3
                        pts.append(S(bx, by))
                    draw.line(pts, fill=color, width=stroke, joint="curve")
                    cx, cy = x3, y3
                    i += 6
            elif cmd in ("Z", "z"):
                draw.line([S(cx, cy), S(*start)], fill=color, width=stroke)
                cx, cy = start

    img = img.resize((size, size), Image.Resampling.LANCZOS)
    out_png = Path(out_png)
    tmp = out_png.with_suffix(".tmp.png")
    img.save(tmp)
    tmp.replace(out_png)
    print("icon", out_png.name)


def main() -> None:
    make_app_icon()
    ICONS.mkdir(exist_ok=True)
    colors = {
        "white": (248, 250, 252, 255),
        "teal": (45, 212, 191, 255),
        "muted": (148, 163, 184, 255),
    }
    for svg in ICONS.glob("*.svg"):
        for name, color in colors.items():
            out = ICONS / f"{svg.stem}_{name}.png"
            raster_lucide_svg(svg, out, size=72, color=color)


if __name__ == "__main__":
    main()
