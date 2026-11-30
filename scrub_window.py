"""Manual video scrubber — pick any frame and add it to the gallery."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from pathlib import Path

import customtkinter as ctk
import cv2
from PIL import Image

from export_ops import human_timecode
from extract_sharp_thumbnails import extract_frame_at
from i18n import t

C_BG = "#0B1220"
C_PANEL = "#121A2B"
C_TEAL = "#0F766E"
C_TEAL_HOVER = "#0D9488"
C_TEXT = "#E2E8F0"
C_MUTED = "#94A3B8"


class ScrubWindow(ctk.CTkToplevel):
    def __init__(
        self,
        master: tk.Misc,
        video: Path,
        *,
        temp_dir: Path,
        on_add: Callable[[Path, int, float], None],
        duration_sec: float | None = None,
        fps: float | None = None,
    ) -> None:
        super().__init__(master)
        self.title(t("scrub_title"))
        self.geometry("920x640")
        self.minsize(640, 480)
        self.configure(fg_color=C_BG)
        self.transient(master)

        self._video = Path(video)
        self._temp_dir = Path(temp_dir)
        self._on_add = on_add
        self._cap = cv2.VideoCapture(str(self._video))
        if not self._cap.isOpened():
            self.destroy()
            raise RuntimeError(f"Cannot open {self._video}")

        self._fps = float(fps or self._cap.get(cv2.CAP_PROP_FPS) or 30.0)
        total = int(self._cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self._duration = float(duration_sec) if duration_sec else (
            total / self._fps if total else 0.0
        )
        self._total_frames = max(1, total)
        self._tk_img: ctk.CTkImage | None = None
        self._current_index = 0

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.preview = ctk.CTkLabel(self, text="", fg_color=C_PANEL, corner_radius=0)
        self.preview.grid(row=0, column=0, sticky="nsew")

        bar = ctk.CTkFrame(self, fg_color=C_PANEL, corner_radius=0, height=96)
        bar.grid(row=1, column=0, sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        self.time_lbl = ctk.CTkLabel(bar, text="00:00.000", text_color=C_TEXT, font=ctk.CTkFont(size=14))
        self.time_lbl.grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))

        self.slider = ctk.CTkSlider(
            bar,
            from_=0,
            to=max(0.0, self._duration),
            number_of_steps=max(1, self._total_frames - 1),
            command=self._on_slide,
            progress_color=C_TEAL,
            button_color=C_TEAL,
            button_hover_color=C_TEAL_HOVER,
        )
        self.slider.set(0)
        self.slider.grid(row=1, column=0, sticky="ew", padx=16, pady=4)

        btns = ctk.CTkFrame(bar, fg_color="transparent")
        btns.grid(row=2, column=0, sticky="ew", padx=16, pady=(4, 12))
        ctk.CTkButton(
            btns, text="◀", width=44, height=34, fg_color="#1E293B", hover_color="#334155",
            command=lambda: self._nudge(-1),
        ).pack(side="left", padx=(0, 4))
        ctk.CTkButton(
            btns, text="▶", width=44, height=34, fg_color="#1E293B", hover_color="#334155",
            command=lambda: self._nudge(1),
        ).pack(side="left", padx=(0, 12))
        self.add_btn = ctk.CTkButton(
            btns,
            text=t("scrub_add"),
            height=34,
            fg_color=C_TEAL,
            hover_color=C_TEAL_HOVER,
            command=self._add_frame,
        )
        self.add_btn.pack(side="left")

        self.bind("<Left>", lambda _e: self._nudge(-1))
        self.bind("<Right>", lambda _e: self._nudge(1))
        self.protocol("WM_DELETE_WINDOW", self._close)

        self.after(40, lambda: self._show_frame(0))
        self.after(60, self.lift)
        self.after(80, self.focus_force)

    def _on_slide(self, value: float) -> None:
        idx = int(round(float(value) * self._fps))
        self._show_frame(idx)

    def _nudge(self, delta: int) -> None:
        self._show_frame(self._current_index + delta)

    def _show_frame(self, index: int) -> None:
        index = max(0, min(int(index), self._total_frames - 1))
        self._current_index = index
        self._cap.set(cv2.CAP_PROP_POS_FRAMES, index)
        ok, frame = self._cap.read()
        if not ok:
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        im = Image.fromarray(rgb)
        # Fit into preview area
        self.update_idletasks()
        max_w = max(320, self.preview.winfo_width() or 860)
        max_h = max(240, self.preview.winfo_height() or 480)
        im.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
        self._tk_img = ctk.CTkImage(light_image=im, dark_image=im, size=im.size)
        self.preview.configure(image=self._tk_img, text="")
        tsec = index / self._fps
        self.time_lbl.configure(text=f"{human_timecode(tsec)}   ·   frame {index}")
        # Keep slider in sync without re-entry storms
        try:
            if abs(float(self.slider.get()) - tsec) > (0.5 / max(self._fps, 1)):
                self.slider.set(min(self._duration, tsec))
        except Exception:
            pass

    def _add_frame(self) -> None:
        stamp = human_timecode(self._current_index / self._fps).replace(":", "-")
        out = self._temp_dir / f"scrub_{self._current_index:06d}_{stamp}.jpg"
        path, idx, tsec = extract_frame_at(
            self._video, frame_index=self._current_index, out_path=out, jpg=True
        )
        self._on_add(path, idx, tsec)

    def _close(self) -> None:
        try:
            self._cap.release()
        except Exception:
            pass
        self.destroy()
