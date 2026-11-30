#!/usr/bin/env python3
"""Extract the sharpest thumbnail frames from a video.

Scores sampled frames with multi-signal ranking (sharpness, exposure,
contrast, colorfulness), optional face boost, dark/blur filters,
diversity gap, then exports top-N stills.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# =============================================================================
#  >>> CONFIG — EDIT DI SINI SAJA (kalau mau jalan tanpa ketik argumen) <<<
# =============================================================================

DEFAULT_VIDEO = r"D:\path\ke\videomu.mp4"
DEFAULT_TOP = 10
DEFAULT_EVERY = 2
DEFAULT_MIN_GAP = 1.5
DEFAULT_OUTPUT = None
DEFAULT_START = 0.0
DEFAULT_END = None
DEFAULT_SCALE_WIDTH = 640
DEFAULT_JPG = False
DEFAULT_CSV = False
DEFAULT_PREFER_FACES = False
DEFAULT_EXCLUDE_DARK = True
DEFAULT_EXCLUDE_BLUR = True
DEFAULT_MIN_BRIGHTNESS = 40.0  # mean gray 0–255
DEFAULT_FACE_BOOST = 0.45  # +45% score per face (max 3)
# Multi-signal weights (normalized components sum ~1 before face boost)
W_SHARP = 0.50
W_EXPOSURE = 0.15
W_CONTRAST = 0.20
W_COLOR = 0.15

# =============================================================================
#  >>> JANGAN EDIT DARI SINI KE BAWAH <<<
# =============================================================================

ProgressCallback = Callable[[str, int, int, str], None]
CancelCheck = Callable[[], bool]


class ExtractCancelled(Exception):
    """Raised when the user cancels an in-progress extract."""


@dataclass(frozen=True)
class ScoredFrame:
    index: int
    time_sec: float
    score: float  # multi-signal ranking score
    sharpness: float = 0.0
    brightness: float = 0.0
    contrast: float = 0.0
    colorfulness: float = 0.0
    faces: int = 0


@dataclass
class ExtractResult:
    out_dir: Path
    saved_paths: list[Path] = field(default_factory=list)
    winners: list[ScoredFrame] = field(default_factory=list)
    scanned: int = 0
    filtered_out: int = 0
    fps: float = 30.0
    duration_sec: float = 0.0
    video_path: Path | None = None


_face_cascade: cv2.CascadeClassifier | None = None


def _get_face_cascade() -> cv2.CascadeClassifier | None:
    global _face_cascade
    if _face_cascade is not None:
        return _face_cascade if not _face_cascade.empty() else None
    cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    clf = cv2.CascadeClassifier(str(cascade_path))
    _face_cascade = clf
    return None if clf.empty() else clf


def prepare_gray(bgr: np.ndarray, scale_width: int) -> np.ndarray:
    h, w = bgr.shape[:2]
    if w > scale_width:
        scale = scale_width / w
        small = cv2.resize(
            bgr,
            (scale_width, max(1, int(h * scale))),
            interpolation=cv2.INTER_AREA,
        )
        return cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)


def sharpness_from_gray(gray: np.ndarray) -> float:
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def brightness_from_gray(gray: np.ndarray) -> float:
    return float(np.mean(gray))


def contrast_from_gray(gray: np.ndarray) -> float:
    return float(np.std(gray))


def colorfulness_bgr(bgr: np.ndarray) -> float:
    """Hasler–Süsstrunk style colorfulness on a downscaled BGR frame."""
    h, w = bgr.shape[:2]
    if max(h, w) > 320:
        scale = 320 / max(h, w)
        bgr = cv2.resize(
            bgr,
            (max(1, int(w * scale)), max(1, int(h * scale))),
            interpolation=cv2.INTER_AREA,
        )
    b, g, r = cv2.split(bgr.astype(np.float64))
    rg = np.abs(r - g)
    yb = np.abs(0.5 * (r + g) - b)
    return float(
        np.sqrt(rg.std() ** 2 + yb.std() ** 2)
        + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2)
    )


def exposure_score(brightness: float) -> float:
    """1.0 near mid-gray (~128), falls off toward crushed blacks/whites."""
    return max(0.0, 1.0 - abs(float(brightness) - 128.0) / 128.0)


def _norm01(values: list[float]) -> list[float]:
    if not values:
        return []
    arr = np.asarray(values, dtype=np.float64)
    lo, hi = float(arr.min()), float(arr.max())
    if hi - lo < 1e-9:
        return [0.5] * len(values)
    return [float((v - lo) / (hi - lo)) for v in arr]


def finalize_scores(
    candidates: list[ScoredFrame],
    *,
    prefer_faces: bool,
    face_boost: float,
) -> list[ScoredFrame]:
    """Recompute ranking scores from normalized multi-signal metrics."""
    if not candidates:
        return []
    sharp_n = _norm01([c.sharpness for c in candidates])
    contrast_n = _norm01([c.contrast for c in candidates])
    color_n = _norm01([c.colorfulness for c in candidates])
    out: list[ScoredFrame] = []
    for i, c in enumerate(candidates):
        base = (
            W_SHARP * sharp_n[i]
            + W_EXPOSURE * exposure_score(c.brightness)
            + W_CONTRAST * contrast_n[i]
            + W_COLOR * color_n[i]
        )
        # Scale to a readable magnitude similar to old Laplacian scores
        base *= max(c.sharpness, 1.0)
        boost = 1.0 + face_boost * min(c.faces, 3) if prefer_faces else 1.0
        out.append(
            ScoredFrame(
                index=c.index,
                time_sec=c.time_sec,
                score=base * boost,
                sharpness=c.sharpness,
                brightness=c.brightness,
                contrast=c.contrast,
                colorfulness=c.colorfulness,
                faces=c.faces,
            )
        )
    return out


def count_faces(gray: np.ndarray) -> int:
    cascade = _get_face_cascade()
    if cascade is None:
        return 0
    faces = cascade.detectMultiScale(
        gray, scaleFactor=1.15, minNeighbors=4, minSize=(36, 36)
    )
    return int(len(faces))


def pick_diverse(
    candidates: list[ScoredFrame], top: int, min_gap: float
) -> list[ScoredFrame]:
    picked: list[ScoredFrame] = []
    for frame in sorted(candidates, key=lambda f: f.score, reverse=True):
        if any(abs(frame.time_sec - p.time_sec) < min_gap for p in picked):
            continue
        picked.append(frame)
        if len(picked) >= top:
            break
    return picked


def filter_blurry(
    candidates: list[ScoredFrame], *, percentile: float = 25.0
) -> list[ScoredFrame]:
    """Drop frames in the lowest sharpness percentile (relative per-video)."""
    if len(candidates) < 8:
        return candidates
    vals = np.array([c.sharpness for c in candidates], dtype=np.float64)
    threshold = float(np.percentile(vals, percentile))
    kept = [c for c in candidates if c.sharpness >= threshold]
    return kept or candidates


def format_timecode(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, milli = divmod(rem, 1000)
    if h:
        return f"{h:02d}h{m:02d}m{s:02d}s{milli:03d}ms"
    return f"{m:02d}m{s:02d}s{milli:03d}ms"


def _is_placeholder(path: Path) -> bool:
    text = str(path).replace("/", "\\").lower()
    return "\\path\\ke\\" in text


def _collage_font(size: int = 18) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for path in (
        Path(__file__).resolve().parent / "assets" / "fonts" / "Inter-Regular.ttf",
        Path(r"C:\Windows\Fonts\segoeui.ttf"),
        Path(r"C:\Windows\Fonts\arial.ttf"),
    ):
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def make_collage(
    image_paths: list[Path],
    out_path: Path,
    *,
    cols: int | None = None,
    thumb_width: int = 480,
    gap: int = 16,
    bg: tuple[int, int, int] = (11, 18, 32),
    jpg_quality: int = 92,
    labels: list[str] | None = None,
    label_bar: int = 28,
) -> Path:
    """Gabung beberapa thumbnail jadi contact sheet (opsional label timestamp)."""
    paths = [Path(p) for p in image_paths if Path(p).is_file()]
    if not paths:
        raise ValueError("Tidak ada gambar untuk collage.")

    n = len(paths)
    if cols is None:
        cols = min(3, n) if n <= 3 else min(4, math.ceil(math.sqrt(n)))
    cols = max(1, cols)
    rows = math.ceil(n / cols)
    use_labels = bool(labels) and any(labels)
    bar = label_bar if use_labels else 0

    thumbs: list[Image.Image] = []
    max_h = 0
    for p in paths:
        im = Image.open(p).convert("RGB")
        w, h = im.size
        scale = thumb_width / w
        nh = max(1, int(h * scale))
        im = im.resize((thumb_width, nh), Image.Resampling.LANCZOS)
        thumbs.append(im)
        max_h = max(max_h, nh)

    cell_h = max_h + bar
    canvas_w = cols * thumb_width + (cols + 1) * gap
    canvas_h = rows * cell_h + (rows + 1) * gap
    canvas = Image.new("RGB", (canvas_w, canvas_h), bg)
    draw = ImageDraw.Draw(canvas)
    font = _collage_font(max(14, thumb_width // 22))

    for i, im in enumerate(thumbs):
        r, c = divmod(i, cols)
        x = gap + c * (thumb_width + gap)
        y = gap + r * (cell_h + gap) + (max_h - im.height) // 2
        canvas.paste(im, (x, y))
        if use_labels and i < len(labels) and labels[i]:
            ly = gap + r * (cell_h + gap) + max_h + 4
            draw.text((x + 4, ly), labels[i], fill=(226, 232, 240), font=font)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.suffix.lower() in {".jpg", ".jpeg"}:
        canvas.save(out_path, quality=jpg_quality, optimize=True)
    else:
        canvas.save(out_path)
    return out_path


def extract_frame_at(
    video: Path,
    *,
    time_sec: float | None = None,
    frame_index: int | None = None,
    out_path: Path,
    jpg: bool = True,
) -> tuple[Path, int, float]:
    """Grab a single full-res frame; returns (path, index, time_sec)."""
    video_path = Path(video).expanduser().resolve()
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Gagal membuka video: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if frame_index is None:
        if time_sec is None:
            cap.release()
            raise ValueError("Butuh time_sec atau frame_index")
        frame_index = int(round(float(time_sec) * fps))
    frame_index = max(0, min(frame_index, max(0, total - 1)))
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise RuntimeError("Gagal baca frame.")
    t = frame_index / fps
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if jpg:
        out_path = out_path.with_suffix(".jpg")
        cv2.imwrite(str(out_path), frame, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
    else:
        out_path = out_path.with_suffix(".png")
        cv2.imwrite(str(out_path), frame)
    return out_path, frame_index, t


def run_extract(
    video: Path,
    *,
    output: Path | None = None,
    top: int = DEFAULT_TOP,
    every: int = DEFAULT_EVERY,
    min_gap: float = DEFAULT_MIN_GAP,
    scale_width: int = DEFAULT_SCALE_WIDTH,
    start: float = DEFAULT_START,
    end: float | None = DEFAULT_END,
    jpg: bool = DEFAULT_JPG,
    write_csv: bool = DEFAULT_CSV,
    prefer_faces: bool = DEFAULT_PREFER_FACES,
    exclude_dark: bool = DEFAULT_EXCLUDE_DARK,
    exclude_blur: bool = DEFAULT_EXCLUDE_BLUR,
    min_brightness: float = DEFAULT_MIN_BRIGHTNESS,
    face_boost: float = DEFAULT_FACE_BOOST,
    progress: ProgressCallback | None = None,
    cancel_check: CancelCheck | None = None,
) -> ExtractResult:
    """Scan video, pick sharpest diverse frames, export stills."""
    video_path = Path(video).expanduser().resolve()
    if not video_path.is_file():
        raise FileNotFoundError(f"File tidak ditemukan: {video_path}")
    if every < 1:
        raise ValueError("--every harus >= 1")
    if top < 1:
        raise ValueError("--top harus >= 1")

    out_dir = Path(output) if output else video_path.with_name(f"{video_path.stem}_thumbs")
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    def report(phase: str, current: int, total: int, message: str) -> None:
        if progress:
            progress(phase, current, total, message)

    def check_cancel() -> None:
        if cancel_check and cancel_check():
            raise ExtractCancelled()

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Gagal membuka video: {video_path}")

    try:
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)

        start_frame = max(0, int(start * fps))
        end_frame = int(end * fps) if end is not None else total_frames
        if total_frames > 0:
            end_frame = min(end_frame, total_frames)

        span = max(1, end_frame - start_frame)
        approx_samples = max(1, (span + every - 1) // every)

        report("scan", 0, approx_samples, "Memproses…")

        if start_frame > 0:
            cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

        candidates: list[ScoredFrame] = []
        idx = start_frame
        scanned = 0
        filtered_out = 0

        while True:
            if idx % 8 == 0:
                check_cancel()
            if end_frame > 0 and idx >= end_frame:
                break
            ok, frame = cap.read()
            if not ok:
                break

            if (idx - start_frame) % every == 0:
                gray = prepare_gray(frame, scale_width)
                sharp = sharpness_from_gray(gray)
                bright = brightness_from_gray(gray)
                contrast = contrast_from_gray(gray)
                color = colorfulness_bgr(frame)
                scanned += 1

                if exclude_dark and bright < min_brightness:
                    filtered_out += 1
                else:
                    faces = count_faces(gray) if prefer_faces else 0
                    t = idx / fps
                    candidates.append(
                        ScoredFrame(
                            index=idx,
                            time_sec=t,
                            score=sharp,  # temporary; finalized after scan
                            sharpness=sharp,
                            brightness=bright,
                            contrast=contrast,
                            colorfulness=color,
                            faces=faces,
                        )
                    )

                if scanned % 20 == 0 or scanned == approx_samples:
                    report("scan", scanned, approx_samples, "Memproses…")

            idx += 1
    finally:
        cap.release()

    if exclude_blur and candidates:
        before = len(candidates)
        candidates = filter_blurry(candidates)
        filtered_out += before - len(candidates)

    if not candidates:
        raise RuntimeError(
            "Tidak ada frame yang lolos filter. "
            "Coba matikan 'Exclude gelap/blur' atau longgarkan setting."
        )

    candidates = finalize_scores(
        candidates, prefer_faces=prefer_faces, face_boost=face_boost
    )

    winners = pick_diverse(candidates, top, min_gap)
    if not winners:
        raise RuntimeError("Tidak ada frame terpilih.")

    # Chronological order so gallery / filenames follow timeline
    winners_sorted = sorted(winners, key=lambda f: f.time_sec)
    report("export", 0, len(winners_sorted), "Menyimpan…")

    cap = cv2.VideoCapture(str(video_path))
    ext = "jpg" if jpg else "png"
    encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), 95] if jpg else []

    saved_paths: list[Path] = []
    try:
        for rank, w in enumerate(winners_sorted, start=1):
            check_cancel()
            cap.set(cv2.CAP_PROP_POS_FRAMES, w.index)
            ok, frame = cap.read()
            if not ok:
                continue
            tc = format_timecode(w.time_sec)
            face_tag = f"_f{w.faces}" if w.faces else ""
            name = f"{rank:02d}_{tc}_score{w.score:.0f}{face_tag}.{ext}"
            path = out_dir / name
            cv2.imwrite(str(path), frame, encode_params)
            saved_paths.append(path)
            if rank == len(winners_sorted) or rank % 3 == 0:
                report("export", rank, len(winners_sorted), "Menyimpan…")
    finally:
        cap.release()

    if write_csv:
        csv_path = out_dir / "sharpness_scores.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "frame_index",
                    "time_sec",
                    "rank_score",
                    "sharpness",
                    "brightness",
                    "contrast",
                    "colorfulness",
                    "faces",
                ]
            )
            for c in candidates:
                writer.writerow(
                    [
                        c.index,
                        f"{c.time_sec:.4f}",
                        f"{c.score:.4f}",
                        f"{c.sharpness:.4f}",
                        f"{c.brightness:.2f}",
                        f"{c.contrast:.2f}",
                        f"{c.colorfulness:.2f}",
                        c.faces,
                    ]
                )

    duration = (total_frames / fps) if total_frames and fps else 0.0
    report("done", len(saved_paths), len(saved_paths), "Selesai")
    return ExtractResult(
        out_dir=out_dir,
        saved_paths=saved_paths,
        winners=winners_sorted,
        scanned=scanned,
        filtered_out=filtered_out,
        fps=float(fps),
        duration_sec=float(duration),
        video_path=video_path,
    )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Ambil N frame thumbnail paling tajam dari video.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("video", type=Path, nargs="?", default=None)
    p.add_argument("-o", "--output", type=Path, default=DEFAULT_OUTPUT)
    p.add_argument("-n", "--top", type=int, default=DEFAULT_TOP)
    p.add_argument("--every", type=int, default=DEFAULT_EVERY)
    p.add_argument("--min-gap", type=float, default=DEFAULT_MIN_GAP)
    p.add_argument("--scale-width", type=int, default=DEFAULT_SCALE_WIDTH)
    p.add_argument("--start", type=float, default=DEFAULT_START)
    p.add_argument("--end", type=float, default=DEFAULT_END)
    p.add_argument("--jpg", action="store_true", default=DEFAULT_JPG)
    p.add_argument("--csv", action="store_true", default=DEFAULT_CSV)
    p.add_argument("--prefer-faces", action="store_true", default=DEFAULT_PREFER_FACES)
    p.add_argument("--exclude-dark", action="store_true", default=DEFAULT_EXCLUDE_DARK)
    p.add_argument("--no-exclude-dark", action="store_true")
    p.add_argument("--exclude-blur", action="store_true", default=DEFAULT_EXCLUDE_BLUR)
    p.add_argument("--no-exclude-blur", action="store_true")
    return p.parse_args()


def main() -> int:
    args = parse_args()

    if args.video is not None:
        video_path = args.video.resolve()
    elif DEFAULT_VIDEO.strip():
        video_path = Path(DEFAULT_VIDEO).expanduser().resolve()
    else:
        print("Belum ada path video.", file=sys.stderr)
        return 1

    if _is_placeholder(video_path) and args.video is None:
        print("DEFAULT_VIDEO masih placeholder.", file=sys.stderr)
        return 1

    prefer_faces = bool(args.prefer_faces)
    exclude_dark = False if args.no_exclude_dark else bool(args.exclude_dark)
    exclude_blur = False if args.no_exclude_blur else bool(args.exclude_blur)

    def cli_progress(phase: str, current: int, total: int, message: str) -> None:
        if phase == "scan" and total > 0 and current % 200 == 0 and current > 0:
            print(f"  scanned {current} frames…", end="\r")
        elif phase == "scan" and current >= total:
            print(f"  scanned {current} frames.                    ")
        elif phase == "export" and current == 0:
            print()
            print(f"Top {total} frame:")
        elif phase == "export" and current > 0:
            print(f"  #{current:02d}  {message}")
        elif phase == "done":
            print(f"\n{message}")

    try:
        result = run_extract(
            video_path,
            output=args.output,
            top=args.top,
            every=args.every,
            min_gap=args.min_gap,
            scale_width=args.scale_width,
            start=args.start,
            end=args.end,
            jpg=args.jpg,
            write_csv=args.csv,
            prefer_faces=prefer_faces,
            exclude_dark=exclude_dark,
            exclude_blur=exclude_blur,
            progress=cli_progress,
        )
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(f"Output: {result.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
