"""A small, curated set of Fluent icon glyphs.

The glyphs come from the ``Segoe Fluent Icons`` font shipped with Windows 11.
Windows 10 users with ``Segoe MDL2 Assets`` can pass any compatible glyph string
directly; the shared glyphs in this module are also present in that font.
"""

from __future__ import annotations

from enum import StrEnum

FONT_FAMILY = "Segoe Fluent Icons"


class IconName(StrEnum):
    """Icon names mapped to their Segoe Fluent Icons code points."""

    HOME = "\ue80f"
    SETTINGS = "\ue713"
    PALETTE = "\ue790"
    BRIGHTNESS = "\ue706"
    FONT = "\ue8d2"
    SEARCH = "\ue721"
    ADD = "\ue710"
    CLOSE = "\ue8bb"
    CHECKMARK = "\ue73e"
    CHEVRON_RIGHT = "\ue76c"
    CHEVRON_LEFT = "\ue76b"
    CHEVRON_DOWN = "\ue70d"
    INFO = "\ue946"
    WARNING = "\ue7ba"
    ERROR = "\ue783"
    DELETE = "\ue74d"
    EDIT = "\ue70f"
    COPY = "\ue8c8"
    SHARE = "\ue72d"
    STAR = "\ue734"
    FAVORITE = "\ue735"
    LIKE = "\ue8e1"
    SAVE = "\ue74e"
    FOLDER = "\ue8b7"
    DOCUMENT = "\ue8a5"
    DOWNLOAD = "\ue896"
    UPLOAD = "\ue898"
    REFRESH = "\ue72c"
    PLAY = "\ue768"
    PAUSE = "\ue769"
    STOP = "\ue71a"
    PERSON = "\ue716"
    MAIL = "\ue715"
    MESSAGE = "\ue8bd"
    CALENDAR = "\ue787"
    CLOCK = "\ue823"
    LOCK = "\ue72e"
    MENU = "\ue700"
    MORE = "\ue712"
    CODE = "\ue943"
    OPEN_FILE = "\ue8e5"
    FILTER = "\ue71c"


def resolve_icon(icon: IconName | str) -> str:
    """Resolve an :class:`IconName`, its member name, or a raw glyph string.

    Examples
    --------
    >>> resolve_icon(IconName.HOME) == "\\ue80f"
    True
    >>> resolve_icon("settings") == IconName.SETTINGS.value
    True
    >>> resolve_icon("\\ue700") == "\\ue700"
    True
    """

    if isinstance(icon, IconName):
        return icon.value
    if isinstance(icon, str):
        if icon in IconName._value2member_map_:
            return icon
        try:
            return IconName[icon.strip().upper()].value
        except KeyError as exc:
            raise KeyError(f"Unknown icon name {icon!r}. Pass an IconName or a glyph string.") from exc
    raise TypeError(f"icon must be an IconName or str, got {type(icon).__name__}")


__all__ = ["FONT_FAMILY", "IconName", "resolve_icon"]
