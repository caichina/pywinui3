from __future__ import annotations

import pytest

from pywinui3 import FONT_FAMILY, IconName, resolve_icon


def test_icon_enum_uses_private_use_glyphs() -> None:
    assert IconName.HOME.value == "\ue80f"
    assert all(len(icon.value) == 1 for icon in IconName)
    assert len({icon.value for icon in IconName}) == len(IconName)
    assert FONT_FAMILY == "Segoe Fluent Icons"


def test_resolve_enum_by_value_and_name() -> None:
    assert resolve_icon(IconName.HOME) == "\ue80f"
    assert resolve_icon("settings") == IconName.SETTINGS.value
    assert resolve_icon("  Settings ") == IconName.SETTINGS.value
    assert resolve_icon("Brightness") == IconName.BRIGHTNESS.value


def test_resolve_raw_glyph_and_unknown_icon() -> None:
    assert resolve_icon("\ue700") == "\ue700"
    with pytest.raises(KeyError, match="Unknown icon name"):
        resolve_icon("definitely-not-an-icon")
    with pytest.raises(TypeError):
        resolve_icon(123)  # type: ignore[arg-type]

