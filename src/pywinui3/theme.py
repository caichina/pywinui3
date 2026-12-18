"""Theme and backdrop choices, kept free of WinRT imports for easy testing."""

from __future__ import annotations

from enum import StrEnum


class Theme(StrEnum):
    """Requested application appearance."""

    SYSTEM = "system"
    LIGHT = "light"
    DARK = "dark"


class Backdrop(StrEnum):
    """Window material rendered behind the transparent content root."""

    MICA = "mica"
    MICA_ALT = "mica_alt"
    ACRYLIC = "acrylic"
    NONE = "none"


__all__ = ["Backdrop", "Theme"]
