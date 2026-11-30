"""Embedded video preview — scrub, seek, capture, fullscreen."""

from __future__ import annotations

import sys
import time as _time
import tkinter as tk
from collections.abc import Callable
from pathlib import Path

import customtkinter as ctk
import cv2
from PIL import Image, ImageEnhance, ImageFilter

from export_ops import human_timecode
from extract_sharp_thumbnails import extract_frame_at
from i18n import t

# Resolve app icon for child windows (frozen or source tree)
def _app_icon_ico() -> Path | None:
    candidates = [
        Path(sys.executable).resolve().parent / "assets" / "app_icon.ico" if getattr(sys, "frozen", False) else None,
        Path(getattr(sys, "_MEIPASS", ".")) / "assets" / "app_icon.ico",
        Path(__file__).resolve().parent / "assets" / "app_icon.ico",
    ]
    for p in candidates:
        if p is not None and p.is_file():
            return p
    return None


def _apply_icon(win: tk.Misc) -> None:
    ico = _app_icon_ico()
    if ico is None:
        return
    try:
        win.iconbitmap(default=str(ico))  # type: ignore[call-arg]
    except Exception:
        try:
            win.iconbitmap(str(ico))
        except Exception:
            pass


def compose_fit_blur(im: Image.Image, box_w: int, box_h: int) -> Image.Image:
    """CapCut-style fit: sharp frame centered on blurred cover background."""
    box_w = max(2, int(box_w))
    box_h = max(2, int(box_h))
    src = im.convert("RGB")

    # Background: cover + blur + dim
    scale = max(box_w / src.width, box_h / src.height) * 1.08
    nw = max(1, int(round(src.width * scale)))
    nh = max(1, int(round(src.height * scale)))
    bg = src.resize((nw, nh), Image.Resampling.LANCZOS)
    left = max(0, (nw - box_w) // 2)
    top = max(0, (nh - box_h) // 2)
    bg = bg.crop((left, top, left + box_w, top + box_h))
    if bg.size != (box_w, box_h):
        bg = bg.resize((box_w, box_h), Image.Resampling.LANCZOS)
    radius = max(12, min(box_w, box_h) // 18)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=radius))
    bg = ImageEnhance.Brightness(bg).enhance(0.52)
    bg = ImageEnhance.Color(bg).enhance(0.85)

    # Foreground: contain (letterbox / pillarbox)
    fg = src.copy()
    fg.thumbnail((box_w, box_h), Image.Resampling.LANCZOS)
    x = (box_w - fg.width) // 2
    y = (box_h - fg.height) // 2
    bg.paste(fg, (x, y))
    return bg

C_PANEL = "#FFFFFF"
C_PANEL_2 = "#F0F4FA"
C_BORDER = "#D8E0EC"
C_TEAL = "#0D9488"
C_TEAL_HOVER = "#14B8A6"
C_TEAL_DEEP = "#0F766E"
C_TEXT = "#1E293B"
C_MUTED = "#64748B"
C_STAR = "#FFFFFF"
C_VIDEO_BG = "#0F172A"


class VideoPreviewPane(ctk.CTkFrame):
    def __init__(
        self,
        master: tk.Misc,
        *,
        on_capture: Callable[[Path, int, float], None] | None = None,
    ) -> None:
        super().__init__(
            master,
            fg_color=C_PANEL,
            corner_radius=18,
            border_width=1,
            border_color=C_BORDER,
        )
        self._on_capture = on_capture
        self._temp_dir: Path | None = None
        self._cap: cv2.VideoCapture | None = None
        self._video: Path | None = None
        self._fps = 30.0
        self._duration = 0.0
        self._total_frames = 1
        self._current_index = 0
        self._tk_img: ctk.CTkImage | None = None
        self._fs_tk_img: ctk.CTkImage | None = None
        self._busy = False
        self._seek_job: str | None = None
        self._paint_job: str | None = None
        self._last_soft_seek = 0.0
        self._last_frame: Image.Image | None = None
        self._fs_win: ctk.CTkToplevel | None = None
        self._fs_preview: ctk.CTkLabel | None = None
        self._fs_slider: ctk.CTkSlider | None = None
        self._fs_time: ctk.CTkLabel | None = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 2))
        self.title_lbl = ctk.CTkLabel(
            head,
            text=t("video_preview"),
            font=ctk.CTkFont(family="Manrope", size=14, weight="bold"),
            text_color=C_TEXT,
        )
        self.title_lbl.pack(side="left")
        self.fullscreen_btn = ctk.CTkButton(
            head,
            text=t("viewer_fullscreen"),
            width=100,
            height=28,
            font=ctk.CTkFont(family="Inter", size=11),
            fg_color=C_PANEL_2,
            hover_color=C_BORDER,
            text_color=C_TEXT,
            corner_radius=999,
            state="disabled",
            command=self.toggle_fullscreen,
        )
        self.fullscreen_btn.pack(side="right")
        self.hint_lbl = ctk.CTkLabel(
            head,
            text="",
            font=ctk.CTkFont(family="Inter", size=11),
            text_color=C_MUTED,
        )
        # Hint intentionally hidden — keeps the video head clean

        self.preview = ctk.CTkLabel(
            self,
            text=t("video_preview_empty"),
            fg_color=C_VIDEO_BG,
            text_color=C_MUTED,
            corner_radius=12,
            cursor="",
        )
        self.preview.grid(row=1, column=0, sticky="nsew", padx=12, pady=(4, 6))
        self.preview.bind("<Double-Button-1>", self._on_preview_double_click)
        self.preview.bind("<Configure>", self._on_preview_configure)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 12))
        bar.grid_columnconfigure(0, weight=1)

        self.time_lbl = ctk.CTkLabel(
            bar, text="—", font=ctk.CTkFont(family="Inter", size=12), text_color=C_MUTED, anchor="w"
        )
        self.time_lbl.grid(row=0, column=0, sticky="ew", pady=(0, 4))

        self.slider = ctk.CTkSlider(
            bar,
            from_=0,
            to=1,
            number_of_steps=100,
            command=self._on_slide,
            progress_color=C_TEAL,
            button_color=C_TEAL,
            button_hover_color=C_TEAL_HOVER,
            fg_color=C_BORDER,
            state="disabled",
        )
        self.slider.set(0)
        self.slider.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        # Block accidental mouse-wheel scrubbing when no video is loaded
        self.slider.bind("<MouseWheel>", self._on_slider_wheel, add="+")
        self.slider.bind("<Button-4>", self._on_slider_wheel_linux, add="+")
        self.slider.bind("<Button-5>", self._on_slider_wheel_linux, add="+")
        for child in self.slider.winfo_children():
            child.bind("<MouseWheel>", self._on_slider_wheel, add="+")
            child.bind("<Button-4>", self._on_slider_wheel_linux, add="+")
            child.bind("<Button-5>", self._on_slider_wheel_linux, add="+")

        btns = ctk.CTkFrame(bar, fg_color="transparent")
        btns.grid(row=2, column=0, sticky="ew")

        self.back_btn = ctk.CTkButton(
            btns,
            text="◀",
            width=40,
            height=30,
            fg_color=C_PANEL_2,
            hover_color=C_BORDER,
            text_color=C_TEXT,
            corner_radius=999,
            state="disabled",
            command=lambda: self._nudge(-1),
        )
        self.back_btn.pack(side="left", padx=(0, 4))
        self.fwd_btn = ctk.CTkButton(
            btns,
            text="▶",
            width=40,
            height=30,
            fg_color=C_PANEL_2,
            hover_color=C_BORDER,
            text_color=C_TEXT,
            corner_radius=999,
            state="disabled",
            command=lambda: self._nudge(1),
        )
        self.fwd_btn.pack(side="left", padx=(0, 10))

        self.capture_btn = ctk.CTkButton(
            btns,
            text=t("capture_frame"),
            height=30,
            fg_color=C_TEAL,
            hover_color=C_TEAL_HOVER,
            text_color=C_STAR,
            corner_radius=999,
            state="disabled",
            command=self.capture,
        )
        self.capture_btn.pack(side="left")

    def apply_language(self) -> None:
        self.title_lbl.configure(text=t("video_preview"))
        self.hint_lbl.configure(text="")
        self.capture_btn.configure(text=t("capture_frame"))
        self.fullscreen_btn.configure(text=t("viewer_fullscreen"))
        if self._cap is None:
            try:
                self.preview.configure(image="", text=t("video_preview_empty"))
            except Exception:
                self.preview.configure(text=t("video_preview_empty"))
            self._tk_img = None

    def set_temp_dir(self, path: Path | None) -> None:
        self._temp_dir = path
        self._sync_controls()

    def set_busy(self, busy: bool) -> None:
        self._busy = busy
        self._sync_controls()

    def load(self, video: Path, *, fps: float | None = None, duration: float | None = None) -> None:
        self.clear()
        path = Path(video)
        cap = cv2.VideoCapture(str(path))
        if not cap.isOpened():
            try:
                self.preview.configure(image="", text=t("video_open_fail"))
            except Exception:
                self.preview.configure(text=t("video_open_fail"))
            self._tk_img = None
            return
        self._cap = cap
        self._video = path
        self._fps = float(fps or cap.get(cv2.CAP_PROP_FPS) or 30.0) or 30.0
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self._total_frames = max(1, total)
        self._duration = float(duration) if duration else (total / self._fps if total else 0.0)
        self.slider.configure(
            from_=0,
            to=max(0.001, self._duration),
            number_of_steps=max(1, self._total_frames - 1),
            state="normal",
        )
        if self._fs_slider is not None:
            try:
                self._fs_slider.configure(
                    from_=0,
                    to=max(0.001, self._duration),
                    number_of_steps=max(1, self._total_frames - 1),
                )
            except Exception:
                pass
        self._sync_controls()
        self.after(30, lambda: self.seek_frame(0))

    def clear(self) -> None:
        self.close_fullscreen()
        if self._paint_job is not None:
            try:
                self.after_cancel(self._paint_job)
            except Exception:
                pass
            self._paint_job = None
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
        self._cap = None
        self._video = None
        self._current_index = 0
        self._last_frame = None
        # Detach image from widgets BEFORE dropping Python refs (avoids pyimage GC errors)
        try:
            self.slider.set(0)
            self.slider.configure(state="disabled", to=1)
            self.time_lbl.configure(text="—")
            self.preview.configure(image="", text=t("video_preview_empty"))
        except Exception:
            try:
                self.preview.configure(text=t("video_preview_empty"))
            except Exception:
                pass
        self._tk_img = None
        self._fs_tk_img = None
        self._sync_controls()

    def seek_time(self, time_sec: float, *, soft: bool = False) -> None:
        if self._cap is None:
            return
        if soft:
            now = _time.monotonic()
            if now - self._last_soft_seek < 0.12:
                return
            self._last_soft_seek = now
        idx = int(round(float(time_sec) * self._fps))
        self.seek_frame(idx)

    def seek_frame(self, index: int) -> None:
        if self._cap is None:
            return
        index = max(0, min(int(index), self._total_frames - 1))
        self._current_index = index
        self._cap.set(cv2.CAP_PROP_POS_FRAMES, index)
        ok, frame = self._cap.read()
        if not ok:
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        im = Image.fromarray(rgb)
        self._last_frame = im
        self._paint_preview(im)
        tsec = index / self._fps
        stamp = f"{human_timecode(tsec)}  |  frame {index}"
        self.time_lbl.configure(text=stamp)
        if self._fs_time is not None:
            try:
                self._fs_time.configure(text=stamp)
            except Exception:
                pass
        try:
            if abs(float(self.slider.get()) - tsec) > (0.5 / max(self._fps, 1)):
                self.slider.set(min(self._duration, tsec))
        except Exception:
            pass
        if self._fs_slider is not None:
            try:
                if abs(float(self._fs_slider.get()) - tsec) > (0.5 / max(self._fps, 1)):
                    self._fs_slider.set(min(self._duration, tsec))
            except Exception:
                pass

    def _on_preview_configure(self, _event: tk.Event | None = None) -> None:
        if self._last_frame is None:
            return
        if self._paint_job is not None:
            try:
                self.after_cancel(self._paint_job)
            except Exception:
                pass
        self._paint_job = self.after(40, lambda: self._paint_preview(self._last_frame))

    def _paint_preview(self, im: Image.Image | None) -> None:
        self._paint_job = None
        if im is None:
            return
        self.update_idletasks()
        max_w = max(320, self.preview.winfo_width() or 720)
        max_h = max(220, self.preview.winfo_height() or 400)
        # Fill the preview box; blur covers letterbox/pillarbox (CapCut-style)
        local = compose_fit_blur(im, max_w, max_h)
        self._tk_img = ctk.CTkImage(light_image=local, dark_image=local, size=local.size)
        self.preview.configure(image=self._tk_img, text="")

        if self._fs_preview is not None and self._fs_win is not None:
            try:
                self._fs_win.update_idletasks()
                fw = max(800, self._fs_preview.winfo_width() or 1280)
                fh = max(450, self._fs_preview.winfo_height() or 720)
                big = compose_fit_blur(im, fw, fh)
                self._fs_tk_img = ctk.CTkImage(light_image=big, dark_image=big, size=big.size)
                self._fs_preview.configure(image=self._fs_tk_img, text="")
            except Exception:
                pass

    def capture(self) -> None:
        if self._busy or self._video is None or self._temp_dir is None or self._on_capture is None:
            return
        stamp = human_timecode(self._current_index / self._fps).replace(":", "-")
        out = self._temp_dir / f"manual_{self._current_index:06d}_{stamp}.jpg"
        path, idx, tsec = extract_frame_at(
            self._video, frame_index=self._current_index, out_path=out, jpg=True
        )
        self._on_capture(path, idx, tsec)

    def toggle_fullscreen(self) -> None:
        if self._cap is None:
            return
        if self._fs_win is not None and self._fs_win.winfo_exists():
            self.close_fullscreen()
            return
        root = self.winfo_toplevel()
        win = ctk.CTkToplevel(root)
        win.title(t("video_preview"))
        win.configure(fg_color=C_VIDEO_BG)
        win.transient(root)
        _apply_icon(win)
        try:
            win.attributes("-fullscreen", True)
        except Exception:
            win.state("zoomed")
        win.grid_columnconfigure(0, weight=1)
        win.grid_rowconfigure(0, weight=1)

        preview = ctk.CTkLabel(win, text="", fg_color=C_VIDEO_BG, corner_radius=0)
        preview.grid(row=0, column=0, sticky="nsew")

        bar = ctk.CTkFrame(win, fg_color="#111827", corner_radius=0)
        bar.grid(row=1, column=0, sticky="ew")
        bar.grid_columnconfigure(1, weight=1)

        time_lbl = ctk.CTkLabel(bar, text="—", text_color="#E2E8F0", font=ctk.CTkFont(size=13))
        time_lbl.grid(row=0, column=0, padx=14, pady=10, sticky="w")

        slider = ctk.CTkSlider(
            bar,
            from_=0,
            to=max(0.001, self._duration),
            number_of_steps=max(1, self._total_frames - 1),
            command=self._on_slide,
            progress_color=C_TEAL,
            button_color=C_TEAL,
            button_hover_color=C_TEAL_HOVER,
            fg_color="#334155",
        )
        slider.set(self._current_index / max(self._fps, 1))
        slider.grid(row=0, column=1, sticky="ew", padx=8, pady=10)

        btns = ctk.CTkFrame(bar, fg_color="transparent")
        btns.grid(row=0, column=2, padx=10, pady=8)
        ctk.CTkButton(
            btns, text="◀", width=40, height=32, fg_color="#1E293B", hover_color="#334155",
            text_color=C_STAR, corner_radius=999, command=lambda: self._nudge(-1),
        ).pack(side="left", padx=3)
        ctk.CTkButton(
            btns, text="▶", width=40, height=32, fg_color="#1E293B", hover_color="#334155",
            text_color=C_STAR, corner_radius=999, command=lambda: self._nudge(1),
        ).pack(side="left", padx=3)
        ctk.CTkButton(
            btns, text=t("capture_frame"), height=32, fg_color=C_TEAL, hover_color=C_TEAL_HOVER,
            text_color=C_STAR, corner_radius=999, command=self.capture,
        ).pack(side="left", padx=6)
        ctk.CTkButton(
            btns, text=t("viewer_exit_fs"), width=90, height=32, fg_color="#1E293B",
            hover_color="#334155", text_color=C_STAR, corner_radius=999,
            command=self.close_fullscreen,
        ).pack(side="left", padx=3)

        win.bind("<Escape>", lambda _e: self.close_fullscreen())
        win.bind("<F11>", lambda _e: self.close_fullscreen())
        win.bind("<Left>", lambda _e: self._nudge(-1))
        win.bind("<Right>", lambda _e: self._nudge(1))
        win.protocol("WM_DELETE_WINDOW", self.close_fullscreen)

        self._fs_win = win
        self._fs_preview = preview
        self._fs_slider = slider
        self._fs_time = time_lbl
        self.after(40, lambda: self.seek_frame(self._current_index))
        self.after(60, win.focus_force)

    def close_fullscreen(self) -> None:
        win = self._fs_win
        self._fs_win = None
        self._fs_preview = None
        self._fs_slider = None
        self._fs_time = None
        self._fs_tk_img = None
        if win is not None:
            try:
                win.destroy()
            except Exception:
                pass

    def _sync_controls(self) -> None:
        ready = self._cap is not None and not self._busy
        state = "normal" if ready else "disabled"
        for btn in (self.back_btn, self.fwd_btn, self.fullscreen_btn):
            btn.configure(state=state)
        cap_ok = ready and self._temp_dir is not None and self._on_capture is not None
        self.capture_btn.configure(state="normal" if cap_ok else "disabled")
        if self._cap is not None and not self._busy:
            self.slider.configure(state="normal")
            # Hand cursor only when fullscreen-via-double-click is available
            self.preview.configure(cursor="hand2")
        else:
            self.slider.configure(state="disabled")
            self.preview.configure(cursor="")

    def _on_preview_double_click(self, _event: tk.Event | None = None) -> None:
        if self._cap is None:
            return
        self.toggle_fullscreen()

    def _on_slide(self, value: float) -> None:
        if self._cap is None or self._busy:
            # Keep playhead glued at 0 until a video is loaded
            try:
                if abs(float(value)) > 1e-6:
                    self.after_idle(lambda: self.slider.set(0))
            except Exception:
                pass
            return
        idx = int(round(float(value) * self._fps))
        if self._seek_job is not None:
            try:
                self.after_cancel(self._seek_job)
            except Exception:
                pass
        self._seek_job = self.after(16, lambda: self.seek_frame(idx))

    def _scroll_parent_page(self, event: tk.Event) -> None:
        """Forward wheel to the main CTkScrollableFrame when slider shouldn't scrub."""
        widget: tk.Misc | None = self
        while widget is not None:
            canvas = getattr(widget, "_parent_canvas", None)
            if canvas is not None:
                try:
                    delta = int(getattr(event, "delta", 0) or 0)
                    if delta:
                        canvas.yview_scroll(int(-1 * (delta / 120)), "units")
                    elif getattr(event, "num", None) == 4:
                        canvas.yview_scroll(-1, "units")
                    elif getattr(event, "num", None) == 5:
                        canvas.yview_scroll(1, "units")
                except Exception:
                    pass
                return
            widget = getattr(widget, "master", None)

    def _on_slider_wheel(self, event: tk.Event) -> str | None:
        if self._cap is None or self._busy:
            # Don't scrub — scroll the page instead
            self._scroll_parent_page(event)
            return "break"
        steps = -1 if getattr(event, "delta", 0) > 0 else 1
        self._nudge(steps)
        return "break"

    def _on_slider_wheel_linux(self, event: tk.Event) -> str | None:
        if self._cap is None or self._busy:
            self._scroll_parent_page(event)
            return "break"
        self._nudge(-1 if getattr(event, "num", 0) == 4 else 1)
        return "break"

    def _nudge(self, delta: int) -> None:
        if self._cap is None or self._busy:
            return
        self.seek_frame(self._current_index + delta)
