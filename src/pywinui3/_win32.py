"""Small Win32 helpers for DPI awareness and system caption-button theming.

These APIs are intentionally isolated from the WinRT layer so they can be unit
tested and reused without initializing the Windows App Runtime.
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from typing import Any

_DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
_DWMWA_USE_IMMERSIVE_DARK_MODE = 20
_DWMWA_USE_IMMERSIVE_DARK_MODE_BEFORE_20H1 = 19


def _user32() -> Any:
    return ctypes.WinDLL("user32", use_last_error=True)


def _thread_dpi_awareness(user32: Any | None = None) -> int | None:
    """Return 0 unaware / 1 system aware / 2 per-monitor aware for this thread."""

    if sys.platform != "win32":
        return None
    try:
        library = user32 or _user32()
        library.GetThreadDpiAwarenessContext.restype = ctypes.c_void_p
        context = library.GetThreadDpiAwarenessContext()
        library.GetAwarenessFromDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        library.GetAwarenessFromDpiAwarenessContext.restype = ctypes.c_int
        return int(library.GetAwarenessFromDpiAwarenessContext(context))
    except (AttributeError, OSError):
        return None


def process_dpi_awareness() -> int | None:
    """Return 0 unaware / 1 system aware / 2 per-monitor aware for this process."""

    if sys.platform != "win32":
        return None
    try:
        shcore = ctypes.WinDLL("shcore", use_last_error=True)
        shcore.GetProcessDpiAwareness.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(ctypes.c_int),
        ]
        shcore.GetProcessDpiAwareness.restype = ctypes.c_long
        awareness = ctypes.c_int(-1)
        if shcore.GetProcessDpiAwareness(None, ctypes.byref(awareness)) == 0:
            return int(awareness.value)
    except (AttributeError, OSError):
        pass
    awareness = _thread_dpi_awareness()
    return awareness


def thread_dpi_awareness() -> int | None:
    """Return 0 unaware / 1 system aware / 2 per-monitor aware for this thread."""

    return _thread_dpi_awareness()


def enable_per_monitor_dpi_awareness() -> bool:
    """Enable Per-Monitor V2 DPI awareness before any window is created.

    The preferred process-wide API is tried first. If a host application has
    already locked DPI awareness, the current UI thread is upgraded instead.
    Returns ``True`` when the calling thread ends up per-monitor aware.
    """

    if sys.platform != "win32":
        return False
    user32 = _user32()
    context = ctypes.c_void_p(_DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)

    try:
        user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        user32.SetProcessDpiAwarenessContext.restype = wintypes.BOOL
        if user32.SetProcessDpiAwarenessContext(context):
            return True
    except (AttributeError, OSError):
        pass

    if process_dpi_awareness() == 2 or _thread_dpi_awareness(user32) == 2:
        return True

    # A manifest or another library may already have set system awareness.
    # Thread-level awareness can still be upgraded for the WinUI UI thread.
    try:
        user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
        if user32.SetThreadDpiAwarenessContext(context):
            return True
    except (AttributeError, OSError):
        pass

    # Last resort for Windows versions without the DPI-awareness-context API.
    try:
        if process_dpi_awareness() == 0:
            shcore = ctypes.WinDLL("shcore", use_last_error=True)
            shcore.SetProcessDpiAwareness.argtypes = [ctypes.c_int]
            shcore.SetProcessDpiAwareness.restype = ctypes.c_long
            shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        pass
    return process_dpi_awareness() == 2 or _thread_dpi_awareness(user32) == 2


def get_system_dpi() -> int:
    """Return the primary display's DPI (96 at 100% scaling)."""

    if sys.platform != "win32":
        return 96
    try:
        user32 = _user32()
        user32.GetDpiForSystem.restype = wintypes.UINT
        dpi = int(user32.GetDpiForSystem())
        if dpi > 0:
            return dpi
    except (AttributeError, OSError):
        pass
    return 96


def get_dpi_for_window(hwnd: int) -> int:
    """Return the DPI of the monitor a window is currently on."""

    if sys.platform != "win32" or not hwnd:
        return 96
    try:
        user32 = _user32()
        user32.GetDpiForWindow.argtypes = [ctypes.c_void_p]
        user32.GetDpiForWindow.restype = wintypes.UINT
        dpi = int(user32.GetDpiForWindow(ctypes.c_void_p(int(hwnd))))
        if dpi > 0:
            return dpi
    except (AttributeError, OSError):
        pass
    return get_system_dpi()


def scale_for_dpi(value: int | float, dpi: int) -> int:
    """Convert logical pixels (DIPs) to physical pixels at ``dpi``."""

    return int(round(float(value) * int(dpi) / 96.0))


def hwnd_from_app_window(app_window: Any) -> int:
    """Extract the top-level HWND from a Microsoft.UI.Windowing.AppWindow."""

    window_id = app_window.id
    return int(getattr(window_id, "value", window_id))


def _dwm_dll() -> Any:
    return ctypes.WinDLL("dwmapi", use_last_error=True)


def set_dwm_dark_mode(hwnd: int, enabled: bool) -> bool:
    """Sync system-drawn title-bar/caption-button colours with the app theme.

    WinUI 3 draws the caption buttons above custom title-bar content, but their
    foreground follows the DWM immersive-dark-mode state rather than the root
    element's RequestedTheme. Setting this attribute avoids white-on-light (or
    dark-on-dark) system buttons.
    """

    if sys.platform != "win32" or not hwnd:
        return False
    try:
        dwmapi = _dwm_dll()
        setter = dwmapi.DwmSetWindowAttribute
        setter.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
        setter.restype = ctypes.c_long
        value = ctypes.c_int(1 if enabled else 0)
        for attribute in (_DWMWA_USE_IMMERSIVE_DARK_MODE, _DWMWA_USE_IMMERSIVE_DARK_MODE_BEFORE_20H1):
            result = setter(
                ctypes.c_void_p(int(hwnd)),
                attribute,
                ctypes.byref(value),
                ctypes.sizeof(value),
            )
            if result == 0:
                return True
    except (AttributeError, OSError):
        pass
    return False


def get_dwm_dark_mode(hwnd: int) -> bool | None:
    """Read back the DWM immersive-dark-mode flag (for diagnostics/tests)."""

    if sys.platform != "win32" or not hwnd:
        return None
    try:
        dwmapi = _dwm_dll()
        getter = dwmapi.DwmGetWindowAttribute
        getter.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
        getter.restype = ctypes.c_long
        for attribute in (_DWMWA_USE_IMMERSIVE_DARK_MODE, _DWMWA_USE_IMMERSIVE_DARK_MODE_BEFORE_20H1):
            value = ctypes.c_int(-1)
            result = getter(
                ctypes.c_void_p(int(hwnd)),
                attribute,
                ctypes.byref(value),
                ctypes.sizeof(value),
            )
            if result == 0:
                return bool(value.value)
    except (AttributeError, OSError):
        pass
    return None


__all__ = [
    "enable_per_monitor_dpi_awareness",
    "get_dpi_for_window",
    "get_dwm_dark_mode",
    "get_system_dpi",
    "hwnd_from_app_window",
    "process_dpi_awareness",
    "scale_for_dpi",
    "set_dwm_dark_mode",
    "thread_dpi_awareness",
]
