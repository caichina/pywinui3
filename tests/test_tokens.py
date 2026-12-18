from __future__ import annotations

from dataclasses import fields

from pywinui3 import BRUSHES, RADIUS, SPACING, TextTone, Typography
from pywinui3.theme import Backdrop, Theme


def test_spacing_ramp_is_ordered_and_four_based() -> None:
    values = [getattr(SPACING, field.name) for field in fields(SPACING)]
    assert values[0] == 0
    assert values == sorted(values)
    assert len(values) == len(set(values))
    assert SPACING.md == 12
    assert SPACING.xl == 24
    assert SPACING.xxs == 2
    assert all(value % 4 == 0 for value in values[2:])


def test_radius_ramp() -> None:
    assert RADIUS.small < RADIUS.medium < RADIUS.large < RADIUS.pill
    assert (RADIUS.small, RADIUS.medium, RADIUS.large) == (4, 8, 12)


def test_brush_tokens_reference_winui_theme_resources() -> None:
    values = [getattr(BRUSHES, field.name) for field in fields(BRUSHES)]
    assert len(values) == len(set(values))
    assert all(value.endswith("Brush") for value in values)
    assert BRUSHES.accent == "AccentFillColorDefaultBrush"
    assert BRUSHES.card == "CardBackgroundFillColorDefaultBrush"
    assert BRUSHES.divider == "DividerStrokeColorDefaultBrush"


def test_typography_ramp_matches_fluent_sizes() -> None:
    ramp = Typography.all()
    assert [style.name for style in ramp] == [
        "Display",
        "TitleLarge",
        "Title",
        "Subtitle",
        "BodyStrong",
        "Body",
        "Caption",
    ]
    assert [style.size for style in ramp] == [68, 40, 28, 20, 14, 14, 12]
    assert [style.line_height for style in ramp] == [92, 52, 36, 28, 20, 20, 16]
    assert all(style.line_height >= style.size for style in ramp)
    assert all(style.weight in {"Normal", "SemiBold"} for style in ramp)


def test_text_tones_are_theme_resource_keys() -> None:
    assert all(role.value.endswith("Brush") for role in TextTone)
    assert TextTone.SECONDARY.value == "TextFillColorSecondaryBrush"
    assert TextTone.CRITICAL.value == "SystemFillColorCriticalBrush"


def test_theme_and_backdrop_coercion() -> None:
    assert Theme("dark") is Theme.DARK
    assert str(Theme.LIGHT) == "light"
    assert Backdrop("mica_alt") is Backdrop.MICA_ALT
    assert [theme.value for theme in Theme] == ["system", "light", "dark"]
    assert [backdrop.value for backdrop in Backdrop] == ["mica", "mica_alt", "acrylic", "none"]
