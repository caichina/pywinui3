"""Fluent Design System tokens.

The brush tokens are *theme-resource keys* rather than hard-coded colours. WinUI
resolves them again whenever the effective theme changes, which is what keeps
one widget tree correct in both light and dark mode.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


@dataclass(frozen=True, slots=True)
class SpacingTokens:
    """4-based spacing ramp with a 2 DIP hairline step for tight pairs."""

    none: int = 0
    xxs: int = 2
    xs: int = 4
    sm: int = 8
    md: int = 12
    lg: int = 16
    xl: int = 24
    xxl: int = 32
    xxxl: int = 48


@dataclass(frozen=True, slots=True)
class RadiusTokens:
    """Corner radii for controls, cards and larger surfaces."""

    small: int = 4
    medium: int = 8
    large: int = 12
    pill: int = 999


@dataclass(frozen=True, slots=True)
class BrushTokens:
    """Names of the WinUI theme resources re-exported as Fluent semantic tokens."""

    surface_base: str = "SolidBackgroundFillColorBaseBrush"
    card: str = "CardBackgroundFillColorDefaultBrush"
    card_secondary: str = "CardBackgroundFillColorSecondaryBrush"
    card_stroke: str = "CardStrokeColorDefaultBrush"
    layer: str = "LayerFillColorDefaultBrush"
    control: str = "ControlFillColorDefaultBrush"
    control_secondary: str = "ControlFillColorSecondaryBrush"
    divider: str = "DividerStrokeColorDefaultBrush"
    text_primary: str = "TextFillColorPrimaryBrush"
    text_secondary: str = "TextFillColorSecondaryBrush"
    text_tertiary: str = "TextFillColorTertiaryBrush"
    text_disabled: str = "TextFillColorDisabledBrush"
    accent: str = "AccentFillColorDefaultBrush"
    accent_text: str = "AccentTextFillColorPrimaryBrush"
    on_accent: str = "TextOnAccentFillColorPrimaryBrush"
    success: str = "SystemFillColorSuccessBrush"
    success_background: str = "SystemFillColorSuccessBackgroundBrush"
    caution: str = "SystemFillColorCautionBrush"
    caution_background: str = "SystemFillColorCautionBackgroundBrush"
    critical: str = "SystemFillColorCriticalBrush"
    critical_background: str = "SystemFillColorCriticalBackgroundBrush"


SPACING = SpacingTokens()
RADIUS = RadiusTokens()
BRUSHES = BrushTokens()


@dataclass(frozen=True, slots=True)
class TypeStyle:
    """A step on the Windows Fluent type ramp."""

    name: str
    size: float
    line_height: float
    weight: str


class Typography:
    """The Windows 11 type ramp, expressed in device-independent pixels."""

    DISPLAY = TypeStyle("Display", 68, 92, "SemiBold")
    TITLE_LARGE = TypeStyle("TitleLarge", 40, 52, "SemiBold")
    TITLE = TypeStyle("Title", 28, 36, "SemiBold")
    SUBTITLE = TypeStyle("Subtitle", 20, 28, "SemiBold")
    BODY_STRONG = TypeStyle("BodyStrong", 14, 20, "SemiBold")
    BODY = TypeStyle("Body", 14, 20, "Normal")
    CAPTION = TypeStyle("Caption", 12, 16, "Normal")

    @classmethod
    def all(cls) -> tuple[TypeStyle, ...]:
        """Return the ramp ordered from the largest to the smallest style."""

        return (
            cls.DISPLAY,
            cls.TITLE_LARGE,
            cls.TITLE,
            cls.SUBTITLE,
            cls.BODY_STRONG,
            cls.BODY,
            cls.CAPTION,
        )


class TextTone(StrEnum):
    """Semantic foreground roles. Values are WinUI theme-resource keys."""

    PRIMARY = "TextFillColorPrimaryBrush"
    SECONDARY = "TextFillColorSecondaryBrush"
    TERTIARY = "TextFillColorTertiaryBrush"
    DISABLED = "TextFillColorDisabledBrush"
    ACCENT = "AccentTextFillColorPrimaryBrush"
    SUCCESS = "SystemFillColorSuccessBrush"
    WARNING = "SystemFillColorCautionBrush"
    CRITICAL = "SystemFillColorCriticalBrush"
    ON_ACCENT = "TextOnAccentFillColorPrimaryBrush"


__all__ = [
    "BRUSHES",
    "RADIUS",
    "SPACING",
    "BrushTokens",
    "RadiusTokens",
    "SpacingTokens",
    "TextTone",
    "TypeStyle",
    "Typography",
]
