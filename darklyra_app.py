#!/usr/bin/env python3
"""Darklyra — desktop UI (CustomTkinter)."""

from __future__ import annotations

import atexit
import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageTk

from export_ops import ASPECT_PRESETS, RESIZE_PRESETS, human_timecode, process_image, save_image
from extract_sharp_thumbnails import (
    DEFAULT_EVERY,
    DEFAULT_EXCLUDE_BLUR,
    DEFAULT_EXCLUDE_DARK,
    DEFAULT_JPG,
    DEFAULT_MIN_GAP,
    DEFAULT_PREFER_FACES,
    DEFAULT_TOP,
    ExtractCancelled,
    ExtractResult,
    ScoredFrame,
    make_collage,
    run_extract,
)
from i18n import LANG_EN, LANG_ID, get_lang, set_lang, t
from video_pane import VideoPreviewPane

try:
    from safe_windrop import hook_dropfiles as safe_hook_dropfiles
except ImportError:  # pragma: no cover
    safe_hook_dropfiles = None

# -----------------------------------------------------------------------------
# Paths
# -----------------------------------------------------------------------------
if getattr(sys, "frozen", False):
    _candidates = [
        Path(sys.executable).resolve().parent / "assets",
        Path(getattr(sys, "_MEIPASS", ".")) / "assets",
    ]
    ASSETS = next((p for p in _candidates if p.exists()), Path(sys.executable).parent / "assets")
    SETTINGS_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Darklyra"
else:
    ASSETS = Path(__file__).resolve().parent / "assets"
    SETTINGS_DIR = Path(__file__).resolve().parent / ".darklyra_data"

SETTINGS_PATH = SETTINGS_DIR / "settings.json"
FONTS = ASSETS / "fonts"
ICONS = ASSETS / "icons"
APP_ICON_ICO = ASSETS / "app_icon.ico"
APP_ICON_PNG = ASSETS / "app_icon.png"


def _read_version() -> str:
    candidates = [
        Path(__file__).resolve().parent / "VERSION",
        ASSETS.parent / "VERSION",
        Path(getattr(sys, "_MEIPASS", ".")) / "VERSION",
    ]
    if getattr(sys, "frozen", False):
        candidates.insert(0, Path(sys.executable).resolve().parent / "VERSION")
    for path in candidates:
        try:
            if path.is_file():
                return path.read_text(encoding="utf-8").strip() or "0.2.0"
        except OSError:
            continue
    return "0.2.0"


APP_VERSION = _read_version()
APP_TITLE = "Darklyra"
GITHUB_REPO = "Dark-StarFace/darklyra"
GITHUB_URL = f"https://github.com/{GITHUB_REPO}"
GITHUB_RELEASES_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
GITHUB_RELEASES_PAGE = f"{GITHUB_URL}/releases"

# -----------------------------------------------------------------------------
# Light friendly theme — soft sky + teal planet accents
# -----------------------------------------------------------------------------
C_BG = "#F5F7FB"
C_PANEL = "#FFFFFF"
C_PANEL_2 = "#F0F4FA"
C_BORDER = "#D8E0EC"
C_TEAL = "#0D9488"
C_TEAL_HOVER = "#14B8A6"
C_TEAL_SOFT = "#CCFBF1"
C_TEAL_DEEP = "#0F766E"
C_TEXT = "#1E293B"
C_MUTED = "#64748B"
C_ACCENT = "#FB7185"
C_STAR = "#FFFFFF"
CARD_IDLE = "#E2E8F0"
CARD_SELECTED = "#0D9488"

PREVIEW_COLS_MIN = 3
PREVIEW_SIZE = (120, 68)
FILMSTRIP_HEIGHT = 140
CLICK_DELAY_MS = 280
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".wmv", ".flv"}

# Quality presets: sample interval / candidate count / min gap (sec)
QUALITY_PRESETS: dict[str, dict[str, float | int]] = {
    "fast": {"every": 8, "top": 6, "min_gap": 2.0},
    "balanced": {"every": DEFAULT_EVERY, "top": DEFAULT_TOP, "min_gap": DEFAULT_MIN_GAP},
    "thorough": {"every": 1, "top": 16, "min_gap": 1.0},
}

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")


def _register_fonts() -> None:
    if not FONTS.exists() or sys.platform != "win32":
        return
    for ttf in FONTS.glob("*.ttf"):
        try:
            ctypes.windll.gdi32.AddFontResourceExW(str(ttf), 0x10, 0)
        except Exception:
            pass


def _font(family: str, size: int, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=family, size=size, weight=weight)


def _icon(name: str, variant: str = "teal", size: tuple[int, int] = (18, 18)) -> ctk.CTkImage | None:
    path = ICONS / f"{name}_{variant}.png"
    if not path.exists():
        return None
    img = Image.open(path).convert("RGBA")
    return ctk.CTkImage(light_image=img, dark_image=img, size=size)


class HoverTooltip:
    """Lightweight hover popover for the (?) help marks."""

    def __init__(self, widget: tk.Misc, text_getter) -> None:
        self.widget = widget
        self.text_getter = text_getter
        self._tip: tk.Toplevel | None = None
        widget.bind("<Enter>", self._show, add="+")
        widget.bind("<Leave>", self._hide, add="+")

    def _show(self, _event: tk.Event | None = None) -> None:
        self._hide()
        text = ""
        try:
            text = str(self.text_getter() or "").strip()
        except Exception:
            return
        if not text:
            return
        tip = tk.Toplevel(self.widget)
        tip.wm_overrideredirect(True)
        try:
            tip.attributes("-topmost", True)
        except tk.TclError:
            pass
        tip.configure(bg=C_TEXT)
        frame = tk.Frame(tip, bg=C_TEXT, padx=1, pady=1)
        frame.pack()
        lbl = tk.Label(
            frame,
            text=text,
            justify="left",
            wraplength=280,
            background="#0F172A",
            foreground="#F8FAFC",
            font=("Segoe UI", 9),
            padx=10,
            pady=8,
        )
        lbl.pack()
        tip.update_idletasks()
        try:
            x = self.widget.winfo_rootx() + 18
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        except tk.TclError:
            tip.destroy()
            return
        tip.geometry(f"+{x}+{y}")
        self._tip = tip

    def _hide(self, _event: tk.Event | None = None) -> None:
        if self._tip is not None:
            try:
                self._tip.destroy()
            except Exception:
                pass
            self._tip = None


def _load_settings() -> dict:
    # Migrate from pre-rename Sharp Thumbnails settings if needed
    legacy_dirs = [
        Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SharpThumbnails",
        Path(__file__).resolve().parent / ".sharp_thumbnails_data",
    ]
    if not SETTINGS_PATH.exists():
        for legacy in legacy_dirs:
            old = legacy / "settings.json"
            if old.is_file():
                try:
                    SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(old, SETTINGS_PATH)
                    break
                except OSError:
                    pass
    if not SETTINGS_PATH.exists():
        return {}
    try:
        return json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _save_settings(data: dict) -> None:
    try:
        SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
        SETTINGS_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except OSError:
        pass


def _open_path(path: Path) -> None:
    path = Path(path)
    if sys.platform.startswith("win"):
        os.startfile(str(path))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=False)
    else:
        subprocess.run(["xdg-open", str(path)], check=False)


def _apply_window_icon(win: tk.Misc) -> None:
    """Use Darklyra icon instead of the default Python feather on Windows."""
    if not APP_ICON_ICO.exists():
        return
    try:
        # `default=` makes child Toplevels inherit this icon (Windows)
        win.iconbitmap(default=str(APP_ICON_ICO))  # type: ignore[call-arg]
    except Exception:
        try:
            win.iconbitmap(str(APP_ICON_ICO))
        except Exception:
            pass


