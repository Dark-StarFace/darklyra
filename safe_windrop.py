"""Safe WM_DROPFILES hook for Tk/CustomTkinter on Win64.

windnd mixes A/W APIs and can hard-crash the process on drop.
This module uses Unicode WndProc APIs consistently and never raises
out of the native callback.
"""

from __future__ import annotations

import ctypes
import sys
from collections.abc import Callable
from ctypes import wintypes
from typing import Any

WM_DROPFILES = 0x0233
GWLP_WNDPROC = -4

# LRESULT / LONG_PTR sized for 64-bit
if ctypes.sizeof(ctypes.c_void_p) == 8:
    LRESULT = ctypes.c_int64
    LONG_PTR = ctypes.c_int64
else:
    LRESULT = ctypes.c_long
    LONG_PTR = ctypes.c_long

WNDPROC = ctypes.WINFUNCTYPE(
    LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
)

user32 = ctypes.windll.user32
shell32 = ctypes.windll.shell32

user32.CallWindowProcW.restype = LRESULT
user32.CallWindowProcW.argtypes = [
    LONG_PTR,
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
]
user32.GetWindowLongPtrW.restype = LONG_PTR
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongPtrW.restype = LONG_PTR
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
user32.GetParent.restype = wintypes.HWND
user32.GetParent.argtypes = [wintypes.HWND]

shell32.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
shell32.DragQueryFileW.restype = wintypes.UINT
shell32.DragQueryFileW.argtypes = [
    wintypes.HANDLE,
    wintypes.UINT,
    wintypes.LPWSTR,
    wintypes.UINT,
]
shell32.DragFinish.argtypes = [wintypes.HANDLE]


def _resolve_hwnd(widget: Any) -> int:
    widget.update_idletasks()
    hwnd = int(widget.winfo_id())
    # Tk/CTk often nests; drops usually hit the outer wrapper
    parent = user32.GetParent(hwnd)
    if parent:
        return int(parent)
    return hwnd


def hook_dropfiles(widget: Any, callback: Callable[[list[str]], None]) -> bool:
    """Hook file drops onto a Tk widget. Returns False if unsupported."""
    if sys.platform != "win32":
        return False

    hwnd = _resolve_hwnd(widget)
    pending: list[list[str]] = []

    # Keep refs on widget so they are not GC'd
    widget._safe_windrop_pending = pending  # type: ignore[attr-defined]

    def native_callback(files: list[str]) -> None:
        # Only enqueue — never touch Tk here (re-entrancy / crash risk)
        try:
            pending.append(list(files))
        except Exception:
            pass

    def py_wndproc(hwnd_, msg, wparam, lparam):
        if msg == WM_DROPFILES:
            try:
                count = shell32.DragQueryFileW(wparam, 0xFFFFFFFF, None, 0)
                files: list[str] = []
                for i in range(count):
                    length = shell32.DragQueryFileW(wparam, i, None, 0)
                    buf = ctypes.create_unicode_buffer(length + 1)
                    shell32.DragQueryFileW(wparam, i, buf, length + 1)
                    if buf.value:
                        files.append(buf.value)
                shell32.DragFinish(wparam)
                if files:
                    native_callback(files)
            except Exception:
                try:
                    shell32.DragFinish(wparam)
                except Exception:
                    pass
            return 0
        old = getattr(widget, "_safe_windrop_old", 0)
        return user32.CallWindowProcW(old, hwnd_, msg, wparam, lparam)

    new_proc = WNDPROC(py_wndproc)
    widget._safe_windrop_proc = new_proc  # type: ignore[attr-defined]

    shell32.DragAcceptFiles(hwnd, True)
    old = user32.GetWindowLongPtrW(hwnd, GWLP_WNDPROC)
    widget._safe_windrop_old = old  # type: ignore[attr-defined]
    widget._safe_windrop_hwnd = hwnd  # type: ignore[attr-defined]
    user32.SetWindowLongPtrW(hwnd, GWLP_WNDPROC, new_proc)

    def poll() -> None:
        try:
            while pending:
                batch = pending.pop(0)
                try:
                    callback(batch)
                except Exception as exc:
                    try:
                        from tkinter import messagebox

                        messagebox.showerror("Darklyra", f"Drag & drop gagal:\n{exc}")
                    except Exception:
                        pass
        finally:
            try:
                widget.after(80, poll)
            except Exception:
                pass

    widget.after(80, poll)
    return True
