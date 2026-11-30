"""Export transforms: crop, resize, adjust, timestamp overlay, save formats."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ASPECT_PRESETS: dict[str, float | None] = {
    "original": None,
    "16:9": 16 / 9,
    "1:1": 1.0,
    "9:16": 9 / 16,
}

RESIZE_PRESETS: dict[str, float | int | None] = {
    "100%": None,
    "75%": 0.75,
    "50%": 0.5,
    "1080w": 1080,
}


def _load_font(size: int = 22) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    candidates = [
        Path(__file__).resolve().parent / "assets" / "fonts" / "Inter-Regular.ttf",
        Path(__file__).resolve().parent / "assets" / "fonts" / "Manrope-Regular.ttf",
        Path(r"C:\Windows\Fonts\segoeui.ttf"),
        Path(r"C:\Windows\Fonts\arial.ttf"),
    ]
    for path in candidates:
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def crop_to_aspect(im: Image.Image, aspect: float | None) -> Image.Image:
    """Center-crop to target aspect ratio (width/height). None = no crop."""
    if aspect is None or aspect <= 0:
        return im
    w, h = im.size
    current = w / h
    if abs(current - aspect) < 0.01:
        return im
    if current > aspect:
        # too wide
        nw = max(1, int(round(h * aspect)))
        x0 = (w - nw) // 2
        return im.crop((x0, 0, x0 + nw, h))
    nh = max(1, int(round(w / aspect)))
    y0 = (h - nh) // 2
    return im.crop((0, y0, w, y0 + nh))


def apply_resize(im: Image.Image, preset: float | int | None) -> Image.Image:
    if preset is None:
        return im
    w, h = im.size
    if isinstance(preset, float):
        nw = max(1, int(round(w * preset)))
        nh = max(1, int(round(h * preset)))
    else:
        # max width in pixels
        if w <= int(preset):
            return im
        nw = int(preset)
        nh = max(1, int(round(h * (nw / w))))
    return im.resize((nw, nh), Image.Resampling.LANCZOS)


def apply_adjustments(
    im: Image.Image,
    *,
    brightness: float = 0.0,
    contrast: float = 0.0,
    sharpen: float = 0.0,
) -> Image.Image:
    """brightness/contrast in roughly -50..+50; sharpen 0..100."""
    out = im.convert("RGB")
    if abs(brightness) > 0.01:
        factor = 1.0 + (brightness / 100.0)
        out = ImageEnhance.Brightness(out).enhance(max(0.1, factor))
    if abs(contrast) > 0.01:
        factor = 1.0 + (contrast / 100.0)
        out = ImageEnhance.Contrast(out).enhance(max(0.1, factor))
    if sharpen > 0.5:
        # 0–100 → mild UnsharpMask
        amount = 50 + int(sharpen * 1.5)
        radius = 1.2 + sharpen / 80.0
        out = out.filter(ImageFilter.UnsharpMask(radius=radius, percent=amount, threshold=2))
    return out


def draw_timestamp(
    im: Image.Image,
    text: str,
    *,
    margin: int = 14,
) -> Image.Image:
    if not text:
        return im
    out = im.convert("RGB").copy()
    draw = ImageDraw.Draw(out, "RGBA")
    font_size = max(16, min(out.width, out.height) // 28)
    font = _load_font(font_size)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 10, 6
    x0 = margin
    y0 = out.height - th - pad_y * 2 - margin
    x1 = x0 + tw + pad_x * 2
    y1 = y0 + th + pad_y * 2
    draw.rounded_rectangle((x0, y0, x1, y1), radius=8, fill=(15, 23, 42, 180))
    draw.text((x0 + pad_x, y0 + pad_y - 1), text, font=font, fill=(248, 250, 252, 255))
    return out.convert("RGB")


def process_image(
    src: Path | Image.Image,
    *,
    crop_key: str = "original",
    resize_key: str = "100%",
    brightness: float = 0.0,
    contrast: float = 0.0,
    sharpen: float = 0.0,
    timestamp: str | None = None,
) -> Image.Image:
    im = src if isinstance(src, Image.Image) else Image.open(src).convert("RGB")
    aspect = ASPECT_PRESETS.get(crop_key)
    im = crop_to_aspect(im, aspect)
    im = apply_adjustments(im, brightness=brightness, contrast=contrast, sharpen=sharpen)
    resize_val = RESIZE_PRESETS.get(resize_key)
    im = apply_resize(im, resize_val)
    if timestamp:
        im = draw_timestamp(im, timestamp)
    return im


def save_image(
    im: Image.Image,
    dest: Path,
    *,
    fmt: str = "jpg",
    quality: int = 95,
) -> Path:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fmt = fmt.lower().lstrip(".")
    if fmt in {"jpg", "jpeg"}:
        dest = dest.with_suffix(".jpg")
        im.convert("RGB").save(dest, quality=quality, optimize=True)
    elif fmt == "webp":
        dest = dest.with_suffix(".webp")
        im.convert("RGB").save(dest, quality=quality, method=6)
    else:
        dest = dest.with_suffix(".png")
        im.save(dest, optimize=True)
    return dest


def human_timecode(sec: float) -> str:
    sec = max(0.0, float(sec))
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int(round((sec - int(sec)) * 1000))
    if h:
        return f"{h:d}:{m:02d}:{s:02d}.{ms:03d}"
    return f"{m:02d}:{s:02d}.{ms:03d}"