class ImageViewerWindow(ctk.CTkToplevel):
    """Built-in image preview: zoom, pan, fullscreen — separate from main app."""

    def __init__(
        self,
        master: tk.Misc,
        path: Path,
        *,
        gallery: list[Path] | None = None,
    ) -> None:
        super().__init__(master)
        self.title(t("viewer_title", name=path.name))
        self.geometry("980x720")
        self.minsize(520, 400)
        self.configure(fg_color=C_BG)
        self.transient(master)  # stay related, but separate window
        _apply_window_icon(self)

        self._gallery = [Path(p) for p in (gallery or [path])]
        try:
            self._index = self._gallery.index(Path(path))
        except ValueError:
            self._gallery = [Path(path)]
            self._index = 0

        self._pil: Image.Image | None = None
        self._tk_img: ImageTk.PhotoImage | None = None
        self._zoom = 1.0
        self._fit_mode = True
        self._fullscreen = False
        self._drag_last: tuple[int, int] | None = None
        self._img_id: int | None = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        toolbar = ctk.CTkFrame(self, fg_color=C_PANEL, corner_radius=0, height=48)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.grid_columnconfigure(1, weight=1)

        left = ctk.CTkFrame(toolbar, fg_color="transparent")
        left.grid(row=0, column=0, sticky="w", padx=10, pady=8)
        for text, cmd, width in (
            ("−", lambda: self._bump_zoom(1 / 1.25), 52),
            ("+", lambda: self._bump_zoom(1.25), 52),
            (t("viewer_fit"), self._fit, 52),
            ("100%", self._actual, 52),
        ):
            ctk.CTkButton(
                left,
                text=text,
                width=width,
                height=32,
                fg_color=C_PANEL_2,
                hover_color=C_BORDER,
                text_color=C_TEXT,
                command=cmd,
            ).pack(side="left", padx=3)

        self._title_lbl = ctk.CTkLabel(
            toolbar, text="", text_color=C_TEXT, font=ctk.CTkFont(size=13)
        )
        self._title_lbl.grid(row=0, column=1, sticky="ew", padx=8)

        right = ctk.CTkFrame(toolbar, fg_color="transparent")
        right.grid(row=0, column=2, sticky="e", padx=10, pady=8)
        ctk.CTkButton(
            right, text="◀", width=40, height=32, fg_color=C_PANEL_2, hover_color=C_BORDER,
            text_color=C_TEXT, command=lambda: self._nav(-1),
        ).pack(side="left", padx=3)
        ctk.CTkButton(
            right, text="▶", width=40, height=32, fg_color=C_PANEL_2, hover_color=C_BORDER,
            text_color=C_TEXT, command=lambda: self._nav(1),
        ).pack(side="left", padx=3)
        ctk.CTkButton(
            right, text=t("viewer_fullscreen"), width=96, height=32, fg_color=C_TEAL_DEEP,
            hover_color=C_TEAL, text_color=C_STAR, command=self._toggle_fullscreen,
        ).pack(side="left", padx=3)
        ctk.CTkButton(
            right, text=t("viewer_maximize"), width=88, height=32, fg_color=C_PANEL_2,
            hover_color=C_BORDER, text_color=C_TEXT, command=self._maximize,
        ).pack(side="left", padx=3)

        self.canvas = tk.Canvas(self, bg="#1E293B", highlightthickness=0, cursor="fleur")
        self.canvas.grid(row=1, column=0, sticky="nsew")

        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<MouseWheel>", self._on_wheel)
        self.canvas.bind("<Button-4>", lambda e: self._on_wheel_linux(e, 1))
        self.canvas.bind("<Button-5>", lambda e: self._on_wheel_linux(e, -1))
        self.canvas.bind("<ButtonPress-1>", self._drag_start)
        self.canvas.bind("<B1-Motion>", self._drag_move)
        self.canvas.bind("<ButtonRelease-1>", self._drag_end)
        self.bind("<F11>", lambda _e: self._toggle_fullscreen())
        self.bind("<Escape>", self._on_escape)
        self.bind("<Left>", lambda _e: self._nav(-1))
        self.bind("<Right>", lambda _e: self._nav(1))
        self.bind("<plus>", lambda _e: self._bump_zoom(1.25))
        self.bind("<minus>", lambda _e: self._bump_zoom(1 / 1.25))
        self.bind("<Control-0>", lambda _e: self._fit())

        self.after(40, self._load_current)
        self.after(80, self.lift)
        self.after(100, self.focus_force)

    def _load_current(self) -> None:
        path = self._gallery[self._index]
        try:
            self._pil = Image.open(path).convert("RGB")
        except OSError as exc:
            messagebox.showerror(APP_TITLE, t("open_preview_fail", error=exc), parent=self)
            self.destroy()
            return
        self.title(t("viewer_title", name=path.name))
        n = len(self._gallery)
        self._title_lbl.configure(text=f"{path.name}   ·   {self._index + 1}/{n}")
        self._fit_mode = True
        self._zoom = 1.0
        self._render(reset_view=True)

    def _nav(self, delta: int) -> None:
        if len(self._gallery) < 2:
            return
        self._index = (self._index + delta) % len(self._gallery)
        self._load_current()

    def _fit(self) -> None:
        self._fit_mode = True
        self._render(reset_view=True)

    def _actual(self) -> None:
        self._fit_mode = False
        self._zoom = 1.0
        self._render(reset_view=True)

    def _bump_zoom(self, factor: float) -> None:
        self._fit_mode = False
        self._zoom = max(0.05, min(8.0, self._zoom * factor))
        self._render()

    def _on_wheel(self, event: tk.Event) -> None:
        self._bump_zoom(1.15 if event.delta > 0 else 1 / 1.15)

    def _on_wheel_linux(self, _event: tk.Event, direction: int) -> None:
        self._bump_zoom(1.15 if direction > 0 else 1 / 1.15)

    def _drag_start(self, event: tk.Event) -> None:
        self._drag_last = (event.x, event.y)
        self.canvas.scan_mark(event.x, event.y)

    def _drag_move(self, event: tk.Event) -> None:
        if self._drag_last is None:
            return
        self.canvas.scan_dragto(event.x, event.y, gain=1)

    def _drag_end(self, _event: tk.Event) -> None:
        self._drag_last = None

    def _toggle_fullscreen(self) -> None:
        self._fullscreen = not self._fullscreen
        self.attributes("-fullscreen", self._fullscreen)

    def _maximize(self) -> None:
        self._fullscreen = False
        self.attributes("-fullscreen", False)
        try:
            self.state("zoomed")
        except tk.TclError:
            self.geometry("1280x860")

    def _on_escape(self, _event: tk.Event | None = None) -> None:
        if self._fullscreen:
            self._fullscreen = False
            self.attributes("-fullscreen", False)
        else:
            self.destroy()

    def _on_canvas_configure(self, _event: tk.Event) -> None:
        # Only re-fit on resize; zoomed pan must not rebuild (itu yang ngebatesin tepi)
        if self._fit_mode and self._pil is not None:
            self._render(reset_view=True)

    def _center_view(self, total_w: float, total_h: float, cw: int, ch: int) -> None:
        if total_w <= 0 or total_h <= 0:
            return
        self.canvas.xview_moveto(max(0.0, (total_w - cw) / 2 / total_w))
        self.canvas.yview_moveto(max(0.0, (total_h - ch) / 2 / total_h))

    def _render(self, reset_view: bool = False) -> None:
        if self._pil is None:
            return
        cw = max(self.canvas.winfo_width(), 100)
        ch = max(self.canvas.winfo_height(), 100)
        iw, ih = self._pil.size

        if self._fit_mode:
            self._zoom = max(0.05, min(cw / iw, ch / ih))

        tw = max(1, int(iw * self._zoom))
        th = max(1, int(ih * self._zoom))

        # Keep viewport center across zoom rebuilds
        old_cx = self.canvas.canvasx(cw / 2)
        old_cy = self.canvas.canvasy(ch / 2)

        shown = self._pil.resize((tw, th), Image.Resampling.LANCZOS)
        self._tk_img = ImageTk.PhotoImage(shown)
        self.canvas.delete("all")

        # Padding besar di SEMUA sisi supaya tepi atas/kiri/kanan/bawah
        # bisa digeser sampai ke tengah layar
        pad_x = max(cw, tw // 2 + 1)
        pad_y = max(ch, th // 2 + 1)
        self._img_id = self.canvas.create_image(
            pad_x, pad_y, image=self._tk_img, anchor="nw", tags=("photo",)
        )
        total_w = float(tw + 2 * pad_x)
        total_h = float(th + 2 * pad_y)
        self.canvas.configure(scrollregion=(0, 0, total_w, total_h))

        if reset_view or self._fit_mode:
            self._center_view(total_w, total_h, cw, ch)
        else:
            # Restore previous center as closely as possible
            self.canvas.xview_moveto(max(0.0, (old_cx - cw / 2) / total_w))
            self.canvas.yview_moveto(max(0.0, (old_cy - ch / 2) / total_h))


class DarklyraApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        _register_fonts()
        self.title(f"{t('app_title')}  ·  v{APP_VERSION}")
        self.geometry("1100x880")
        self.minsize(920, 720)
        self.configure(fg_color=C_BG)
        _apply_window_icon(self)

        self.video_path: Path | None = None
        self.save_dir: Path | None = None
        self._temp_dir: Path | None = None
        self._temp_dirs: list[Path] = []
        self._preview_refs: list[ctk.CTkImage] = []
        self._icon_refs: list[ctk.CTkImage] = []
        self._result_paths: list[Path] = []
        self._result_meta: dict[Path, ScoredFrame] = {}
        self._all_items: list[tuple[Path, ScoredFrame | None]] = []
        self._selected: set[Path] = set()
        self._card_widgets: dict[Path, ctk.CTkFrame] = {}
        self._busy = False
        self._cancel_event = threading.Event()
        self._ui_mode = "landing"  # landing | workspace
        self._preview_cols = 5
        self._resize_job: str | None = None
        self._controls_height_job: str | None = None
        self._controls_compact = False
        self._progress_display = 0.0
        self._progress_target = 0.0
        self._progress_flush_job: str | None = None
        self._pending_frac = 0.0
        self._pending_msg = ""
        self._click_job: str | None = None
        self._click_path: Path | None = None
        self._filmstrip_job: str | None = None
        self._viewer_windows: list[ImageViewerWindow] = []
        self._last_fps = 30.0
        self._last_duration = 0.0
        self._meta_path: Path | None = None  # path that _last_fps/_last_duration belong to
        self._video_loaded = False
        self._saved = _load_settings()
        set_lang(str(self._saved.get("lang") or LANG_ID))

        self._f_title = _font("Manrope", 28, "bold")
        self._f_h2 = _font("Manrope", 14, "bold")
        self._f_body = _font("Inter", 13)
        self._f_small = _font("Inter", 11)
        self._f_btn = _font("Inter", 13, "bold")

        self._build()
        self._build_menubar()
        self._apply_saved_settings()
        self._enable_drag_drop()
        self.bind("<Configure>", self._on_resize)
        self.bind("<F11>", lambda _e: self.video_pane.toggle_fullscreen())
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        atexit.register(self._cleanup_temps)
        self.after(16, self._tick_progress)
        self.after(120, lambda: self._pulse_border(0))

    def _keep(self, img: ctk.CTkImage | None) -> ctk.CTkImage | None:
        if img is not None:
            self._icon_refs.append(img)
        return img

    def _show_landing(self) -> None:
        self._ui_mode = "landing"
        try:
            self.workspace.grid_remove()
        except Exception:
            pass
        self.landing.grid(row=0, column=0, sticky="nsew", padx=24, pady=48)
        self._hide_process_overlay()
        try:
            self.body._parent_canvas.yview_moveto(0)  # type: ignore[attr-defined]
        except Exception:
            pass
        self.after(80, lambda: self._pulse_border(0))

    def _set_landing_empty_ui(self) -> None:
        try:
            self.landing_ready_box.grid_remove()
        except Exception:
            pass
        self.landing_empty.grid(row=0, column=0)
        self.landing_file.configure(text="")
        self.landing_meta.configure(text="")
        try:
            self.landing_thumb.configure(image="", text="")
        except Exception:
            try:
                self.landing_thumb.configure(text="")
            except Exception:
                pass
        self._landing_preview_ref = None
        self._landing_preview_refs.clear()
        self.landing_run_btn.configure(state="disabled", text=t("find_sharp"))
        self.landing_drop.configure(border_color=C_BORDER, height=280)
        self.landing_drop.grid_propagate(False)

    def _set_landing_ready_ui(self, name: str, meta: str, thumb: ctk.CTkImage | None) -> None:
        try:
            self.landing_empty.grid_remove()
        except Exception:
            pass
        self.landing_ready_box.grid(row=0, column=0)
        self.landing_ready_title.configure(text=t("landing_ready"))
        self.landing_file.configure(text=name)
        self.landing_meta.configure(text=meta)
        if thumb is not None:
            # Keep previous thumb alive until the new one is attached (Tk pyimage safety)
            self._landing_preview_refs.append(thumb)
            self._landing_preview_ref = thumb
            self.landing_thumb.configure(image=thumb, text="")
            if len(self._landing_preview_refs) > 2:
                self._landing_preview_refs[:] = self._landing_preview_refs[-2:]
        else:
            try:
                self.landing_thumb.configure(image="", text="")
            except Exception:
                try:
                    self.landing_thumb.configure(text="")
                except Exception:
                    pass
            self._landing_preview_ref = None
        self.landing_run_btn.configure(state="normal", text=t("find_sharp"))
        self.landing_drop.configure(border_color=C_TEAL, height=340)
        self.landing_drop.grid_propagate(False)

    def _grab_landing_thumb(self, path: Path) -> tuple[ctk.CTkImage | None, str]:
        """Return (thumbnail, duration text) for the landing ready card.

        Also caches fps/duration on self so the workspace load can skip a second open.
        """
        dur_txt = ""
        thumb = None
        try:
            import cv2

            cap = cv2.VideoCapture(str(path))
            if not cap.isOpened():
                return None, ""
            fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0) or 30.0
            total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            duration = (total / fps) if total and fps else 0.0
            self._last_fps = fps
            self._last_duration = duration
            self._meta_path = path.resolve()
            if duration > 0:
                dur_txt = human_timecode(duration)
            # Prefer a frame near ~12% so black intros are less common
            target = int(total * 0.12) if total > 10 else 0
            if target > 0:
                cap.set(cv2.CAP_PROP_POS_FRAMES, target)
            ok, frame = cap.read()
            if not ok:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ok, frame = cap.read()
            cap.release()
            if ok and frame is not None:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(rgb)
                img.thumbnail((220, 124), Image.Resampling.BILINEAR)
                thumb = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
        except Exception:
            return None, dur_txt
        return thumb, dur_txt

    def _clear_upload(self) -> None:
        if self._busy:
            messagebox.showinfo(APP_TITLE, t("wait_busy"))
            return
        self.video_path = None
        self._video_loaded = False
        self.video_entry.configure(state="normal")
        self.video_entry.delete(0, "end")
        self.video_entry.configure(state="readonly")
        self.drop_zone.configure(border_color=C_BORDER)
        self._set_landing_empty_ui()
        self.status_label.configure(text="")
        self.after(80, lambda: self._pulse_border(0))

    def _show_workspace(self) -> None:
        self._ui_mode = "workspace"
        try:
            self.landing.grid_remove()
        except Exception:
            pass
        self.workspace.grid(row=0, column=0, sticky="nsew")
        self._hide_process_overlay()

    def _show_process_overlay(self) -> None:
        self.process_title.configure(text=t("processing_title"))
        self.process_hint.configure(text=t("processing_hint"))
        self.process_status.configure(text=t("scanning_status"))
        self.process_pct.configure(text=t("processing_pct", pct=0))
        self.process_bar.set(0)
        self.process_overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.process_overlay.lift()

    def _hide_process_overlay(self) -> None:
        try:
            self.process_overlay.place_forget()
        except Exception:
            pass

    # ------------------------------------------------------------------ UI
    def _build(self) -> None:
        """Landing (upload) → process overlay → workspace (video + filmstrip)."""
        self.geometry("1180x900")
        self.minsize(960, 720)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Scrollable page — avoids the “crushed paper” feel when height is tight
        self.body = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color=C_BORDER,
            scrollbar_button_hover_color=C_TEAL,
        )
        self.body.grid(row=0, column=0, sticky="nsew")
        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_rowconfigure(0, weight=1)

        self.top_var = tk.IntVar(value=DEFAULT_TOP)
        self.every_var = tk.IntVar(value=DEFAULT_EVERY)
        self.gap_var = tk.DoubleVar(value=DEFAULT_MIN_GAP)
        self.quality_var = tk.StringVar(value="balanced")
        self.format_var = tk.StringVar(value="JPG" if DEFAULT_JPG else "PNG")
        self.crop_var = tk.StringVar(value="original")
        self.resize_var = tk.StringVar(value="100%")
        self.timestamp_var = tk.BooleanVar(value=False)
        self.sort_var = tk.StringVar(value="time")
        self.hide_dark_var = tk.BooleanVar(value=False)
        self.hide_blur_var = tk.BooleanVar(value=False)
        self.prefer_faces_var = tk.BooleanVar(value=DEFAULT_PREFER_FACES)
        self.exclude_dark_var = tk.BooleanVar(value=DEFAULT_EXCLUDE_DARK)
        self.exclude_blur_var = tk.BooleanVar(value=DEFAULT_EXCLUDE_BLUR)
        self._setting_labels: list[tuple[ctk.CTkLabel, str, str]] = []
        self._switch_labels: list[tuple[ctk.CTkLabel, str, str]] = []
        self._settings_win: ctk.CTkToplevel | None = None
        self._tip_labels: list[ctk.CTkLabel] = []
        self._hover_tips: list[HoverTooltip] = []
        self._landing_preview_ref: ctk.CTkImage | None = None
        self._landing_preview_refs: list[ctk.CTkImage] = []

        # --- Landing (iLovePDF-style upload first) ---
        self.landing = ctk.CTkFrame(self.body, fg_color="transparent")
        self.landing.grid(row=0, column=0, sticky="nsew", padx=24, pady=48)
        self.landing.grid_columnconfigure(0, weight=1)

        land_brand = ctk.CTkFrame(self.landing, fg_color="transparent")
        land_brand.grid(row=0, column=0, pady=(24, 18))
        if APP_ICON_PNG.exists():
            mark = Image.open(APP_ICON_PNG).convert("RGBA").resize((48, 48), Image.Resampling.LANCZOS)
            land_logo = self._keep(ctk.CTkImage(light_image=mark, dark_image=mark, size=(48, 48)))
            ctk.CTkLabel(land_brand, image=land_logo, text="").pack(side="left", padx=(0, 10))
        self.landing_title_brand = ctk.CTkLabel(
            land_brand, text=t("app_title"), font=self._f_title, text_color=C_TEXT
        )
        self.landing_title_brand.pack(side="left")

        self.landing_drop = ctk.CTkFrame(
            self.landing,
            fg_color=C_PANEL,
            corner_radius=24,
            border_width=2,
            border_color=C_BORDER,
            height=300,
        )
        self.landing_drop.grid(row=1, column=0, sticky="ew", padx=80)
        self.landing_drop.grid_propagate(False)
        self.landing_drop.grid_columnconfigure(0, weight=1)
        self.landing_drop.grid_rowconfigure(0, weight=1)

        # Empty upload prompt
        self.landing_empty = ctk.CTkFrame(self.landing_drop, fg_color="transparent")
        self.landing_empty.grid(row=0, column=0)
        up_big = self._keep(_icon("upload", "teal", (28, 28)))
        self.landing_upload_ico = ctk.CTkLabel(self.landing_empty, image=up_big, text="")
        self.landing_upload_ico.pack(pady=(8, 10))
        self.landing_title = ctk.CTkLabel(
            self.landing_empty, text=t("landing_title"), font=self._f_h2, text_color=C_TEXT
        )
        self.landing_title.pack()
        self.landing_sub = ctk.CTkLabel(
            self.landing_empty, text=t("landing_sub"), font=self._f_body, text_color=C_MUTED
        )
        self.landing_sub.pack(pady=(4, 14))
        land_btns = ctk.CTkFrame(self.landing_empty, fg_color="transparent")
        land_btns.pack()
        up_ico_l = self._keep(_icon("upload", "white", (13, 13)))
        self.landing_browse_btn = ctk.CTkButton(
            land_btns,
            text=t("browse"),
            image=up_ico_l,
            compound="left",
            width=120,
            height=36,
            font=self._f_btn,
            fg_color=C_TEAL,
            hover_color=C_TEAL_HOVER,
            text_color=C_STAR,
            corner_radius=999,
            command=self._browse_video,
        )
        self.landing_browse_btn.pack(side="left", padx=(0, 8))
        self.landing_settings_btn = ctk.CTkButton(
            land_btns,
            text=t("settings_btn"),
            width=110,
            height=36,
            font=self._f_small,
            fg_color=C_PANEL_2,
            hover_color=C_TEAL_SOFT,
            text_color=C_TEAL_DEEP,
            border_width=1,
            border_color=C_BORDER,
            corner_radius=999,
            command=self._toggle_settings_panel,
        )
        self.landing_settings_btn.pack(side="left")

        # Ready state: thumbnail + file info
        self.landing_ready_box = ctk.CTkFrame(self.landing_drop, fg_color="transparent")
        ready_inner = ctk.CTkFrame(self.landing_ready_box, fg_color="transparent")
        ready_inner.pack(padx=18, pady=14)
        self.landing_thumb = ctk.CTkLabel(
            ready_inner,
            text="",
            width=220,
            height=124,
            fg_color="#0F172A",
            corner_radius=12,
        )
        self.landing_thumb.pack(pady=(0, 10))
        self.landing_ready_title = ctk.CTkLabel(
            ready_inner, text=t("landing_ready"), font=self._f_h2, text_color=C_TEAL_DEEP
        )
        self.landing_ready_title.pack()
        self.landing_file = ctk.CTkLabel(
            ready_inner, text="", font=self._f_body, text_color=C_TEXT
        )
        self.landing_file.pack(pady=(2, 0))
        self.landing_meta = ctk.CTkLabel(
            ready_inner, text="", font=self._f_small, text_color=C_MUTED
        )
        self.landing_meta.pack(pady=(2, 10))
        ready_btns = ctk.CTkFrame(ready_inner, fg_color="transparent")
        ready_btns.pack()
        self.landing_change_btn = ctk.CTkButton(
            ready_btns,
            text=t("browse_change"),
            width=118,
            height=32,
            font=self._f_small,
            fg_color=C_TEAL,
            hover_color=C_TEAL_HOVER,
            text_color=C_STAR,
            corner_radius=999,
            command=self._browse_video,
        )
        self.landing_change_btn.pack(side="left", padx=(0, 8))
        self.landing_cancel_upload_btn = ctk.CTkButton(
            ready_btns,
            text=t("cancel_upload"),
            width=128,
            height=32,
            font=self._f_small,
            fg_color=C_PANEL_2,
            hover_color="#FEE2E2",
            text_color=C_ACCENT,
            border_width=1,
            border_color=C_BORDER,
            corner_radius=999,
            command=self._clear_upload,
        )
        self.landing_cancel_upload_btn.pack(side="left", padx=(0, 8))
        self.landing_settings_btn2 = ctk.CTkButton(
            ready_btns,
            text=t("settings_btn"),
            width=100,
            height=32,
            font=self._f_small,
            fg_color=C_PANEL,
            hover_color=C_TEAL_SOFT,
            text_color=C_TEAL_DEEP,
            border_width=1,
            border_color=C_BORDER,
            corner_radius=999,
            command=self._toggle_settings_panel,
        )
        self.landing_settings_btn2.pack(side="left")

        preset_row = ctk.CTkFrame(self.landing, fg_color="transparent")
        preset_row.grid(row=2, column=0, pady=(18, 0))
        self.preset_label = ctk.CTkLabel(
            preset_row, text=t("preset_label"), font=self._f_small, text_color=C_MUTED
        )
        self.preset_label.pack(side="left", padx=(0, 8))
        self.quality_segment = ctk.CTkSegmentedButton(
            preset_row,
            values=[t("preset_fast"), t("preset_balanced"), t("preset_thorough")],
            command=self._on_quality_segment,
            font=self._f_small,
            fg_color=C_PANEL_2,
            selected_color=C_TEAL,
            selected_hover_color=C_TEAL_HOVER,
            unselected_color=C_PANEL,
            unselected_hover_color=C_TEAL_SOFT,
            text_color=C_TEXT,
            text_color_disabled=C_MUTED,
            height=32,
        )
        self.quality_segment.set(t("preset_balanced"))
        self.quality_segment.pack(side="left")

        play_ico_l = self._keep(_icon("scan-search", "white", (15, 15)))
        self.landing_run_btn = ctk.CTkButton(
            self.landing,
            text=t("find_sharp"),
            image=play_ico_l,
            compound="left",
            height=42,
            font=self._f_btn,
            fg_color=C_TEAL,
            hover_color=C_TEAL_HOVER,
            text_color=C_STAR,
            corner_radius=999,
            state="disabled",
            command=self._start_extract,
        )
        self.landing_run_btn.grid(row=3, column=0, pady=(18, 8))
        self.landing_howto_btn = ctk.CTkButton(
            self.landing,
            text=t("menu_howto"),
            width=100,
            height=30,
            font=self._f_small,
            fg_color="transparent",
            hover_color=C_TEAL_SOFT,
            text_color=C_MUTED,
            command=self._show_howto,
        )
        self.landing_howto_btn.grid(row=4, column=0, pady=(0, 20))

        # --- Workspace (shown after process) ---
        self.workspace = ctk.CTkFrame(self.body, fg_color="transparent")
        self.workspace.grid_columnconfigure(0, weight=1)

        # --- Chrome: brand + source + actions ---
        chrome = ctk.CTkFrame(self.workspace, fg_color="transparent")
        chrome.grid(row=0, column=0, sticky="ew", padx=24, pady=(18, 8))
        chrome.grid_columnconfigure(1, weight=1)

        logo = None
        if APP_ICON_PNG.exists():
            mark = Image.open(APP_ICON_PNG).convert("RGBA").resize((36, 36), Image.Resampling.LANCZOS)
            logo = self._keep(ctk.CTkImage(light_image=mark, dark_image=mark, size=(36, 36)))
        brand = ctk.CTkFrame(chrome, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="w", padx=(0, 10))
        if logo:
            ctk.CTkLabel(brand, image=logo, text="").pack(side="left", padx=(0, 8))
        self.title_label = ctk.CTkLabel(
            brand, text=t("app_title"), font=self._f_title, text_color=C_TEXT
        )
        self.title_label.pack(side="left")

        self.drop_zone = ctk.CTkFrame(
            chrome, fg_color=C_PANEL, corner_radius=999, border_width=1, border_color=C_BORDER, height=44
        )
        self.drop_zone.grid(row=0, column=1, sticky="ew", padx=(4, 8))
        self.drop_zone.grid_columnconfigure(1, weight=1)
        self.drop_zone.grid_propagate(False)
        v_ico = self._keep(_icon("video", "teal", (16, 16)))
        ctk.CTkLabel(self.drop_zone, image=v_ico, text="").grid(row=0, column=0, padx=(12, 4), pady=5)
        self.video_entry = ctk.CTkEntry(
            self.drop_zone,
            placeholder_text=t("drop_placeholder"),
            height=30,
            font=self._f_body,
            fg_color=C_PANEL,
            border_width=0,
            text_color=C_TEXT,
        )
        self.video_entry.grid(row=0, column=1, sticky="ew", padx=2, pady=5)
        self.video_entry.configure(state="readonly")
        up_ico = self._keep(_icon("upload", "white", (13, 13)))
        self.browse_btn = ctk.CTkButton(
            self.drop_zone,
            text=t("browse"),
            image=up_ico,
            compound="left",
            width=88,
            height=28,
            font=self._f_small,
            fg_color=C_TEAL,
            hover_color=C_TEAL_HOVER,
            text_color=C_STAR,
            corner_radius=999,
            command=self._browse_video,
        )
        self.browse_btn.grid(row=0, column=2, padx=(2, 8), pady=5)

        actions = ctk.CTkFrame(chrome, fg_color="transparent")
        actions.grid(row=0, column=2, sticky="e")
        self.settings_btn = ctk.CTkButton(
            actions,
            text=t("settings_btn"),
            width=88,
            height=32,
            font=self._f_small,
            fg_color=C_PANEL,
            hover_color=C_TEAL_SOFT,
            text_color=C_TEAL_DEEP,
            border_width=1,
            border_color=C_BORDER,
            corner_radius=999,
            command=self._toggle_settings_panel,
        )
        self.settings_btn.pack(side="left", padx=(0, 6))
        self.howto_btn = ctk.CTkButton(
            actions,
            text=t("menu_howto"),
            width=78,
            height=32,
            font=self._f_small,
            fg_color="transparent",
            hover_color=C_TEAL_SOFT,
            text_color=C_TEAL_DEEP,
            border_width=1,
            border_color=C_BORDER,
            corner_radius=999,
            command=self._show_howto,
        )
        self.howto_btn.pack(side="left", padx=(0, 6))
        refresh_ico = self._keep(_icon("upload", "teal", (13, 13)))
        self.refresh_btn = ctk.CTkButton(
            actions,
            text=t("video_new"),
            image=refresh_ico,
            compound="left",
            width=100,
            height=32,
            font=self._f_small,
            fg_color=C_PANEL,
            hover_color=C_TEAL_SOFT,
            text_color=C_TEAL_DEEP,
            border_width=1,
            border_color=C_BORDER,
            corner_radius=999,
            command=self._refresh_session,
        )
        self.refresh_btn.pack(side="left")

        # --- Toolbar: find / save / filmstrip tools ---
        toolbar = ctk.CTkFrame(self.workspace, fg_color="transparent")
        toolbar.grid(row=1, column=0, sticky="ew", padx=24, pady=(4, 2))
        toolbar.grid_columnconfigure(1, weight=1)

        left_tools = ctk.CTkFrame(toolbar, fg_color="transparent")
        left_tools.grid(row=0, column=0, sticky="w")
        play_ico = self._keep(_icon("scan-search", "white", (15, 15)))
        self.run_btn = ctk.CTkButton(
            left_tools,
            text=t("find_sharp"),
            image=play_ico,
            compound="left",
            height=34,
            font=self._f_btn,
            fg_color=C_TEAL,
            hover_color=C_TEAL_HOVER,
            text_color=C_STAR,
            corner_radius=999,
            command=self._start_extract,
        )
        self.run_btn.pack(side="left")
        save_ico = self._keep(_icon("folder-open", "white", (13, 13)))
        self.save_btn = ctk.CTkButton(
            left_tools,
            text=t("save_selected"),
            image=save_ico,
            compound="left",
            height=34,
            width=132,
            state="disabled",
            font=self._f_small,
            fg_color=C_TEAL_DEEP,
            hover_color=C_TEAL,
            text_color=C_STAR,
            corner_radius=999,
            command=self._save_selected,
        )
        self.save_btn.pack(side="left", padx=(8, 0))
        self.save_all_btn = ctk.CTkButton(
            left_tools,
            text=t("save_all"),
            height=34,
            width=118,
            state="disabled",
            font=self._f_small,
            fg_color=C_PANEL,
            hover_color=C_TEAL_SOFT,
            text_color=C_TEAL_DEEP,
            border_width=1,
            border_color=C_BORDER,
            corner_radius=999,
            command=self._save_all,
        )
        self.save_all_btn.pack(side="left", padx=(8, 0))
        grid_ico = self._keep(_icon("layout-grid", "teal", (13, 13)))
        self.collage_btn = ctk.CTkButton(
            left_tools,
            text=t("collage"),
            image=grid_ico,
            compound="left",
            height=34,
            width=118,
            state="disabled",
            font=self._f_small,
            fg_color=C_PANEL,
            hover_color=C_TEAL_SOFT,
            text_color=C_TEAL_DEEP,
            border_width=1,
            border_color=C_BORDER,
            corner_radius=999,
            command=self._make_collage,
        )
        self.collage_btn.pack(side="left", padx=(8, 0))
        self.select_all_btn = ctk.CTkButton(
            left_tools,
            text=t("select_all"),
            height=30,
            width=86,
            state="disabled",
            font=self._f_small,
            fg_color="transparent",
            hover_color=C_TEAL_SOFT,
            text_color=C_MUTED,
            command=self._select_all,
        )
        self.select_all_btn.pack(side="left", padx=(6, 0))
        self.clear_sel_btn = ctk.CTkButton(
            left_tools,
            text=t("clear_sel"),
            height=30,
            width=76,
            state="disabled",
            font=self._f_small,
            fg_color="transparent",
            hover_color=C_TEAL_SOFT,
            text_color=C_MUTED,
            command=self._clear_selection,
        )
        self.clear_sel_btn.pack(side="left")

        right_tools = ctk.CTkFrame(toolbar, fg_color="transparent")
        right_tools.grid(row=0, column=1, sticky="e")
        self.sort_label = ctk.CTkLabel(right_tools, text=t("sort_by"), font=self._f_small, text_color=C_MUTED)
        self.sort_label.pack(side="left", padx=(0, 4))
        self.sort_menu = ctk.CTkOptionMenu(
            right_tools,
            values=[t("sort_time"), t("sort_score"), t("sort_faces")],
            width=100,
            height=28,
            font=self._f_small,
            fg_color=C_PANEL_2,
            button_color=C_TEAL,
            button_hover_color=C_TEAL_HOVER,
            dropdown_fg_color=C_PANEL,
            command=self._on_sort_menu,
        )
        self.sort_menu.set(t("sort_time"))
        self.sort_menu.pack(side="left")

        hide_box = ctk.CTkFrame(right_tools, fg_color="transparent")
        hide_box.pack(side="left", padx=(14, 0))
        self.hide_label = ctk.CTkLabel(
            hide_box, text=t("hide_label"), font=self._f_small, text_color=C_MUTED
        )
        self.hide_label.pack(anchor="w")
        hide_opts = ctk.CTkFrame(hide_box, fg_color="transparent")
        hide_opts.pack(anchor="w")
        self.hide_dark_chk = ctk.CTkCheckBox(
            hide_opts,
            text=t("hide_dark"),
            variable=self.hide_dark_var,
            font=self._f_small,
            text_color=C_MUTED,
            fg_color=C_TEAL,
            hover_color=C_TEAL_HOVER,
            border_color=C_BORDER,
            command=self._refilter_preview,
            width=70,
            checkbox_width=16,
            checkbox_height=16,
        )
        self.hide_dark_chk.pack(side="left", padx=(0, 8))
        self.hide_blur_chk = ctk.CTkCheckBox(
            hide_opts,
            text=t("hide_blur"),
            variable=self.hide_blur_var,
            font=self._f_small,
            text_color=C_MUTED,
            fg_color=C_TEAL,
            hover_color=C_TEAL_HOVER,
            border_color=C_BORDER,
            command=self._refilter_preview,
            width=70,
            checkbox_width=16,
            checkbox_height=16,
        )
        self.hide_blur_chk.pack(side="left")

        self.sel_count_label = ctk.CTkLabel(
            right_tools, text="", font=self._f_small, text_color=C_MUTED
        )
        self.sel_count_label.pack(side="left", padx=(12, 0))

        # --- Status (compact; heavy progress lives on process overlay) ---
        status_row = ctk.CTkFrame(self.workspace, fg_color="transparent")
        status_row.grid(row=2, column=0, sticky="ew", padx=24, pady=(10, 0))
        status_row.grid_columnconfigure(0, weight=1)
        self.status_label = ctk.CTkLabel(
            status_row, text="", font=self._f_body, text_color=C_MUTED, anchor="w"
        )
        self.status_label.grid(row=0, column=0, sticky="ew")
        self.tip_bar = ctk.CTkLabel(
            status_row, text="", font=self._f_small, text_color=C_MUTED, anchor="e"
        )
        self.tip_bar.grid(row=0, column=1, sticky="e", padx=(12, 0))
        self.progress = ctk.CTkProgressBar(
            status_row, height=8, progress_color=C_TEAL, fg_color=C_BORDER, corner_radius=999
        )
        self.progress.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.progress.set(0)

        # --- Hero video (fixed height so it never crushes the filmstrip) ---
        self.video_pane = VideoPreviewPane(self.workspace, on_capture=self._on_manual_capture)
        self.video_pane.configure(height=460)
        self.video_pane.grid(row=3, column=0, sticky="ew", padx=24, pady=(14, 12))
        self.video_pane.grid_propagate(False)

        # --- Filmstrip ---
        strip_wrap = ctk.CTkFrame(
            self.workspace,
            fg_color=C_PANEL,
            corner_radius=16,
            border_width=1,
            border_color=C_BORDER,
            height=200,
        )
        strip_wrap.grid(row=4, column=0, sticky="ew", padx=24, pady=(0, 28))
        strip_wrap.grid_propagate(False)
        strip_wrap.grid_columnconfigure(0, weight=1)
        strip_wrap.grid_rowconfigure(1, weight=1)

        strip_head = ctk.CTkFrame(strip_wrap, fg_color="transparent")
        strip_head.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 4))
        img_ico = self._keep(_icon("images", "teal", (16, 16)))
        self.preview_heading = ctk.CTkLabel(
            strip_head,
            text=f"  {t('filmstrip')}",
            image=img_ico,
            compound="left",
            font=self._f_h2,
            text_color=C_TEXT,
        )
        self.preview_heading.pack(side="left")

        self.preview_scroll = ctk.CTkScrollableFrame(
            strip_wrap,
            fg_color="transparent",
            orientation="horizontal",
            height=140,
            scrollbar_button_color=C_BORDER,
            scrollbar_button_hover_color=C_TEAL,
        )
        self.preview_scroll.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 12))
        self.preview_empty: ctk.CTkLabel | None = None

        # Tips aliases (legacy helpers)
        self.tips_row = ctk.CTkFrame(self, fg_color="transparent")
        self.controls_scroll = self.tips_row
        self._traced_vars: set[int] = set()

        # --- CapCut-style process overlay (covers whole window; Alt+Tab friendly) ---
        self.process_overlay = ctk.CTkFrame(self, fg_color=C_BG, corner_radius=0)
        ov = ctk.CTkFrame(self.process_overlay, fg_color="transparent")
        ov.place(relx=0.5, rely=0.45, anchor="center")
        self.process_title = ctk.CTkLabel(
            ov, text=t("processing_title"), font=self._f_title, text_color=C_TEXT
        )
        self.process_title.pack(pady=(0, 8))
        self.process_pct = ctk.CTkLabel(
            ov, text=t("processing_pct", pct=0), font=self._f_h2, text_color=C_TEAL_DEEP
        )
        self.process_pct.pack(pady=(0, 16))
        self.process_bar = ctk.CTkProgressBar(
            ov, width=360, height=12, progress_color=C_TEAL, fg_color=C_BORDER, corner_radius=999
        )
        self.process_bar.pack()
        self.process_bar.set(0)
        self.process_hint = ctk.CTkLabel(
            ov, text=t("processing_hint"), font=self._f_body, text_color=C_MUTED
        )
        self.process_hint.pack(pady=(18, 0))
        self.process_status = ctk.CTkLabel(
            ov, text="", font=self._f_small, text_color=C_MUTED
        )
        self.process_status.pack(pady=(6, 0))
        self.cancel_btn = ctk.CTkButton(
            ov,
            text=t("cancel_process"),
            width=120,
            height=34,
            font=self._f_small,
            fg_color=C_PANEL,
            hover_color="#FEE2E2",
            text_color=C_ACCENT,
            border_width=1,
            border_color=C_BORDER,
            corner_radius=999,
            command=self._cancel_extract,
        )
        self.cancel_btn.pack(pady=(22, 0))

        # Settings panel created once (withdrawn) so vars/widgets stay stable
        self._ensure_settings_panel()
        self._set_landing_empty_ui()
        self._show_landing()

    def _ensure_settings_panel(self) -> None:
        if self._settings_win is not None:
            try:
                if self._settings_win.winfo_exists():
                    return
            except Exception:
                pass

        win = ctk.CTkToplevel(self)
        win.title(t("settings_panel_title"))
        win.geometry("560x640")
        win.minsize(420, 480)
        win.configure(fg_color=C_BG)
        win.transient(self)
        _apply_window_icon(win)
        win.withdraw()
        win.grid_columnconfigure(0, weight=1)
        win.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(win, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 4))
        self._settings_title_lbl = ctk.CTkLabel(
            head, text=t("settings_panel_title"), font=self._f_h2, text_color=C_TEXT
        )
        self._settings_title_lbl.pack(side="left")
        self._settings_done_btn = ctk.CTkButton(
            head,
            text=t("settings_done"),
            width=88,
            height=30,
            fg_color=C_TEAL,
            hover_color=C_TEAL_HOVER,
            text_color=C_STAR,
            corner_radius=999,
            command=win.withdraw,
        )
        self._settings_done_btn.pack(side="right")

        scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        scroll.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        scroll.grid_columnconfigure(0, weight=1)
        host = ctk.CTkFrame(scroll, fg_color="transparent")
        host.grid(row=0, column=0, sticky="ew")
        host.grid_columnconfigure(0, weight=1)
        self._populate_settings_host(host)

        win.protocol("WM_DELETE_WINDOW", win.withdraw)
        self._settings_win = win

    def _toggle_settings_panel(self) -> None:
        self._ensure_settings_panel()
        win = self._settings_win
        if win is None:
            return
        try:
            if win.state() == "withdrawn":
                win.deiconify()
                win.lift()
                win.focus_force()
            else:
                win.withdraw()
        except Exception:
            self._settings_win = None
            self._ensure_settings_panel()
            if self._settings_win is not None:
                self._settings_win.deiconify()

    def _populate_settings_host(self, host: ctk.CTkFrame) -> None:
        self._setting_labels.clear()
        self._switch_labels.clear()
        self._hover_tips.clear()

        settings = ctk.CTkFrame(host, fg_color=C_PANEL, corner_radius=14, border_width=1, border_color=C_BORDER)
        settings.grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        for col in range(2):
            settings.grid_columnconfigure(col, weight=1)
        self._setting(settings, 0, "candidates", "candidates_hint", self.top_var)
        self._setting(settings, 1, "sample_every", "sample_hint", self.every_var)

        settings2 = ctk.CTkFrame(host, fg_color=C_PANEL, corner_radius=14, border_width=1, border_color=C_BORDER)
        settings2.grid(row=1, column=0, sticky="ew", padx=4, pady=4)
        for col in range(2):
            settings2.grid_columnconfigure(col, weight=1)
        self._setting(settings2, 0, "min_gap", "min_gap_hint", self.gap_var)
        fmt = ctk.CTkFrame(settings2, fg_color="transparent")
        fmt.grid(row=0, column=1, padx=14, pady=14, sticky="nsew")
        fmt_row = ctk.CTkFrame(fmt, fg_color="transparent")
        fmt_row.pack(anchor="w", fill="x", pady=(0, 8))
        self.fmt_title = ctk.CTkLabel(fmt_row, text=t("save_format"), font=self._f_h2, text_color=C_TEXT)
        self.fmt_title.pack(side="left")
        self._help_mark(fmt_row, "save_format_hint").pack(side="left", padx=(6, 0))
        self.fmt_segment = ctk.CTkSegmentedButton(
            fmt,
            values=["PNG", "JPG", "WEBP"],
            command=self._on_format,
            font=self._f_body,
            selected_color=C_TEAL,
            selected_hover_color=C_TEAL_HOVER,
            unselected_color=C_PANEL_2,
            unselected_hover_color=C_BORDER,
            text_color=C_TEXT,
        )
        self.fmt_segment.set(self.format_var.get())
        self.fmt_segment.pack(anchor="w", fill="x")

        filters = ctk.CTkFrame(host, fg_color=C_PANEL, corner_radius=14, border_width=1, border_color=C_BORDER)
        filters.grid(row=2, column=0, sticky="ew", padx=4, pady=4)
        for c in range(3):
            filters.grid_columnconfigure(c, weight=1)
        self._switch_card(filters, 0, "scan-face", "prefer_faces", "prefer_faces_hint", self.prefer_faces_var)
        self._switch_card(filters, 1, "moon", "exclude_dark", "exclude_dark_hint", self.exclude_dark_var)
        self._switch_card(filters, 2, "sparkles", "exclude_blur", "exclude_blur_hint", self.exclude_blur_var)

        export = ctk.CTkFrame(host, fg_color=C_PANEL, corner_radius=14, border_width=1, border_color=C_BORDER)
        export.grid(row=3, column=0, sticky="ew", padx=4, pady=4)
        for c in range(3):
            export.grid_columnconfigure(c, weight=1)

        crop_box = ctk.CTkFrame(export, fg_color="transparent")
        crop_box.grid(row=0, column=0, padx=12, pady=12, sticky="nsew")
        crop_row = ctk.CTkFrame(crop_box, fg_color="transparent")
        crop_row.pack(anchor="w", fill="x", pady=(0, 6))
        self.crop_title = ctk.CTkLabel(crop_row, text=t("crop_aspect"), font=self._f_h2, text_color=C_TEXT)
        self.crop_title.pack(side="left")
        self._help_mark(crop_row, "crop_hint").pack(side="left", padx=(6, 0))
        self.crop_segment = ctk.CTkSegmentedButton(
            crop_box,
            values=list(ASPECT_PRESETS.keys()),
            command=self._on_crop,
            font=self._f_small,
            selected_color=C_TEAL,
            selected_hover_color=C_TEAL_HOVER,
            unselected_color=C_PANEL_2,
            unselected_hover_color=C_BORDER,
            text_color=C_TEXT,
        )
        self.crop_segment.set(self.crop_var.get() if self.crop_var.get() in ASPECT_PRESETS else "original")
        self.crop_segment.pack(anchor="w", fill="x")

        resize_box = ctk.CTkFrame(export, fg_color="transparent")
        resize_box.grid(row=0, column=1, padx=12, pady=12, sticky="nsew")
        resize_row = ctk.CTkFrame(resize_box, fg_color="transparent")
        resize_row.pack(anchor="w", fill="x", pady=(0, 6))
        self.resize_title = ctk.CTkLabel(
            resize_row, text=t("resize_export"), font=self._f_h2, text_color=C_TEXT
        )
        self.resize_title.pack(side="left")
        self._help_mark(resize_row, "resize_hint").pack(side="left", padx=(6, 0))
        self.resize_segment = ctk.CTkSegmentedButton(
            resize_box,
            values=list(RESIZE_PRESETS.keys()),
            command=self._on_resize_preset,
            font=self._f_small,
            selected_color=C_TEAL,
            selected_hover_color=C_TEAL_HOVER,
            unselected_color=C_PANEL_2,
            unselected_hover_color=C_BORDER,
            text_color=C_TEXT,
        )
        self.resize_segment.set(self.resize_var.get() if self.resize_var.get() in RESIZE_PRESETS else "100%")
        self.resize_segment.pack(anchor="w", fill="x")

        ts_box = ctk.CTkFrame(export, fg_color="transparent")
        ts_box.grid(row=0, column=2, padx=12, pady=12, sticky="nsew")
        ts_row = ctk.CTkFrame(ts_box, fg_color="transparent")
        ts_row.pack(anchor="w", fill="x", pady=(0, 6))
        self.ts_title = ctk.CTkLabel(
            ts_row, text=t("timestamp_overlay"), font=self._f_h2, text_color=C_TEXT
        )
        self.ts_title.pack(side="left")
        self._help_mark(ts_row, "timestamp_hint").pack(side="left", padx=(6, 0))
        self.ts_switch = ctk.CTkSwitch(
            ts_box,
            text="",
            variable=self.timestamp_var,
            progress_color=C_TEAL,
            button_color=C_STAR,
            button_hover_color=C_TEAL_HOVER,
            fg_color=C_BORDER,
            command=self._persist_settings,
        )
        self.ts_switch.pack(anchor="w")

    def _build_menubar(self) -> None:
        menubar = tk.Menu(self)

        app_menu = tk.Menu(menubar, tearoff=0)
        app_menu.add_command(label=t("video_new"), command=self._refresh_session)
        app_menu.add_separator()
        app_menu.add_command(label=t("menu_settings_folder"), command=self._open_settings_folder)
        app_menu.add_separator()
        app_menu.add_command(label=t("menu_exit"), command=self._on_close)
        menubar.add_cascade(label=t("menu_app"), menu=app_menu)

        self._lang_var = tk.StringVar(value=get_lang())
        lang_menu = tk.Menu(menubar, tearoff=0)
        lang_menu.add_radiobutton(
            label=t("menu_lang_id"),
            variable=self._lang_var,
            value=LANG_ID,
            command=lambda: self._change_language(LANG_ID),
        )
        lang_menu.add_radiobutton(
            label=t("menu_lang_en"),
            variable=self._lang_var,
            value=LANG_EN,
            command=lambda: self._change_language(LANG_EN),
        )
        menubar.add_cascade(label=t("menu_language"), menu=lang_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label=t("menu_howto"), command=self._show_howto)
        help_menu.add_separator()
        help_menu.add_command(label=t("menu_about"), command=self._show_about)
        help_menu.add_command(label=t("menu_updates"), command=self._check_updates)
        help_menu.add_separator()
        help_menu.add_command(label=t("menu_github"), command=lambda: webbrowser.open(GITHUB_URL))
        help_menu.add_command(
            label=t("menu_releases"),
            command=lambda: webbrowser.open(GITHUB_RELEASES_PAGE),
        )
        help_menu.add_command(label=t("menu_license"), command=self._show_license)
        menubar.add_cascade(label=t("menu_help"), menu=help_menu)

        self._menubar = menubar
        try:
            self.configure(menu=menubar)
        except tk.TclError:
            # Fallback: some CTk builds reject menu= — keep a header button instead
            self._menubar_fallback = menubar

    def _change_language(self, lang: str) -> None:
        if get_lang() == lang:
            return
        set_lang(lang)
        self._persist_settings()
        self._apply_language()
        self.status_label.configure(text=t("lang_changed"))

    def _apply_language(self) -> None:
        self.title(f"{t('app_title')}  ·  v{APP_VERSION}")
        self.title_label.configure(text=t("app_title"))
        self.howto_btn.configure(text=t("menu_howto"))
        self.refresh_btn.configure(text=t("video_new"))
        self.browse_btn.configure(text=t("browse"))
        self.settings_btn.configure(text=t("settings_btn"))
        self.video_entry.configure(placeholder_text=t("drop_placeholder"))
        if hasattr(self, "landing_title"):
            self.landing_title_brand.configure(text=t("app_title"))
            self.landing_title.configure(text=t("landing_title"))
            self.landing_sub.configure(text=t("landing_sub"))
            self.landing_browse_btn.configure(text=t("browse"))
            self.landing_settings_btn.configure(text=t("settings_btn"))
            self.landing_settings_btn2.configure(text=t("settings_btn"))
            self.landing_change_btn.configure(text=t("browse_change"))
            self.landing_cancel_upload_btn.configure(text=t("cancel_upload"))
            self.landing_ready_title.configure(text=t("landing_ready"))
            self.landing_howto_btn.configure(text=t("menu_howto"))
            self.preset_label.configure(text=t("preset_label"))
            self._sync_quality_segment()
            if not self._busy:
                self.landing_run_btn.configure(text=t("find_sharp"))
            self.process_title.configure(text=t("processing_title"))
            self.process_hint.configure(text=t("processing_hint"))
            self.cancel_btn.configure(text=t("cancel_process"))
        if hasattr(self, "tip_bar"):
            self.tip_bar.configure(text="")
        if hasattr(self, "fmt_title"):
            self.fmt_title.configure(text=t("save_format"))
            self.crop_title.configure(text=t("crop_aspect"))
            self.resize_title.configure(text=t("resize_export"))
            self.ts_title.configure(text=t("timestamp_overlay"))
        if hasattr(self, "_settings_title_lbl"):
            self._settings_title_lbl.configure(text=t("settings_panel_title"))
            self._settings_done_btn.configure(text=t("settings_done"))
            try:
                self._settings_win.title(t("settings_panel_title"))  # type: ignore[union-attr]
            except Exception:
                pass
        self.video_pane.apply_language()
        for title_lbl, title_key, _hint_key in self._setting_labels:
            title_lbl.configure(text=t(title_key))
        for title_lbl, title_key, _hint_key in self._switch_labels:
            title_lbl.configure(text=t(title_key))
        if not self._busy:
            self.run_btn.configure(text=t("find_sharp"))
        else:
            self.run_btn.configure(text=t("scanning"))
        self.save_btn.configure(text=t("save_selected"))
        self.save_all_btn.configure(text=t("save_all"))
        self.collage_btn.configure(text=t("collage"))
        self.select_all_btn.configure(text=t("select_all"))
        self.clear_sel_btn.configure(text=t("clear_sel"))
        self.preview_heading.configure(text=f"  {t('filmstrip')}")
        self.sort_label.configure(text=t("sort_by"))
        sort_map = {"time": t("sort_time"), "score": t("sort_score"), "faces": t("sort_faces")}
        self.sort_menu.configure(values=list(sort_map.values()))
        self.sort_menu.set(sort_map.get(self.sort_var.get(), t("sort_time")))
        self.hide_label.configure(text=t("hide_label"))
        self.hide_dark_chk.configure(text=t("hide_dark"))
        self.hide_blur_chk.configure(text=t("hide_blur"))
        self._update_sel_label()
        if not self.video_path and not self._busy and not self._result_paths:
            self.status_label.configure(text="")
        self._build_menubar()

    def _show_howto(self) -> None:
        top = ctk.CTkToplevel(self)
        top.title(t("howto_title"))
        top.geometry("560x640")
        top.minsize(460, 520)
        top.configure(fg_color=C_BG)
        top.transient(self)
        _apply_window_icon(top)
        top.grid_columnconfigure(0, weight=1)
        top.grid_rowconfigure(1, weight=1)

        head = ctk.CTkLabel(
            top, text=t("howto_title"), font=self._f_h2, text_color=C_TEAL_DEEP, anchor="w"
        )
        head.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 8))

        scroll = ctk.CTkScrollableFrame(
            top,
            fg_color="transparent",
            scrollbar_button_color=C_BORDER,
            scrollbar_button_hover_color=C_TEAL,
        )
        scroll.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
        scroll.grid_columnconfigure(0, weight=1)

        steps = [
            ("upload", "howto_step1_title", "howto_step1_body", "browse"),
            ("settings-2", "howto_step2_title", "howto_step2_body", "settings_btn"),
            ("scan-search", "howto_step3_title", "howto_step3_body", "find_sharp"),
            ("images", "howto_step4_title", "howto_step4_body", "filmstrip"),
            ("folder-open", "howto_step5_title", "howto_step5_body", "save_all"),
        ]
        # Keep icon refs on the window so CTkImage is not GC'd
        top._howto_icons = []  # type: ignore[attr-defined]
        for i, (icon_name, title_key, body_key, chip_key) in enumerate(steps):
            card = ctk.CTkFrame(
                scroll, fg_color=C_PANEL, corner_radius=14, border_width=1, border_color=C_BORDER
            )
            card.grid(row=i, column=0, sticky="ew", padx=6, pady=5)
            card.grid_columnconfigure(1, weight=1)
            ico = self._keep(_icon(icon_name, "teal", (22, 22)))
            if ico is not None:
                top._howto_icons.append(ico)  # type: ignore[attr-defined]
                ctk.CTkLabel(card, image=ico, text="").grid(
                    row=0, column=0, rowspan=2, padx=(14, 10), pady=14, sticky="n"
                )
            else:
                ctk.CTkLabel(
                    card, text=str(i + 1), font=self._f_h2, text_color=C_TEAL_DEEP, width=28
                ).grid(row=0, column=0, rowspan=2, padx=(14, 10), pady=14, sticky="n")
            ctk.CTkLabel(
                card, text=t(title_key), font=self._f_h2, text_color=C_TEXT, anchor="w"
            ).grid(row=0, column=1, sticky="ew", padx=(0, 14), pady=(14, 2))
            chip = ctk.CTkFrame(card, fg_color=C_TEAL_SOFT, corner_radius=999)
            chip.grid(row=0, column=2, padx=(0, 14), pady=(14, 2), sticky="e")
            ctk.CTkLabel(
                chip, text=t(chip_key), font=self._f_small, text_color=C_TEAL_DEEP
            ).pack(padx=10, pady=4)
            ctk.CTkLabel(
                card,
                text=t(body_key),
                font=self._f_body,
                text_color=C_MUTED,
                anchor="w",
                justify="left",
                wraplength=360,
            ).grid(row=1, column=1, columnspan=2, sticky="ew", padx=(0, 14), pady=(0, 14))

        tip = ctk.CTkFrame(
            scroll, fg_color=C_TEAL_SOFT, corner_radius=14, border_width=0
        )
        tip.grid(row=len(steps), column=0, sticky="ew", padx=6, pady=(10, 8))
        ctk.CTkLabel(
            tip, text=t("howto_tip_title"), font=self._f_h2, text_color=C_TEAL_DEEP, anchor="w"
        ).pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(
            tip,
            text=t("howto_tip_body"),
            font=self._f_body,
            text_color=C_TEAL_DEEP,
            anchor="w",
            justify="left",
            wraplength=460,
        ).pack(fill="x", padx=14, pady=(0, 12))

        ctk.CTkButton(
            top,
            text=t("howto_ok"),
            width=100,
            height=32,
            fg_color=C_TEAL,
            hover_color=C_TEAL_HOVER,
            text_color=C_STAR,
            corner_radius=999,
            command=top.destroy,
        ).grid(row=2, column=0, pady=(4, 16))
        top.after(40, top.lift)

    def _show_about(self) -> None:
        messagebox.showinfo(
            t("about_title", title=APP_TITLE),
            t(
                "about_body",
                title=APP_TITLE,
                version=APP_VERSION,
                url=GITHUB_URL,
            ),
            parent=self,
        )

    def _set_tips_visible(self, visible: bool) -> None:
        # Idle tip text removed — keep helper for call sites / compact flag only
        try:
            if hasattr(self, "tip_bar"):
                self.tip_bar.configure(text="")
        except Exception:
            pass
        self._controls_compact = not visible

    def _sync_controls_height(self) -> None:
        """No-op — Layout C keeps video hero; settings live in a panel."""
        self._controls_height_job = None

    def _show_license(self) -> None:
        for base in (
            Path(__file__).resolve().parent,
            ASSETS.parent,
            Path(getattr(sys, "_MEIPASS", ".")),
            Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else None,
        ):
            if base is None:
                continue
            path = base / "LICENSE"
            if path.is_file():
                try:
                    text = path.read_text(encoding="utf-8")
                except OSError:
                    break
                top = ctk.CTkToplevel(self)
                top.title(t("license_title"))
                top.geometry("560x420")
                top.transient(self)
                _apply_window_icon(top)
                box = ctk.CTkTextbox(top, wrap="word", font=self._f_small)
                box.pack(fill="both", expand=True, padx=12, pady=12)
                box.insert("1.0", text)
                box.configure(state="disabled")
                top.after(40, top.lift)
                return
        webbrowser.open(f"{GITHUB_URL}/blob/main/LICENSE")

    def _open_settings_folder(self) -> None:
        try:
            SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
            _open_path(SETTINGS_DIR)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(APP_TITLE, str(exc), parent=self)

    def _check_updates(self) -> None:
        self.status_label.configure(text=t("checking_updates"))
        threading.Thread(target=self._check_updates_worker, daemon=True).start()

    def _check_updates_worker(self) -> None:
        try:
            req = urllib.request.Request(
                GITHUB_RELEASES_API,
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": f"Darklyra/{APP_VERSION}",
                },
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            tag = str(data.get("tag_name") or "").lstrip("v")
            html_url = str(data.get("html_url") or GITHUB_RELEASES_PAGE)
            self.after(0, self._check_updates_done, tag, html_url, None)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                self.after(
                    0,
                    self._check_updates_done,
                    None,
                    GITHUB_RELEASES_PAGE,
                    "NO_RELEASE",
                )
            else:
                self.after(0, self._check_updates_done, None, GITHUB_RELEASES_PAGE, str(exc))
        except Exception as exc:  # noqa: BLE001
            self.after(0, self._check_updates_done, None, GITHUB_RELEASES_PAGE, str(exc))

    def _check_updates_done(
        self, remote_version: str | None, url: str, error: str | None
    ) -> None:
        if error and remote_version is None:
            self.status_label.configure(text=t("updates_done"))
            if error == "NO_RELEASE":
                messagebox.showinfo(
                    APP_TITLE,
                    t("update_none_ver", msg=t("update_none"), version=APP_VERSION),
                    parent=self,
                )
            else:
                messagebox.showwarning(
                    APP_TITLE,
                    t("update_fail", error=error),
                    parent=self,
                )
                if messagebox.askyesno(APP_TITLE, t("open_releases_q"), parent=self):
                    webbrowser.open(url)
            return

        local = APP_VERSION
        remote = remote_version or ""
        self.status_label.configure(text=t("updates_done"))
        if remote and self._version_tuple(remote) > self._version_tuple(local):
            if messagebox.askyesno(
                APP_TITLE,
                t("update_available", local=local, remote=remote),
                parent=self,
            ):
                webbrowser.open(url)
        else:
            remote_bit = t("up_to_date_remote", remote=remote) if remote else ""
            messagebox.showinfo(
                APP_TITLE,
                t("up_to_date", local=local, remote=remote_bit),
                parent=self,
            )

    @staticmethod
    def _version_tuple(v: str) -> tuple[int, ...]:
        parts: list[int] = []
        for bit in v.replace("-", ".").split("."):
            num = "".join(ch for ch in bit if ch.isdigit())
            parts.append(int(num) if num else 0)
        return tuple(parts) if parts else (0,)

    def _help_mark(self, parent: ctk.CTkFrame, hint_key: str) -> ctk.CTkLabel:
        mark = ctk.CTkLabel(
            parent,
            text="?",
            width=20,
            height=20,
            corner_radius=10,
            fg_color=C_PANEL_2,
            text_color=C_MUTED,
            font=self._f_small,
            cursor="question_arrow",
        )
        self._hover_tips.append(HoverTooltip(mark, lambda k=hint_key: t(k)))
        return mark

    def _setting(
        self,
        parent: ctk.CTkFrame,
        col: int,
        title_key: str,
        hint_key: str,
        variable: tk.Variable,
    ) -> None:
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.grid(row=0, column=col, padx=14, pady=14, sticky="nsew")
        title_row = ctk.CTkFrame(box, fg_color="transparent")
        title_row.pack(anchor="w", fill="x", pady=(0, 8))
        title_lbl = ctk.CTkLabel(title_row, text=t(title_key), font=self._f_h2, text_color=C_TEXT)
        title_lbl.pack(side="left")
        self._help_mark(title_row, hint_key).pack(side="left", padx=(6, 0))
        ctk.CTkEntry(
            box,
            textvariable=variable,
            height=36,
            font=self._f_body,
            fg_color=C_PANEL_2,
            border_color=C_BORDER,
            text_color=C_TEXT,
        ).pack(anchor="w", fill="x")
        self._setting_labels.append((title_lbl, title_key, hint_key))
        vid = id(variable)
        if not hasattr(self, "_traced_vars"):
            self._traced_vars = set()
        if vid not in self._traced_vars:
            self._traced_vars.add(vid)
            variable.trace_add("write", lambda *_: self._persist_settings())

    def _switch_card(
        self,
        parent: ctk.CTkFrame,
        col: int,
        icon_name: str,
        title_key: str,
        hint_key: str,
        variable: tk.BooleanVar,
    ) -> None:
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.grid(row=0, column=col, padx=14, pady=12, sticky="nsew")
        top = ctk.CTkFrame(box, fg_color="transparent")
        top.pack(fill="x")
        ico = self._keep(_icon(icon_name, "teal", (18, 18)))
        if ico:
            ctk.CTkLabel(top, image=ico, text="").pack(side="left", padx=(0, 8))
        title_lbl = ctk.CTkLabel(top, text=t(title_key), font=self._f_h2, text_color=C_TEXT)
        title_lbl.pack(side="left")
        self._help_mark(top, hint_key).pack(side="left", padx=(6, 0))
        ctk.CTkSwitch(
            box,
            text="",
            variable=variable,
            progress_color=C_TEAL,
            button_color=C_STAR,
            button_hover_color=C_TEAL_HOVER,
            fg_color=C_BORDER,
            command=self._persist_settings,
        ).pack(anchor="w", pady=(8, 2))
        self._switch_labels.append((title_lbl, title_key, hint_key))

    # -------------------------------------------------------------- settings
    def _on_format(self, value: str) -> None:
        self.format_var.set(value)
        self._persist_settings()

    def _on_crop(self, value: str) -> None:
        self.crop_var.set(value)
        self._persist_settings()

    def _on_resize_preset(self, value: str) -> None:
        self.resize_var.set(value)
        self._persist_settings()

    def _on_sort_menu(self, value: str) -> None:
        mapping = {
            t("sort_score"): "score",
            t("sort_time"): "time",
            t("sort_faces"): "faces",
            "Skor": "score",
            "Score": "score",
            "Waktu": "time",
            "Time": "time",
            "Wajah": "faces",
            "Faces": "faces",
        }
        self.sort_var.set(mapping.get(value, "time"))
        self._refilter_preview()

    def _apply_saved_settings(self) -> None:
        s = self._saved
        if not s:
            return
        try:
            if "top" in s:
                self.top_var.set(int(s["top"]))
            if "every" in s:
                self.every_var.set(int(s["every"]))
            if "min_gap" in s:
                self.gap_var.set(float(s["min_gap"]))
            fmt = str(s.get("format") or "")
            if not fmt:
                fmt = "JPG" if s.get("jpg") else "PNG"
            if fmt in {"PNG", "JPG", "WEBP"}:
                self.format_var.set(fmt)
                self.fmt_segment.set(fmt)
            if s.get("crop") in ASPECT_PRESETS:
                self.crop_var.set(str(s["crop"]))
                self.crop_segment.set(str(s["crop"]))
            if s.get("resize") in RESIZE_PRESETS:
                self.resize_var.set(str(s["resize"]))
                self.resize_segment.set(str(s["resize"]))
            if "timestamp" in s:
                self.timestamp_var.set(bool(s["timestamp"]))
            if "prefer_faces" in s:
                self.prefer_faces_var.set(bool(s["prefer_faces"]))
            if "exclude_dark" in s:
                self.exclude_dark_var.set(bool(s["exclude_dark"]))
            if "exclude_blur" in s:
                self.exclude_blur_var.set(bool(s["exclude_blur"]))
            q = str(s.get("quality") or "balanced")
            if q in QUALITY_PRESETS:
                self.quality_var.set(q)
            if "save_dir" in s and s["save_dir"]:
                p = Path(s["save_dir"])
                if p.is_dir():
                    self.save_dir = p
        except (TypeError, ValueError, tk.TclError):
            pass
        self._sync_quality_segment()

    def _persist_settings(self) -> None:
        try:
            data = {
                "top": int(self.top_var.get()),
                "every": int(self.every_var.get()),
                "min_gap": float(self.gap_var.get()),
                "quality": self.quality_var.get(),
                "format": self.format_var.get(),
                "jpg": self.format_var.get() == "JPG",
                "crop": self.crop_var.get(),
                "resize": self.resize_var.get(),
                "timestamp": bool(self.timestamp_var.get()),
                "prefer_faces": bool(self.prefer_faces_var.get()),
                "exclude_dark": bool(self.exclude_dark_var.get()),
                "exclude_blur": bool(self.exclude_blur_var.get()),
                "save_dir": str(self.save_dir) if self.save_dir else "",
                "lang": get_lang(),
            }
        except (tk.TclError, ValueError, TypeError):
            return
        _save_settings(data)

    def _quality_label_map(self) -> dict[str, str]:
        return {
            "fast": t("preset_fast"),
            "balanced": t("preset_balanced"),
            "thorough": t("preset_thorough"),
        }

    def _sync_quality_segment(self) -> None:
        labels = self._quality_label_map()
        try:
            self.quality_segment.configure(values=list(labels.values()))
            self.quality_segment.set(labels.get(self.quality_var.get(), labels["balanced"]))
        except Exception:
            pass

    def _on_quality_segment(self, value: str) -> None:
        reverse = {v: k for k, v in self._quality_label_map().items()}
        key = reverse.get(value, "balanced")
        self._apply_quality_preset(key)

    def _apply_quality_preset(self, key: str, *, persist: bool = True) -> None:
        preset = QUALITY_PRESETS.get(key) or QUALITY_PRESETS["balanced"]
        self.quality_var.set(key if key in QUALITY_PRESETS else "balanced")
        self.every_var.set(int(preset["every"]))
        self.top_var.set(int(preset["top"]))
        self.gap_var.set(float(preset["min_gap"]))
        self._sync_quality_segment()
        if persist:
            self._persist_settings()

    def _cleanup_temps(self) -> None:
        for d in list(self._temp_dirs):
            shutil.rmtree(d, ignore_errors=True)
        self._temp_dirs.clear()

    def _on_close(self) -> None:
        self._cancel_event.set()
        self._persist_settings()
        try:
            self.video_pane.close_fullscreen()
            self.video_pane.clear()
        except Exception:
            pass
        try:
            if self._settings_win is not None and self._settings_win.winfo_exists():
                self._settings_win.destroy()
        except Exception:
            pass
        self._cleanup_temps()
        self.destroy()

    def _ensure_temp(self) -> Path:
        if self._temp_dir is None:
            temp_dir = Path(tempfile.mkdtemp(prefix="darklyra_"))
            self._temp_dirs.append(temp_dir)
            self._temp_dir = temp_dir
        self.video_pane.set_temp_dir(self._temp_dir)
        return self._temp_dir

    def _refresh_session(self) -> None:
        if self._busy:
            messagebox.showinfo(APP_TITLE, t("wait_busy"))
            return
        self.video_path = None
        self._video_loaded = False
        self.video_entry.configure(state="normal")
        self.video_entry.delete(0, "end")
        self.video_entry.configure(state="readonly")
        self._clear_preview()
        try:
            self.video_pane.clear()
        except Exception:
            pass
        self._cleanup_temps()
        self._temp_dir = None
        self.video_pane.set_temp_dir(None)
        self._progress_target = 0.0
        self._progress_display = 0.0
        self.progress.set(0)
        self.process_bar.set(0)
        self.drop_zone.configure(border_color=C_BORDER)
        self.status_label.configure(text="")
        self._set_tips_visible(True)
        self._set_landing_empty_ui()
        self._show_landing()

    # -------------------------------------------------------------- resize
    def _apply_preview_columns(self, cols: int) -> None:
        self._preview_cols = max(PREVIEW_COLS_MIN, cols)

    def _on_resize(self, event: tk.Event) -> None:
        if event.widget is not self:
            return
        # Filmstrip is horizontal — no column reflow needed

    def _reflow_preview(self) -> None:
        self._resize_job = None

    def _pulse_border(self, step: int) -> None:
        if self.video_path or self._busy or self._ui_mode != "landing":
            try:
                self.drop_zone.configure(border_color=C_BORDER)
                self.landing_drop.configure(border_color=C_BORDER)
            except Exception:
                pass
            return
        color = C_TEAL if step % 2 == 0 else C_BORDER
        try:
            self.landing_drop.configure(border_color=color)
        except Exception:
            pass
        self.after(900, lambda: self._pulse_border(step + 1))

    def _tick_progress(self) -> None:
        # Idle: tick slowly. Busy: smooth bar without hammering the UI thread.
        busy = self._busy or abs(self._progress_target - self._progress_display) > 0.002
        d = self._progress_target - self._progress_display
        if abs(d) < 0.002:
            self._progress_display = self._progress_target
        else:
            self._progress_display += d * 0.22
        val = max(0.0, min(1.0, self._progress_display))
        try:
            self.progress.set(val)
            if self._busy:
                self.process_bar.set(val)
                self.process_pct.configure(text=t("processing_pct", pct=int(val * 100)))
        except Exception:
            pass
        self.after(33 if busy else 120, self._tick_progress)

    # ---------------------------------------------------------- drag & drop
    def _enable_drag_drop(self) -> None:
        self.after(250, self._install_drag_drop)

    def _install_drag_drop(self) -> None:
        if safe_hook_dropfiles is None:
            return
        try:
            safe_hook_dropfiles(self, self._handle_dropped_files)
        except Exception:
            pass

    def _handle_dropped_files(self, files: list) -> None:
        try:
            if self._busy:
                messagebox.showinfo(APP_TITLE, t("wait_busy"))
                return
            paths: list[Path] = []
            for item in files:
                text = os.fsdecode(item) if isinstance(item, bytes) else str(item)
                text = text.strip().strip("{}")
                if text:
                    paths.append(Path(text))
            videos = [p for p in paths if p.suffix.lower() in VIDEO_EXTS and p.is_file()]
            if not videos:
                messagebox.showwarning(APP_TITLE, t("not_video"))
                return
            self._set_video(videos[0])
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(APP_TITLE, t("dnd_fail", error=exc))

    def _set_video(self, path: Path) -> None:
        resolved = path.resolve()
        # Same file already ready on landing — ignore duplicate drop (avoids Tk image churn)
        if (
            self.video_path is not None
            and self.video_path == resolved
            and self._ui_mode == "landing"
            and not self._result_paths
            and not self._busy
        ):
            self.status_label.configure(text=t("status_ready_named", name=resolved.name))
            return

        # New source always returns to landing so the page feels "refreshed"
        coming_from_workspace = self._ui_mode == "workspace" or bool(self._result_paths)
        if coming_from_workspace:
            if self._click_job is not None:
                try:
                    self.after_cancel(self._click_job)
                except Exception:
                    pass
                self._click_job = None
                self._click_path = None
            self._clear_preview()
            try:
                self.video_pane.clear()
            except Exception:
                pass
            self._video_loaded = False

        self.video_path = resolved
        self._video_loaded = False
        self.video_entry.configure(state="normal")
        self.video_entry.delete(0, "end")
        self.video_entry.insert(0, str(self.video_path))
        self.video_entry.configure(state="readonly")
        self.drop_zone.configure(border_color=C_TEAL)
        self.status_label.configure(text=t("status_ready_named", name=self.video_path.name))
        self._progress_target = 0.0
        self._ensure_temp()
        self._set_tips_visible(False)

        thumb, dur = self._grab_landing_thumb(self.video_path)
        meta = t("landing_meta", dur=dur) if dur else ""
        self._set_landing_ready_ui(self.video_path.name, meta, thumb)
        self._show_landing()

    def _load_video_into_pane(self) -> None:
        if not self.video_path or not self.video_path.is_file():
            return
        # Reuse fps/duration from landing thumb or extract result when possible
        need_probe = self._meta_path != self.video_path.resolve() or self._last_duration <= 0
        if need_probe:
            try:
                import cv2

                cap = cv2.VideoCapture(str(self.video_path))
                if cap.isOpened():
                    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
                    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                    self._last_fps = fps
                    self._last_duration = (total / fps) if total and fps else 0.0
                    self._meta_path = self.video_path.resolve()
                cap.release()
            except Exception:
                pass
        self.video_pane.load(
            self.video_path, fps=self._last_fps, duration=self._last_duration
        )
        self._video_loaded = True

    def _browse_video(self) -> None:
        path = filedialog.askopenfilename(
            title=t("pick_video"),
            filetypes=[
                (t("filetype_video"), "*.mp4 *.mov *.mkv *.avi *.webm *.m4v *.wmv *.flv"),
                (t("filetype_all"), "*.*"),
            ],
        )
        if path:
            self._set_video(Path(path))

    # -------------------------------------------------------------- extract
    def _start_extract(self) -> None:
        if self._busy:
            return
        if not self.video_path or not self.video_path.is_file():
            messagebox.showwarning(APP_TITLE, t("need_video"))
            return
        try:
            top = int(self.top_var.get())
            every = int(self.every_var.get())
            min_gap = float(self.gap_var.get())
        except (tk.TclError, ValueError, TypeError):
            messagebox.showerror(APP_TITLE, t("bad_number"))
            return
        if top < 1 or every < 1 or min_gap < 0:
            messagebox.showerror(APP_TITLE, t("bad_settings"))
            return

        self._persist_settings()
        self._busy = True
        self._cancel_event.clear()
        # Free decoder during process — biggest lag source after/during extract
        try:
            self.video_pane.clear()
        except Exception:
            pass
        self._video_loaded = False
        self.video_pane.set_busy(True)
        self.run_btn.configure(state="disabled", text=t("scanning"))
        self.landing_run_btn.configure(state="disabled", text=t("scanning"))
        self.cancel_btn.configure(state="normal", text=t("cancel_process"))
        for btn in (
            self.save_btn,
            self.save_all_btn,
            self.collage_btn,
            self.select_all_btn,
            self.clear_sel_btn,
        ):
            btn.configure(state="disabled")
        self._progress_target = 0.0
        self._progress_display = 0.0
        self.status_label.configure(text=t("scanning_status"))
        self._clear_preview()
        self._show_process_overlay()

        # Fresh temp for this scan — nothing written next to the video
        temp_dir = Path(tempfile.mkdtemp(prefix="darklyra_"))
        self._temp_dirs.append(temp_dir)
        self._temp_dir = temp_dir
        self.video_pane.set_temp_dir(temp_dir)

        kwargs = dict(
            video=self.video_path,
            output=temp_dir,
            top=top,
            every=every,
            min_gap=min_gap,
            jpg=True,  # temp previews stay JPG; final format chosen on save
            prefer_faces=bool(self.prefer_faces_var.get()),
            exclude_dark=bool(self.exclude_dark_var.get()),
            exclude_blur=bool(self.exclude_blur_var.get()),
            cancel_check=self._cancel_event.is_set,
        )
        threading.Thread(target=self._worker, kwargs=kwargs, daemon=True).start()

    def _cancel_extract(self) -> None:
        if not self._busy:
            return
        self._cancel_event.set()
        try:
            self.cancel_btn.configure(state="disabled", text=t("scanning"))
            self.process_status.configure(text=t("cancelled"))
        except Exception:
            pass

    def _worker(self, **kwargs) -> None:
        try:

            def on_progress(phase: str, current: int, total: int, message: str) -> None:
                total = max(total, 1)
                if phase == "scan":
                    frac = 0.88 * min(current / total, 1.0)
                elif phase == "export":
                    frac = 0.88 + 0.12 * min(current / total, 1.0)
                else:
                    frac = 1.0
                self._pending_frac = frac
                self._pending_msg = message or t("scanning_status")
                self.after(0, self._request_progress_flush)

            result = run_extract(progress=on_progress, **kwargs)
            self.after(0, self._on_success, result)
        except ExtractCancelled:
            self.after(0, self._on_cancelled)
        except Exception as exc:  # noqa: BLE001
            self.after(0, self._on_error, str(exc))

    def _request_progress_flush(self) -> None:
        if self._progress_flush_job is not None:
            return
        self._progress_flush_job = self.after(80, self._flush_progress)

    def _flush_progress(self) -> None:
        self._progress_flush_job = None
        self._progress_target = max(0.0, min(1.0, self._pending_frac))
        msg = self._pending_msg or t("scanning_status")
        try:
            self.status_label.configure(text=msg)
            self.process_status.configure(text=msg)
        except Exception:
            pass

    def _on_success(self, result: ExtractResult) -> None:
        self._busy = False
        self._cancel_event.clear()
        self._progress_flush_job = None
        self.video_pane.set_busy(False)
        self.run_btn.configure(state="normal", text=t("find_sharp"))
        self.landing_run_btn.configure(state="normal", text=t("find_sharp"))
        self.cancel_btn.configure(state="normal", text=t("cancel_process"))
        self._progress_target = 1.0
        self._last_fps = result.fps or 30.0
        self._last_duration = result.duration_sec or 0.0
        if self.video_path is not None:
            self._meta_path = self.video_path.resolve()
        extra = t("filter_extra", n=result.filtered_out) if result.filtered_out else ""
        self.status_label.configure(
            text=t("preview_ready", n=len(result.saved_paths), extra=extra)
        )
        winners = list(result.winners)
        # Pair by time order (export now writes chronologically)
        items: list[tuple[Path, ScoredFrame | None]] = []
        for i, path in enumerate(result.saved_paths):
            meta = winners[i] if i < len(winners) else None
            items.append((path, meta))
        self._all_items = items
        self._set_tips_visible(False)
        self._hide_process_overlay()
        self._show_workspace()
        self._refilter_preview(animate=False)
        self.after(30, self._finish_success_ui, winners)

    def _finish_success_ui(self, winners: list) -> None:
        self._load_video_into_pane()
        if winners:
            try:
                self.video_pane.seek_time(winners[0].time_sec)
            except Exception:
                pass

    def _on_error(self, message: str) -> None:
        self._busy = False
        self._cancel_event.clear()
        self._progress_flush_job = None
        self.video_pane.set_busy(False)
        self.run_btn.configure(state="normal", text=t("find_sharp"))
        self.landing_run_btn.configure(
            state="normal" if self.video_path else "disabled", text=t("find_sharp")
        )
        self.cancel_btn.configure(state="normal", text=t("cancel_process"))
        self._progress_target = 0.0
        self.status_label.configure(text=t("failed"))
        self._hide_process_overlay()
        if self._ui_mode != "workspace":
            self._show_landing()
        messagebox.showerror(APP_TITLE, message)

    def _on_cancelled(self) -> None:
        self._busy = False
        self._cancel_event.clear()
        self._progress_flush_job = None
        self.video_pane.set_busy(False)
        self.run_btn.configure(state="normal", text=t("find_sharp"))
        self.landing_run_btn.configure(
            state="normal" if self.video_path else "disabled", text=t("find_sharp")
        )
        self.cancel_btn.configure(state="normal", text=t("cancel_process"))
        self._progress_target = 0.0
        self._progress_display = 0.0
        self.progress.set(0)
        self.process_bar.set(0)
        self.status_label.configure(text=t("cancelled"))
        self._clear_preview()
        # Drop partial temp from cancelled run
        if self._temp_dir is not None:
            try:
                shutil.rmtree(self._temp_dir, ignore_errors=True)
            except Exception:
                pass
            if self._temp_dir in self._temp_dirs:
                self._temp_dirs.remove(self._temp_dir)
            self._temp_dir = None
            self.video_pane.set_temp_dir(None)
        self._hide_process_overlay()
        if self._result_paths:
            self._show_workspace()
        else:
            self._show_landing()
            if self.video_path:
                self._ensure_temp()

    def _selected_sorted(self) -> list[Path]:
        def _key(p: Path) -> float:
            meta = self._result_meta.get(p)
            return meta.time_sec if meta else 0.0

        return sorted(self._selected, key=_key)

    def _export_options(self) -> dict:
        return {
            "crop_key": self.crop_var.get(),
            "resize_key": self.resize_var.get(),
        }

    def _paths_for_export(self, paths: list[Path]) -> list[Path]:
        def _key(p: Path) -> float:
            meta = self._result_meta.get(p)
            return meta.time_sec if meta else 0.0

        return sorted([p for p in paths if p.is_file()], key=_key)

    def _save_selected(self) -> None:
        if not self._selected:
            messagebox.showinfo(APP_TITLE, t("pick_one"))
            return
        self._export_paths(self._paths_for_export(list(self._selected)))

    def _save_all(self) -> None:
        if not self._result_paths:
            messagebox.showinfo(APP_TITLE, t("pick_one"))
            return
        self._export_paths(self._paths_for_export(list(self._result_paths)))

    def _export_paths(self, paths: list[Path]) -> None:
        if not paths:
            messagebox.showinfo(APP_TITLE, t("pick_one"))
            return
        initial = str(self.save_dir) if self.save_dir and self.save_dir.is_dir() else str(Path.home())
        dest = filedialog.askdirectory(title=t("save_dir_title"), initialdir=initial)
        if not dest:
            return
        dest_path = Path(dest)
        self.save_dir = dest_path
        self._persist_settings()

        fmt = self.format_var.get().lower()
        ext = {".jpg": ".jpg", "jpg": ".jpg", "jpeg": ".jpg", "webp": ".webp", "png": ".png"}.get(
            fmt, ".png"
        )
        opts = self._export_options()
        burn_ts = bool(self.timestamp_var.get())
        saved = 0
        for src in paths:
            meta = self._result_meta.get(src)
            ts = human_timecode(meta.time_sec) if meta and burn_ts else None
            try:
                im = process_image(src, timestamp=ts, **opts)
            except Exception as exc:  # noqa: BLE001
                messagebox.showerror(APP_TITLE, str(exc))
                return
            target = dest_path / f"{src.stem}{ext}"
            n = 2
            while target.exists():
                target = dest_path / f"{src.stem}_{n}{ext}"
                n += 1
            save_image(im, target.with_suffix(""), fmt=fmt)
            saved += 1

        messagebox.showinfo(APP_TITLE, t("saved_n", n=saved, path=dest_path))
        self.status_label.configure(text=t("saved_status", n=saved, path=dest_path))
        if messagebox.askyesno(APP_TITLE, t("open_folder_q")):
            _open_path(dest_path)

    def _make_collage(self) -> None:
        if not self._selected:
            messagebox.showinfo(APP_TITLE, t("pick_one"))
            return
        initial = str(self.save_dir) if self.save_dir else str(Path.home())
        out = filedialog.asksaveasfilename(
            title=t("collage_title"),
            initialdir=initial,
            initialfile="contact_sheet.jpg",
            defaultextension=".jpg",
            filetypes=[("JPEG", "*.jpg"), ("PNG", "*.png"), ("WebP", "*.webp")],
        )
        if not out:
            return
        paths = self._selected_sorted()
        labels = []
        for p in paths:
            meta = self._result_meta.get(p)
            labels.append(human_timecode(meta.time_sec) if meta else p.stem)
        try:
            # Apply export transforms into temp tiles first for consistent look
            opts = self._export_options()
            burn_ts = bool(self.timestamp_var.get())
            tile_dir = Path(tempfile.mkdtemp(prefix="darklyra_sheet_"))
            self._temp_dirs.append(tile_dir)
            tiles: list[Path] = []
            for i, src in enumerate(paths):
                meta = self._result_meta.get(src)
                ts = human_timecode(meta.time_sec) if meta and burn_ts else None
                im = process_image(src, timestamp=ts, **opts)
                tile = save_image(im, tile_dir / f"tile_{i:02d}", fmt="jpg")
                tiles.append(tile)
            path = make_collage(tiles, Path(out), labels=labels)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(APP_TITLE, str(exc))
            return
        self.status_label.configure(text=t("collage_status", path=path))
        if messagebox.askyesno(APP_TITLE, t("open_collage_q")):
            _open_path(path)

    def _select_all(self) -> None:
        self._selected = set(self._result_paths)
        self._refresh_card_styles()
        self._update_sel_label()

    def _clear_selection(self) -> None:
        self._selected.clear()
        self._refresh_card_styles()
        self._update_sel_label()

    def _update_sel_label(self) -> None:
        n = len(self._selected)
        total = len(self._result_paths)
        if total == 0:
            self.sel_count_label.configure(text="")
        else:
            self.sel_count_label.configure(text=t("selected_count", n=n, total=total))
        self.select_all_btn.configure(state="normal" if total else "disabled")
        self.clear_sel_btn.configure(state="normal" if n else "disabled")
        self.save_btn.configure(state="normal" if n else "disabled")
        self.save_all_btn.configure(state="normal" if total else "disabled")
        self.collage_btn.configure(state="normal" if n else "disabled")

    # -------------------------------------------------------------- preview
    def _clear_preview(self) -> None:
        if self._filmstrip_job is not None:
            try:
                self.after_cancel(self._filmstrip_job)
            except Exception:
                pass
            self._filmstrip_job = None
        for child in self.preview_scroll.winfo_children():
            child.destroy()
        self._preview_refs.clear()
        self._result_paths.clear()
        self._result_meta.clear()
        self._all_items.clear()
        self._selected.clear()
        self._card_widgets.clear()
        self.preview_empty = None
        self._update_sel_label()
        if not self._busy:
            self._set_tips_visible(True)

    def _on_manual_capture(self, path: Path, index: int, time_sec: float) -> None:
        meta = ScoredFrame(
            index=index,
            time_sec=time_sec,
            score=0.0,
            sharpness=0.0,
            brightness=128.0,
            contrast=0.0,
            colorfulness=0.0,
            faces=0,
        )
        # Replace existing manual/auto frame at same index if present
        self._all_items = [(p, m) for p, m in self._all_items if not (m and m.index == index)]
        self._all_items.append((path, meta))
        self._set_tips_visible(False)
        self._refilter_preview(animate=False)
        self._selected.add(path)
        self._refresh_card_styles()
        self._update_sel_label()
        self.status_label.configure(text=t("scrub_added", time=human_timecode(time_sec)))

    def _refilter_preview(self, animate: bool = False) -> None:
        items = list(self._all_items)
        # Client-side hide filters use relative thresholds on current set
        if items and (self.hide_dark_var.get() or self.hide_blur_var.get()):
            brights = [m.brightness for _, m in items if m]
            sharps = [m.sharpness for _, m in items if m]
            dark_cut = (sum(brights) / len(brights) * 0.65) if brights else 40.0
            blur_cut = (sorted(sharps)[max(0, len(sharps) // 4)] if sharps else 0.0)
            filtered: list[tuple[Path, ScoredFrame | None]] = []
            for path, meta in items:
                if meta is None:
                    filtered.append((path, meta))
                    continue
                if self.hide_dark_var.get() and meta.brightness < dark_cut:
                    continue
                if self.hide_blur_var.get() and meta.sharpness < blur_cut and meta.score > 0:
                    continue
                filtered.append((path, meta))
            items = filtered or items

        key = self.sort_var.get()
        if key == "faces":
            items.sort(key=lambda it: (it[1].faces if it[1] else 0), reverse=True)
        elif key == "score":
            items.sort(key=lambda it: (it[1].score if it[1] else 0.0), reverse=True)
        else:
            # Default: chronological
            items.sort(key=lambda it: (it[1].time_sec if it[1] else 0.0))

        paths = [p for p, _ in items]
        self._result_meta = {p: m for p, m in items if m is not None}
        self._show_preview(paths, animate=animate)

    def _toggle_card(self, path: Path) -> None:
        if path in self._selected:
            self._selected.discard(path)
        else:
            self._selected.add(path)
        self._refresh_card_styles()
        self._update_sel_label()

    def _on_card_click(self, path: Path) -> None:
        meta = self._result_meta.get(path)
        if meta is not None and self._video_loaded:
            try:
                self.video_pane.seek_time(meta.time_sec)
            except Exception:
                pass
        self._toggle_card(path)

    def _card_button1(self, path: Path) -> None:
        # Distinguish single vs double click so laggy UI still opens the viewer
        if self._click_job is not None and self._click_path == path:
            try:
                self.after_cancel(self._click_job)
            except Exception:
                pass
            self._click_job = None
            self._click_path = None
            self._open_full(path)
            return
        if self._click_job is not None:
            try:
                self.after_cancel(self._click_job)
            except Exception:
                pass
        self._click_path = path
        self._click_job = self.after(CLICK_DELAY_MS, lambda p=path: self._card_single(p))

    def _card_single(self, path: Path) -> None:
        self._click_job = None
        self._click_path = None
        self._on_card_click(path)

    def _card_context(self, path: Path, event: tk.Event) -> None:
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label=t("ctx_preview"), command=lambda p=path: self._open_full(p))
        if path in self._selected:
            menu.add_command(label=t("ctx_deselect"), command=lambda p=path: self._toggle_card(p))
        else:
            menu.add_command(label=t("ctx_select"), command=lambda p=path: self._toggle_card(p))
        menu.add_separator()
        menu.add_command(label=t("ctx_delete"), command=lambda p=path: self._delete_result(p))
        try:
            menu.tk_popup(int(event.x_root), int(event.y_root))
        finally:
            menu.grab_release()

    def _delete_result(self, path: Path) -> None:
        self._all_items = [(p, m) for p, m in self._all_items if p != path]
        self._selected.discard(path)
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
        self._refilter_preview(animate=False)

    def _open_full(self, path: Path) -> None:
        try:
            # Built-in viewer (separate window) — temp file stays internal
            viewer = ImageViewerWindow(self, path, gallery=list(self._result_paths) or [path])
            self._viewer_windows.append(viewer)

            def _cleanup(_event: tk.Event | None = None, v: ImageViewerWindow = viewer) -> None:
                if v in self._viewer_windows:
                    self._viewer_windows.remove(v)

            viewer.bind("<Destroy>", _cleanup)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(APP_TITLE, t("open_preview_fail", error=exc))

    def _refresh_card_styles(self) -> None:
        for path, card in self._card_widgets.items():
            selected = path in self._selected
            card.configure(
                border_width=2 if selected else 1,
                border_color=CARD_SELECTED if selected else CARD_IDLE,
                fg_color=C_TEAL_SOFT if selected else C_PANEL_2,
            )

    def _bind_card(self, widget: tk.Misc, path: Path) -> None:
        widget.bind("<Button-1>", lambda _e, p=path: self._card_button1(p))
        widget.bind("<Button-3>", lambda e, p=path: self._card_context(p, e))
        # Also bind children once (labels capture clicks in CTk) — no deep recursion
        for child in widget.winfo_children():
            child.bind("<Button-1>", lambda _e, p=path: self._card_button1(p))
            child.bind("<Button-3>", lambda e, p=path: self._card_context(p, e))

    def _show_preview(self, paths: list[Path], animate: bool = False) -> None:
        if self._filmstrip_job is not None:
            try:
                self.after_cancel(self._filmstrip_job)
            except Exception:
                pass
            self._filmstrip_job = None

        keep_selected = {p for p in self._selected if p in paths}
        for child in self.preview_scroll.winfo_children():
            child.destroy()
        self._preview_refs.clear()
        self._card_widgets.clear()
        self._result_paths = list(paths)
        self._selected = keep_selected
        self.preview_empty = None

        if not paths:
            self._update_sel_label()
            return

        # Build cards in small batches so the UI stays responsive
        self._filmstrip_job = self.after(1, lambda: self._build_filmstrip_chunk(0))

    def _build_filmstrip_chunk(self, start: int, chunk: int = 4) -> None:
        self._filmstrip_job = None
        paths = self._result_paths
        end = min(start + chunk, len(paths))
        for path in paths[start:end]:
            card = ctk.CTkFrame(
                self.preview_scroll,
                corner_radius=12,
                border_width=1,
                border_color=CARD_IDLE,
                fg_color=C_PANEL_2,
                cursor="hand2",
                width=PREVIEW_SIZE[0] + 16,
                height=PREVIEW_SIZE[1] + 36,
            )
            card.pack_propagate(False)
            card.pack(side="left", padx=6, pady=4)
            self._card_widgets[path] = card

            try:
                img = Image.open(path)
                img.thumbnail(PREVIEW_SIZE, Image.Resampling.BILINEAR)
                ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
                self._preview_refs.append(ctk_img)
                ctk.CTkLabel(card, image=ctk_img, text="").pack(padx=6, pady=(6, 2))
            except OSError:
                ctk.CTkLabel(card, text=t("preview_fail_card"), text_color=C_MUTED).pack(
                    padx=6, pady=8
                )

            meta = self._result_meta.get(path)
            if meta is not None:
                label = human_timecode(meta.time_sec)
            else:
                label = path.stem[:18]
            ctk.CTkLabel(
                card, text=label, font=self._f_small, text_color=C_MUTED
            ).pack(padx=4, pady=(0, 4))
            self._bind_card(card, path)

        if end < len(paths):
            self._filmstrip_job = self.after(
                8, lambda i=end: self._build_filmstrip_chunk(i)
            )
            return

        self._refresh_card_styles()
        self._update_sel_label()
        self.select_all_btn.configure(state="normal")


def main() -> None:
    app = DarklyraApp()
    app.mainloop()


if __name__ == "__main__":
    main()
