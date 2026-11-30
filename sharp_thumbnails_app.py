#!/usr/bin/env python3
"""Sharp Thumbnails — desktop UI (CustomTkinter)."""

from __future__ import annotations

import ctypes
import json
import os
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image

from extract_sharp_thumbnails import (
    DEFAULT_EVERY,
    DEFAULT_EXCLUDE_BLUR,
    DEFAULT_EXCLUDE_DARK,
    DEFAULT_JPG,
    DEFAULT_MIN_GAP,
    DEFAULT_PREFER_FACES,
    DEFAULT_TOP,
    ExtractResult,
    make_collage,
    run_extract,
)

try:
    import windnd
except ImportError:  # pragma: no cover
    windnd = None

# -----------------------------------------------------------------------------
# Paths / theme
# -----------------------------------------------------------------------------
if getattr(sys, "frozen", False):
    _candidates = [
        Path(sys.executable).resolve().parent / "assets",
        Path(getattr(sys, "_MEIPASS", ".")) / "assets",
    ]
    ASSETS = next((p for p in _candidates if p.exists()), Path(sys.executable).parent / "assets")
    SETTINGS_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SharpThumbnails"
else:
    ASSETS = Path(__file__).resolve().parent / "assets"
    SETTINGS_DIR = Path(__file__).resolve().parent / ".sharp_thumbnails_data"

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
                return path.read_text(encoding="utf-8").strip() or "0.1.0"
        except OSError:
            continue
    return "0.1.0"


APP_VERSION = _read_version()
APP_TITLE = "Sharp Thumbnails"
C_BG = "#0B1220"
C_PANEL = "#121A2B"
C_PANEL_2 = "#182338"
C_BORDER = "#243047"
C_TEAL = "#14B8A6"
C_TEAL_HOVER = "#0D9488"
C_TEAL_SOFT = "#134E4A"
C_TEXT = "#F1F5F9"
C_MUTED = "#94A3B8"
CARD_IDLE = "#243047"
CARD_SELECTED = "#14B8A6"
PREVIEW_COLS_MIN = 3
PREVIEW_SIZE = (176, 100)
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".wmv", ".flv"}

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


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


def _icon(name: str, variant: str = "white", size: tuple[int, int] = (18, 18)) -> ctk.CTkImage | None:
    path = ICONS / f"{name}_{variant}.png"
    if not path.exists():
        return None
    img = Image.open(path).convert("RGBA")
    return ctk.CTkImage(light_image=img, dark_image=img, size=size)


def _load_settings() -> dict:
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


class SharpThumbnailsApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        _register_fonts()
        self.title(APP_TITLE)
        self.geometry("1080x860")
        self.minsize(900, 700)
        self.configure(fg_color=C_BG)

        if APP_ICON_ICO.exists():
            try:
                self.iconbitmap(str(APP_ICON_ICO))
            except Exception:
                pass

        self.video_path: Path | None = None
        self.out_dir: Path | None = None
        self._preview_refs: list[ctk.CTkImage] = []
        self._icon_refs: list[ctk.CTkImage] = []
        self._result_paths: list[Path] = []
        self._selected: set[Path] = set()
        self._card_widgets: dict[Path, ctk.CTkFrame] = {}
        self._busy = False
        self._preview_cols = 5
        self._saved = _load_settings()

        self._f_title = _font("Manrope", 28, "bold")
        self._f_h2 = _font("Manrope", 15, "bold")
        self._f_body = _font("Inter", 13)
        self._f_small = _font("Inter", 11)
        self._f_btn = _font("Inter", 14, "bold")

        self._build()
        self._apply_saved_settings()
        self._enable_drag_drop()
        self.bind("<Configure>", self._on_resize)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(80, lambda: self._pulse_border(0))

    def _keep(self, img: ctk.CTkImage | None) -> ctk.CTkImage | None:
        if img is not None:
            self._icon_refs.append(img)
        return img

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=28, pady=(20, 4))
        header.grid_columnconfigure(1, weight=1)

        logo = None
        if APP_ICON_PNG.exists():
            mark = Image.open(APP_ICON_PNG).convert("RGBA").resize((40, 40), Image.Resampling.LANCZOS)
            logo = self._keep(ctk.CTkImage(light_image=mark, dark_image=mark, size=(40, 40)))
        else:
            logo = self._keep(_icon("aperture", "teal", (34, 34)))
        if logo:
            ctk.CTkLabel(header, image=logo, text="").grid(row=0, column=0, rowspan=2, padx=(0, 14))

        ctk.CTkLabel(header, text="Sharp Thumbnails", font=self._f_title, text_color=C_TEXT).grid(
            row=0, column=1, sticky="w"
        )
        ctk.CTkLabel(
            header,
            text="Auto-pilih frame tajam · prefer wajah · filter gelap/blur · collage pilihan",
            font=self._f_body,
            text_color=C_MUTED,
        ).grid(row=1, column=1, sticky="w")

        # Drop zone
        self.drop_zone = ctk.CTkFrame(
            self, fg_color=C_PANEL, corner_radius=16, border_width=1, border_color=C_BORDER
        )
        self.drop_zone.grid(row=1, column=0, sticky="ew", padx=28, pady=8)
        self.drop_zone.grid_columnconfigure(1, weight=1)

        v_ico = self._keep(_icon("video", "teal", (22, 22)))
        ctk.CTkLabel(self.drop_zone, image=v_ico, text="").grid(row=0, column=0, padx=(18, 8), pady=16)

        self.video_entry = ctk.CTkEntry(
            self.drop_zone,
            placeholder_text="Tarik & lepas video ke jendela ini…",
            height=40,
            font=self._f_body,
            fg_color=C_PANEL_2,
            border_color=C_BORDER,
            text_color=C_TEXT,
        )
        self.video_entry.grid(row=0, column=1, sticky="ew", padx=4, pady=16)
        self.video_entry.configure(state="readonly")

        up_ico = self._keep(_icon("upload", "white", (16, 16)))
        ctk.CTkButton(
            self.drop_zone,
            text="Browse",
            image=up_ico,
            compound="left",
            width=120,
            height=40,
            font=self._f_btn,
            fg_color=C_TEAL,
            hover_color=C_TEAL_HOVER,
            corner_radius=10,
            command=self._browse_video,
        ).grid(row=0, column=2, padx=(8, 18), pady=16)

        # Numeric settings
        settings = ctk.CTkFrame(
            self, fg_color=C_PANEL, corner_radius=16, border_width=1, border_color=C_BORDER
        )
        settings.grid(row=2, column=0, sticky="ew", padx=28, pady=4)
        for col in range(4):
            settings.grid_columnconfigure(col, weight=1)

        self.top_var = tk.IntVar(value=DEFAULT_TOP)
        self.every_var = tk.IntVar(value=DEFAULT_EVERY)
        self.gap_var = tk.DoubleVar(value=DEFAULT_MIN_GAP)
        self.jpg_var = tk.BooleanVar(value=DEFAULT_JPG)
        self.prefer_faces_var = tk.BooleanVar(value=DEFAULT_PREFER_FACES)
        self.exclude_dark_var = tk.BooleanVar(value=DEFAULT_EXCLUDE_DARK)
        self.exclude_blur_var = tk.BooleanVar(value=DEFAULT_EXCLUDE_BLUR)

        self._setting(settings, 0, "Jumlah kandidat", self.top_var, "Top-N paling tajam")
        self._setting(settings, 1, "Sample tiap N", self.every_var, "Interval scan saja")
        self._setting(settings, 2, "Min gap (detik)", self.gap_var, "Hindari frame mirip")

        fmt = ctk.CTkFrame(settings, fg_color="transparent")
        fmt.grid(row=0, column=3, padx=14, pady=14, sticky="nsew")
        ctk.CTkLabel(fmt, text="Format", font=self._f_h2, text_color=C_TEXT).pack(anchor="w")
        ctk.CTkLabel(
            fmt, text="PNG tajam · JPG ringkas", font=self._f_small, text_color=C_MUTED
        ).pack(anchor="w", pady=(0, 8))
        self.fmt_segment = ctk.CTkSegmentedButton(
            fmt,
            values=["PNG", "JPG"],
            command=self._on_format,
            font=self._f_body,
            selected_color=C_TEAL,
            selected_hover_color=C_TEAL_HOVER,
            unselected_color=C_PANEL_2,
            unselected_hover_color=C_BORDER,
        )
        self.fmt_segment.set("JPG" if DEFAULT_JPG else "PNG")
        self.fmt_segment.pack(anchor="w", fill="x")

        # Smart filters
        filters = ctk.CTkFrame(
            self, fg_color=C_PANEL, corner_radius=16, border_width=1, border_color=C_BORDER
        )
        filters.grid(row=3, column=0, sticky="ew", padx=28, pady=4)
        for c in range(3):
            filters.grid_columnconfigure(c, weight=1)

        self._switch_card(
            filters,
            0,
            "scan-face",
            "Prefer wajah",
            "Naikkan skor frame yang ada wajah",
            self.prefer_faces_var,
        )
        self._switch_card(
            filters,
            1,
            "moon",
            "Exclude gelap",
            "Buang frame terlalu gelap / underexposed",
            self.exclude_dark_var,
        )
        self._switch_card(
            filters,
            2,
            "sparkles",
            "Exclude blur",
            "Buang frame paling blur (relatif per video)",
            self.exclude_blur_var,
        )

        # Workspace
        work = ctk.CTkFrame(self, fg_color="transparent")
        work.grid(row=4, column=0, sticky="nsew", padx=28, pady=(8, 6))
        work.grid_columnconfigure(0, weight=1)
        work.grid_rowconfigure(2, weight=1)

        btn_row = ctk.CTkFrame(work, fg_color="transparent")
        btn_row.grid(row=0, column=0, sticky="ew")

        play_ico = self._keep(_icon("scan-search", "white", (18, 18)))
        self.run_btn = ctk.CTkButton(
            btn_row,
            text="Ambil Thumbnail Tajam",
            image=play_ico,
            compound="left",
            height=44,
            font=self._f_btn,
            fg_color=C_TEAL,
            hover_color=C_TEAL_HOVER,
            corner_radius=12,
            command=self._start_extract,
        )
        self.run_btn.pack(side="left")

        folder_ico = self._keep(_icon("folder-open", "white", (16, 16)))
        self.open_btn = ctk.CTkButton(
            btn_row,
            text="Folder Hasil",
            image=folder_ico,
            compound="left",
            height=44,
            width=130,
            state="disabled",
            font=self._f_body,
            fg_color=C_PANEL_2,
            hover_color=C_BORDER,
            border_width=1,
            border_color=C_BORDER,
            corner_radius=12,
            command=self._open_output,
        )
        self.open_btn.pack(side="left", padx=(8, 0))

        copy_ico = self._keep(_icon("copy", "white", (16, 16)))
        self.copy_btn = ctk.CTkButton(
            btn_row,
            text="Salin pilihan",
            image=copy_ico,
            compound="left",
            height=44,
            width=140,
            state="disabled",
            font=self._f_body,
            fg_color=C_PANEL_2,
            hover_color=C_BORDER,
            border_width=1,
            border_color=C_BORDER,
            corner_radius=12,
            command=self._copy_selected,
        )
        self.copy_btn.pack(side="left", padx=(8, 0))

        grid_ico = self._keep(_icon("layout-grid", "white", (16, 16)))
        self.collage_btn = ctk.CTkButton(
            btn_row,
            text="Collage pilihan",
            image=grid_ico,
            compound="left",
            height=44,
            width=150,
            state="disabled",
            font=self._f_body,
            fg_color=C_PANEL_2,
            hover_color=C_BORDER,
            border_width=1,
            border_color=C_BORDER,
            corner_radius=12,
            command=self._make_collage,
        )
        self.collage_btn.pack(side="left", padx=(8, 0))

        self.select_all_btn = ctk.CTkButton(
            btn_row,
            text="Pilih semua",
            height=44,
            width=100,
            state="disabled",
            font=self._f_body,
            fg_color="transparent",
            hover_color=C_PANEL_2,
            text_color=C_MUTED,
            command=self._select_all,
        )
        self.select_all_btn.pack(side="left", padx=(4, 0))

        self.clear_sel_btn = ctk.CTkButton(
            btn_row,
            text="Kosongkan",
            height=44,
            width=90,
            state="disabled",
            font=self._f_body,
            fg_color="transparent",
            hover_color=C_PANEL_2,
            text_color=C_MUTED,
            command=self._clear_selection,
        )
        self.clear_sel_btn.pack(side="left")

        status_row = ctk.CTkFrame(work, fg_color="transparent")
        status_row.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        status_row.grid_columnconfigure(0, weight=1)
        self.status_label = ctk.CTkLabel(
            status_row,
            text="Siap. Drop video atau Browse. Setting tersimpan otomatis.",
            font=self._f_body,
            text_color=C_MUTED,
            anchor="w",
        )
        self.status_label.grid(row=0, column=0, sticky="ew")
        self.progress = ctk.CTkProgressBar(
            status_row, height=10, progress_color=C_TEAL, fg_color=C_PANEL_2, corner_radius=999
        )
        self.progress.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self.progress.set(0)

        preview_wrap = ctk.CTkFrame(
            work, fg_color=C_PANEL, corner_radius=16, border_width=1, border_color=C_BORDER
        )
        preview_wrap.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
        preview_wrap.grid_columnconfigure(0, weight=1)
        preview_wrap.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(preview_wrap, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=18, pady=(12, 4))
        img_ico = self._keep(_icon("images", "teal", (18, 18)))
        ctk.CTkLabel(
            head, text="  Preview hasil", image=img_ico, compound="left", font=self._f_h2, text_color=C_TEXT
        ).pack(side="left")
        click_ico = self._keep(_icon("mouse-pointer-click", "muted", (14, 14)))
        self.sel_count_label = ctk.CTkLabel(
            head,
            text="  Klik kartu untuk pilih",
            image=click_ico,
            compound="left",
            font=self._f_small,
            text_color=C_MUTED,
        )
        self.sel_count_label.pack(side="right")

        self.preview_scroll = ctk.CTkScrollableFrame(preview_wrap, fg_color="transparent")
        self.preview_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 12))
        self._apply_preview_columns(self._preview_cols)
        self.preview_empty = ctk.CTkLabel(
            self.preview_scroll,
            text="Belum ada hasil.\nAktifkan filter di atas, lalu scan video.",
            font=self._f_body,
            text_color=C_MUTED,
            justify="center",
        )
        self.preview_empty.grid(row=0, column=0, columnspan=8, pady=44)

        ctk.CTkLabel(
            self,
            text=f"v{APP_VERSION} (dev) · MIT · setting lokal · Manrope + Inter · Lucide",
            font=self._f_small,
            text_color="#64748B",
        ).grid(row=5, column=0, sticky="w", padx=28, pady=(0, 12))

    def _setting(
        self, parent: ctk.CTkFrame, col: int, title: str, variable: tk.Variable, hint: str
    ) -> None:
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.grid(row=0, column=col, padx=14, pady=14, sticky="nsew")
        ctk.CTkLabel(box, text=title, font=self._f_h2, text_color=C_TEXT).pack(anchor="w")
        ctk.CTkLabel(box, text=hint, font=self._f_small, text_color=C_MUTED).pack(anchor="w", pady=(0, 8))
        entry = ctk.CTkEntry(
            box,
            textvariable=variable,
            height=36,
            font=self._f_body,
            fg_color=C_PANEL_2,
            border_color=C_BORDER,
            text_color=C_TEXT,
        )
        entry.pack(anchor="w", fill="x")
        variable.trace_add("write", lambda *_: self._persist_settings())

    def _switch_card(
        self,
        parent: ctk.CTkFrame,
        col: int,
        icon_name: str,
        title: str,
        hint: str,
        variable: tk.BooleanVar,
    ) -> None:
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.grid(row=0, column=col, padx=14, pady=12, sticky="nsew")
        top = ctk.CTkFrame(box, fg_color="transparent")
        top.pack(fill="x")
        ico = self._keep(_icon(icon_name, "teal", (18, 18)))
        if ico:
            ctk.CTkLabel(top, image=ico, text="").pack(side="left", padx=(0, 8))
        ctk.CTkLabel(top, text=title, font=self._f_h2, text_color=C_TEXT).pack(side="left")
        switch = ctk.CTkSwitch(
            box,
            text="",
            variable=variable,
            progress_color=C_TEAL,
            button_color=C_TEXT,
            button_hover_color=C_TEAL,
            command=self._persist_settings,
        )
        switch.pack(anchor="w", pady=(8, 2))
        ctk.CTkLabel(box, text=hint, font=self._f_small, text_color=C_MUTED).pack(anchor="w")

    def _on_format(self, value: str) -> None:
        self.jpg_var.set(value == "JPG")
        self._persist_settings()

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
            if "jpg" in s:
                self.jpg_var.set(bool(s["jpg"]))
                self.fmt_segment.set("JPG" if s["jpg"] else "PNG")
            if "prefer_faces" in s:
                self.prefer_faces_var.set(bool(s["prefer_faces"]))
            if "exclude_dark" in s:
                self.exclude_dark_var.set(bool(s["exclude_dark"]))
            if "exclude_blur" in s:
                self.exclude_blur_var.set(bool(s["exclude_blur"]))
        except (TypeError, ValueError, tk.TclError):
            pass

    def _persist_settings(self) -> None:
        try:
            data = {
                "top": int(self.top_var.get()),
                "every": int(self.every_var.get()),
                "min_gap": float(self.gap_var.get()),
                "jpg": bool(self.jpg_var.get()),
                "prefer_faces": bool(self.prefer_faces_var.get()),
                "exclude_dark": bool(self.exclude_dark_var.get()),
                "exclude_blur": bool(self.exclude_blur_var.get()),
            }
        except (tk.TclError, ValueError, TypeError):
            return
        _save_settings(data)

    def _on_close(self) -> None:
        self._persist_settings()
        self.destroy()

    def _apply_preview_columns(self, cols: int) -> None:
        self._preview_cols = max(PREVIEW_COLS_MIN, cols)
        for c in range(12):
            self.preview_scroll.grid_columnconfigure(c, weight=1 if c < self._preview_cols else 0)

    def _on_resize(self, event: tk.Event) -> None:
        if event.widget is not self:
            return
        w = max(event.width, 1)
        cols = 3 if w < 900 else 4 if w < 1100 else 5 if w < 1400 else 6
        if cols != self._preview_cols and self._result_paths:
            self._apply_preview_columns(cols)
            self._show_preview(self._result_paths, animate=False)
        elif cols != self._preview_cols:
            self._apply_preview_columns(cols)

    def _pulse_border(self, step: int) -> None:
        if self.video_path or self._busy:
            self.drop_zone.configure(border_color=C_BORDER)
            return
        self.drop_zone.configure(border_color=C_TEAL if step % 2 == 0 else C_BORDER)
        self.after(900, lambda: self._pulse_border(step + 1))

    def _enable_drag_drop(self) -> None:
        if windnd is None:
            return

        def handler(files: list) -> None:
            self.after(0, lambda: self._handle_dropped_files(files))

        windnd.hook_dropfiles(self, func=handler)

    def _handle_dropped_files(self, files: list) -> None:
        if self._busy:
            messagebox.showinfo(APP_TITLE, "Tunggu proses selesai dulu.")
            return
        paths: list[Path] = []
        for item in files:
            paths.append(Path(os.fsdecode(item) if isinstance(item, bytes) else str(item)))
        videos = [p for p in paths if p.suffix.lower() in VIDEO_EXTS and p.is_file()]
        if not videos:
            messagebox.showwarning(APP_TITLE, "Bukan video yang didukung.")
            return
        self._set_video(videos[0])

    def _set_video(self, path: Path) -> None:
        self.video_path = path.resolve()
        self.video_entry.configure(state="normal")
        self.video_entry.delete(0, "end")
        self.video_entry.insert(0, str(self.video_path))
        self.video_entry.configure(state="readonly")
        self.drop_zone.configure(border_color=C_TEAL)
        self.status_label.configure(text=f"Siap memproses: {self.video_path.name}")
        self.progress.set(0)

    def _browse_video(self) -> None:
        path = filedialog.askopenfilename(
            title="Pilih video",
            filetypes=[
                ("Video", "*.mp4 *.mov *.mkv *.avi *.webm *.m4v *.wmv *.flv"),
                ("Semua file", "*.*"),
            ],
        )
        if path:
            self._set_video(Path(path))

    def _start_extract(self) -> None:
        if self._busy:
            return
        if not self.video_path or not self.video_path.is_file():
            messagebox.showwarning(APP_TITLE, "Drop / pilih file video dulu.")
            return
        try:
            top = int(self.top_var.get())
            every = int(self.every_var.get())
            min_gap = float(self.gap_var.get())
        except (tk.TclError, ValueError, TypeError):
            messagebox.showerror(APP_TITLE, "Setting harus angka yang valid.")
            return
        if top < 1 or every < 1 or min_gap < 0:
            messagebox.showerror(APP_TITLE, "Cek setting angka.")
            return

        self._persist_settings()
        self._busy = True
        self.run_btn.configure(state="disabled", text="Memindai ketajaman…")
        for btn in (
            self.open_btn,
            self.copy_btn,
            self.collage_btn,
            self.select_all_btn,
            self.clear_sel_btn,
        ):
            btn.configure(state="disabled")
        self.progress.set(0)
        self.status_label.configure(text="Scan Laplacian + filter…")
        self._clear_preview()

        kwargs = dict(
            video=self.video_path,
            top=top,
            every=every,
            min_gap=min_gap,
            jpg=bool(self.jpg_var.get()),
            prefer_faces=bool(self.prefer_faces_var.get()),
            exclude_dark=bool(self.exclude_dark_var.get()),
            exclude_blur=bool(self.exclude_blur_var.get()),
        )
        threading.Thread(target=self._worker, kwargs=kwargs, daemon=True).start()

    def _worker(self, **kwargs) -> None:
        try:

            def on_progress(phase: str, current: int, total: int, message: str) -> None:
                total = max(total, 1)
                if phase == "scan":
                    frac = 0.85 * min(current / total, 1.0)
                elif phase == "export":
                    frac = 0.85 + 0.15 * min(current / total, 1.0)
                else:
                    frac = 1.0
                self.after(0, self._ui_progress, frac, message)

            result = run_extract(progress=on_progress, **kwargs)
            self.after(0, self._on_success, result)
        except Exception as exc:  # noqa: BLE001
            self.after(0, self._on_error, str(exc))

    def _ui_progress(self, frac: float, message: str) -> None:
        self.progress.set(max(0.0, min(1.0, frac)))
        self.status_label.configure(text=message)

    def _on_success(self, result: ExtractResult) -> None:
        self._busy = False
        self.run_btn.configure(state="normal", text="Ambil Thumbnail Tajam")
        self.out_dir = result.out_dir
        self.open_btn.configure(state="normal")
        self.progress.set(1)
        extra = f" · filter buang {result.filtered_out}" if result.filtered_out else ""
        self.status_label.configure(
            text=f"Selesai · {len(result.saved_paths)} kandidat{extra} · klik untuk pilih"
        )
        self._show_preview(result.saved_paths, animate=True)

    def _on_error(self, message: str) -> None:
        self._busy = False
        self.run_btn.configure(state="normal", text="Ambil Thumbnail Tajam")
        self.progress.set(0)
        self.status_label.configure(text="Gagal.")
        messagebox.showerror(APP_TITLE, message)

    def _open_output(self) -> None:
        if not self.out_dir or not self.out_dir.exists():
            return
        path = str(self.out_dir)
        if sys.platform.startswith("win"):
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.run(["open", path], check=False)
        else:
            subprocess.run(["xdg-open", path], check=False)

    def _selected_sorted(self) -> list[Path]:
        return sorted(self._selected, key=lambda p: p.name)

    def _copy_selected(self) -> None:
        if not self._selected:
            messagebox.showinfo(APP_TITLE, "Klik 1 atau beberapa kartu dulu.")
            return
        dest = filedialog.askdirectory(title="Folder tujuan thumbnail terpilih")
        if not dest:
            return
        dest_path = Path(dest)
        copied = 0
        for src in self._selected_sorted():
            if not src.is_file():
                continue
            target = dest_path / src.name
            if target.exists():
                stem, suf = src.stem, src.suffix
                n = 2
                while True:
                    candidate = dest_path / f"{stem}_{n}{suf}"
                    if not candidate.exists():
                        target = candidate
                        break
                    n += 1
            shutil.copy2(src, target)
            copied += 1
        messagebox.showinfo(APP_TITLE, f"Tersalin {copied} file ke:\n{dest_path}")

    def _make_collage(self) -> None:
        if len(self._selected) < 1:
            messagebox.showinfo(APP_TITLE, "Pilih minimal 1 thumbnail untuk collage.")
            return
        default_dir = self.out_dir or Path.home()
        out = filedialog.asksaveasfilename(
            title="Simpan collage",
            initialdir=str(default_dir),
            initialfile="collage.jpg",
            defaultextension=".jpg",
            filetypes=[("JPEG", "*.jpg"), ("PNG", "*.png")],
        )
        if not out:
            return
        try:
            path = make_collage(self._selected_sorted(), Path(out))
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(APP_TITLE, str(exc))
            return
        self.status_label.configure(text=f"Collage tersimpan: {path}")
        if messagebox.askyesno(APP_TITLE, f"Collage siap.\n\n{path}\n\nBuka folder?"):
            folder = str(path.parent)
            if sys.platform.startswith("win"):
                os.startfile(folder)  # type: ignore[attr-defined]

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
        self.sel_count_label.configure(
            text=("  Klik kartu untuk pilih" if total == 0 else f"  Terpilih {n} / {total}")
        )
        self.select_all_btn.configure(state="normal" if total else "disabled")
        self.clear_sel_btn.configure(state="normal" if n else "disabled")
        self.copy_btn.configure(state="normal" if n else "disabled")
        self.collage_btn.configure(state="normal" if n else "disabled")

    def _clear_preview(self) -> None:
        for child in self.preview_scroll.winfo_children():
            child.destroy()
        self._preview_refs.clear()
        self._result_paths.clear()
        self._selected.clear()
        self._card_widgets.clear()
        self._update_sel_label()
        self.preview_empty = ctk.CTkLabel(
            self.preview_scroll, text="Memindai ketajaman…", font=self._f_body, text_color=C_MUTED
        )
        self.preview_empty.grid(row=0, column=0, columnspan=8, pady=44)

    def _toggle_card(self, path: Path) -> None:
        if path in self._selected:
            self._selected.discard(path)
        else:
            self._selected.add(path)
        self._refresh_card_styles()
        self._update_sel_label()

    def _refresh_card_styles(self) -> None:
        for path, card in self._card_widgets.items():
            selected = path in self._selected
            card.configure(
                border_width=2 if selected else 1,
                border_color=CARD_SELECTED if selected else CARD_IDLE,
                fg_color=C_TEAL_SOFT if selected else C_PANEL_2,
            )

    def _bind_click(self, widget: tk.Misc, path: Path) -> None:
        widget.bind("<Button-1>", lambda _e, p=path: self._toggle_card(p))
        for child in widget.winfo_children():
            self._bind_click(child, path)

    def _show_preview(self, paths: list[Path], animate: bool = True) -> None:
        for child in self.preview_scroll.winfo_children():
            child.destroy()
        self._preview_refs.clear()
        self._card_widgets.clear()
        self._result_paths = list(paths)
        self._selected.clear()

        if not paths:
            ctk.CTkLabel(
                self.preview_scroll, text="Tidak ada file tersimpan.", font=self._f_body, text_color=C_MUTED
            ).grid(row=0, column=0, pady=40)
            self._update_sel_label()
            return

        self._apply_preview_columns(self._preview_cols)
        for i, path in enumerate(paths):
            row, col = divmod(i, self._preview_cols)
            card = ctk.CTkFrame(
                self.preview_scroll,
                corner_radius=14,
                border_width=1,
                border_color=CARD_IDLE,
                fg_color=C_PANEL_2,
                cursor="hand2",
            )
            if animate:
                card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
                card.grid_remove()
                self.after(
                    40 * i,
                    lambda c=card, r=row, co=col: c.grid(
                        row=r, column=co, padx=8, pady=8, sticky="nsew"
                    ),
                )
            else:
                card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            self._card_widgets[path] = card

            try:
                img = Image.open(path)
                img.thumbnail(PREVIEW_SIZE, Image.Resampling.LANCZOS)
                ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
                self._preview_refs.append(ctk_img)
                ctk.CTkLabel(card, image=ctk_img, text="").pack(padx=10, pady=(10, 6))
            except OSError:
                ctk.CTkLabel(card, text="(gagal preview)", text_color=C_MUTED).pack(padx=8, pady=8)

            ctk.CTkLabel(
                card, text=path.name, font=self._f_small, text_color=C_MUTED, wraplength=PREVIEW_SIZE[0]
            ).pack(padx=8, pady=(0, 4))
            ctk.CTkLabel(card, text="klik untuk pilih", font=self._f_small, text_color=C_TEAL).pack(
                padx=8, pady=(0, 10)
            )
            self._bind_click(card, path)

        self._update_sel_label()
        self.select_all_btn.configure(state="normal")


def main() -> None:
    app = SharpThumbnailsApp()
    app.mainloop()


if __name__ == "__main__":
    main()
