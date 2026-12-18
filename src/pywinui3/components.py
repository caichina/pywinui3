"""Declarative Fluent Design System widgets.

Every widget renders a small piece of WinUI XAML. Colours and surfaces point at
WinUI theme resources instead of fixed RGB values, so the same tree can switch
between light and dark mode at runtime without rebuilding.
"""

from __future__ import annotations

import html
import itertools
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum, StrEnum
from typing import Any

from .icons import FONT_FAMILY, IconName, resolve_icon
from .tokens import BRUSHES, RADIUS, TextTone, TypeStyle, Typography

Handler = Callable[..., Any]

_name_counter = itertools.count(1)


def _auto_name(prefix: str) -> str:
    return f"pywinui3_{prefix}_{next(_name_counter)}"


def _num(value: int | float) -> str:
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return f"{value:.6g}"
    return str(value)


def _attr(value: Any) -> str:
    if isinstance(value, Enum):
        value = value.value
    if isinstance(value, bool):
        text = "True" if value else "False"
    elif isinstance(value, (int, float)):
        text = _num(value)
    else:
        text = str(value)
    # Character references keep line breaks intact in XML attribute values.
    return (
        html.escape(text, quote=True)
        .replace("\r", "&#13;")
        .replace("\n", "&#10;")
        .replace("\t", "&#9;")
    )


def _format_attributes(attrs: Mapping[str, Any]) -> str:
    return "".join(f' {key}="{_attr(value)}"' for key, value in attrs.items() if value is not None)


def _indent(text: str, spaces: int = 2) -> str:
    prefix = " " * spaces
    return "\n".join(prefix + line if line else line for line in text.splitlines())


def _theme_brush(key: str) -> str:
    return "{ThemeResource " + key + "}"


def _brush_expr(value: str | None) -> str | None:
    """Turn a theme brush key, a markup expression, or a literal colour into XAML."""

    if value is None:
        return None
    text = str(value)
    if text.startswith(("{", "#")):
        return text
    if text.endswith("Brush"):
        return _theme_brush(text)
    return text


def _tone_key(tone: TextTone | str) -> str:
    """Accept a TextTone, a friendly role name, or an explicit WinUI brush key."""

    if isinstance(tone, TextTone):
        return tone.value
    text = str(tone).strip()
    try:
        return TextTone(text).value
    except ValueError:
        pass
    normalized = text.replace("-", "_").replace(" ", "_").upper()
    try:
        return TextTone[normalized].value
    except KeyError:
        pass
    if text.endswith("Brush"):
        return text
    raise ValueError(f"Unknown text tone {tone!r}")


_ALIGNMENTS = {
    "left": "Left",
    "center": "Center",
    "centre": "Center",
    "right": "Right",
    "top": "Top",
    "bottom": "Bottom",
    "stretch": "Stretch",
    "justify": "Justify",
}


def _alignment(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = _ALIGNMENTS.get(str(value).strip().lower())
    if normalized is None:
        raise ValueError(f"Unknown alignment {value!r}")
    return normalized


class EventKind(StrEnum):
    """Events that :class:`~pywinui3.window.FluentWindow` knows how to wire."""

    CLICK = "click"
    TOGGLE = "toggled"
    VALUE = "value_changed"
    TEXT = "text_changed"
    NAVIGATE = "selection_changed"
    CLOSED = "closed"


@dataclass(frozen=True, slots=True)
class Binding:
    """A named control and the Python callback that should receive its event."""

    name: str
    event: EventKind
    handler: Handler


@dataclass(slots=True)
class Rendered:
    """The XAML for one widget subtree plus the callbacks it needs."""

    xaml: str
    bindings: list[Binding] = field(default_factory=list)


def _iter_widgets(items: Sequence[Any]) -> list[Widget]:
    widgets: list[Widget] = []
    for item in items:
        if item is None:
            continue
        if isinstance(item, Widget):
            widgets.append(item)
        elif isinstance(item, (list, tuple)):
            widgets.extend(_iter_widgets(item))
        else:
            raise TypeError(f"Children must be Widget instances or nested lists, got {type(item).__name__}")
    return widgets


def _render_children(items: Sequence[Any]) -> tuple[str, list[Binding]]:
    parts: list[str] = []
    bindings: list[Binding] = []
    for widget in _iter_widgets(items):
        rendered = widget.render()
        parts.append(rendered.xaml)
        bindings.extend(rendered.bindings)
    return "\n".join(parts), bindings


def _wrap(tag: str, attrs: Mapping[str, Any], inner: str | None = None, bindings: Sequence[Binding] = ()) -> Rendered:
    attr_text = _format_attributes(attrs)
    if not inner:
        return Rendered(f"<{tag}{attr_text}/>", list(bindings))
    return Rendered(f"<{tag}{attr_text}>\n{_indent(inner)}\n</{tag}>", list(bindings))


class Widget:
    """Base class for every PyWinUI3 widget."""

    def __init__(
        self,
        *,
        margin: int | float | str | None = None,
        width: int | float | str | None = None,
        height: int | float | str | None = None,
        min_width: int | float | str | None = None,
        max_width: int | float | str | None = None,
        min_height: int | float | str | None = None,
        max_height: int | float | str | None = None,
        horizontal_alignment: str | None = None,
        vertical_alignment: str | None = None,
        name: str | None = None,
        visible: bool = True,
        **xaml_attrs: Any,
    ) -> None:
        self.name = name
        self._common: dict[str, Any] = {
            "Margin": margin,
            "Width": width,
            "Height": height,
            "MinWidth": min_width,
            "MaxWidth": max_width,
            "MinHeight": min_height,
            "MaxHeight": max_height,
            "HorizontalAlignment": _alignment(horizontal_alignment),
            "VerticalAlignment": _alignment(vertical_alignment),
        }
        if not visible:
            self._common["Visibility"] = "Collapsed"
        self._xaml_attrs = xaml_attrs

    def _common_attrs(self) -> dict[str, Any]:
        attrs: dict[str, Any] = {}
        if self.name:
            attrs["x:Name"] = self.name
        for key, value in self._common.items():
            if value is not None:
                attrs[key] = value
        # Advanced callers may pass real XAML property names (for example
        # CharacterSpacing="100"). They win over generated defaults.
        attrs.update(self._xaml_attrs)
        return attrs

    def render(self) -> Rendered:  # pragma: no cover - abstract method
        raise NotImplementedError

    def to_xaml(self) -> str:
        """Return this widget's XAML fragment (without XML namespace declarations)."""

        return self.render().xaml


def _heading(title: Any, subtitle: Any) -> Rendered | None:
    parts: list[Widget] = []
    if title is not None:
        parts.append(Text(title, Typography.SUBTITLE))
    if subtitle is not None:
        parts.append(Text(subtitle, Typography.BODY, TextTone.SECONDARY))
    if not parts:
        return None
    return VStack(*parts, spacing=4).render()


class Text(Widget):
    """A text block using a named step on the Fluent type ramp."""

    def __init__(
        self,
        text: Any,
        style: TypeStyle = Typography.BODY,
        tone: TextTone | str = TextTone.PRIMARY,
        *,
        wrap: bool = True,
        max_lines: int | None = None,
        text_alignment: str | None = None,
        selectable: bool = False,
        **layout: Any,
    ) -> None:
        super().__init__(**layout)
        if max_lines is not None and max_lines < 1:
            raise ValueError("max_lines must be at least 1")
        if max_lines is not None and not wrap:
            raise ValueError("max_lines requires wrap=True")
        self.text = str(text)
        self.style = style
        self._tone = _tone_key(tone)
        self.wrap = wrap
        self.max_lines = max_lines
        self.text_alignment = text_alignment
        self.selectable = selectable

    def render(self) -> Rendered:
        attrs = self._common_attrs()
        attrs.update(
            {
                "Text": self.text,
                "FontSize": self.style.size,
                "FontWeight": self.style.weight,
                "LineHeight": self.style.line_height,
                "TextWrapping": "Wrap" if self.wrap else "NoWrap",
                "Foreground": _theme_brush(self._tone),
            }
        )
        if self.max_lines is not None:
            attrs["MaxLines"] = self.max_lines
            attrs["TextTrimming"] = "CharacterEllipsis"
        if self.text_alignment is not None:
            attrs["TextAlignment"] = _alignment(self.text_alignment)
        if self.selectable:
            attrs["IsTextSelectionEnabled"] = True
        return Rendered(f"<TextBlock{_format_attributes(attrs)}/>")


def _font_icon_xaml(
    glyph: str, *, size: int | float = 16, tone: TextTone | str = TextTone.PRIMARY
) -> str:
    attrs = {
        "Glyph": glyph,
        "FontFamily": FONT_FAMILY,
        "FontSize": size,
        "Foreground": _theme_brush(_tone_key(tone)),
    }
    return f"<FontIcon{_format_attributes(attrs)}/>"


class Icon(Widget):
    """A standalone Fluent icon."""

    def __init__(
        self,
        name: IconName | str,
        *,
        size: int | float = 16,
        tone: TextTone | str = TextTone.PRIMARY,
        **layout: Any,
    ) -> None:
        super().__init__(**layout)
        self._glyph = resolve_icon(name)
        self.size = size
        self._tone = _tone_key(tone)

    def render(self) -> Rendered:
        attrs = self._common_attrs()
        attrs.update(
            {
                "Glyph": self._glyph,
                "FontFamily": FONT_FAMILY,
                "FontSize": self.size,
                "Foreground": _theme_brush(self._tone),
            }
        )
        return Rendered(f"<FontIcon{_format_attributes(attrs)}/>")


class _Stack(Widget):
    _orientation = "Vertical"
    _default_spacing: int | float | None = 12

    def __init__(
        self,
        *children: Any,
        spacing: int | float | None = None,
        padding: int | float | str | None = None,
        **layout: Any,
    ) -> None:
        super().__init__(**layout)
        self._children = children
        self.spacing = self._default_spacing if spacing is None else spacing
        self.padding = padding

    def render(self) -> Rendered:
        inner, bindings = _render_children(self._children)
        attrs = self._common_attrs()
        attrs["Orientation"] = self._orientation
        if self.spacing is not None:
            attrs["Spacing"] = self.spacing
        if self.padding is not None:
            attrs["Padding"] = self.padding
        return _wrap("StackPanel", attrs, inner, bindings)


class VStack(_Stack):
    """Vertical stack with a Fluent spacing rhythm (12 DIP by default)."""

    _orientation = "Vertical"


class HStack(_Stack):
    """Horizontal stack (8 DIP spacing by default)."""

    _orientation = "Horizontal"
    _default_spacing = 8


class GridItem:
    """Positioning metadata for a child of :class:`Grid`."""

    __slots__ = ("child", "row", "column", "row_span", "column_span")

    def __init__(
        self,
        child: Widget,
        *,
        row: int = 0,
        column: int = 0,
        row_span: int = 1,
        column_span: int = 1,
    ) -> None:
        if not isinstance(child, Widget):
            raise TypeError("GridItem.child must be a Widget")
        if row < 0 or column < 0:
            raise ValueError("row and column must be non-negative")
        if row_span < 1 or column_span < 1:
            raise ValueError("row_span and column_span must be at least 1")
        self.child = child
        self.row = row
        self.column = column
        self.row_span = row_span
        self.column_span = column_span


class Grid(Widget):
    """A two-dimensional Fluent layout grid.

    A bare child is placed at row 0, column 0. Wrap it in :class:`GridItem` for
    any other cell. Row and column definitions accept the usual XAML strings:
    ``"Auto"``, ``"*"``, ``"2*"`` or a numeric width.
    """

    def __init__(
        self,
        *children: Any,
        rows: Sequence[int | float | str] | None = None,
        columns: Sequence[int | float | str] | None = None,
        padding: int | float | str | None = None,
        row_spacing: int | float | None = None,
        column_spacing: int | float | None = None,
        spacing: int | float | None = None,
        **layout: Any,
    ) -> None:
        super().__init__(**layout)
        items: list[GridItem] = []

        def consume(values: Sequence[Any]) -> None:
            for value in values:
                if value is None:
                    continue
                if isinstance(value, GridItem):
                    items.append(value)
                elif isinstance(value, Widget):
                    items.append(GridItem(value))
                elif isinstance(value, (list, tuple)):
                    consume(value)
                else:
                    raise TypeError(
                        "Grid children must be Widget, GridItem, or nested lists; "
                        f"got {type(value).__name__}"
                    )

        consume(children)
        self.items = items
        needed_rows = max((item.row + item.row_span for item in items), default=0)
        needed_columns = max((item.column + item.column_span for item in items), default=0)
        self.rows = (
            ["Auto"] * needed_rows if rows is None else [self._definition(value) for value in rows]
        )
        self.columns = (
            ["Auto"] * needed_columns
            if columns is None
            else [self._definition(value) for value in columns]
        )
        if len(self.rows) < needed_rows:
            raise ValueError("rows needs at least one definition for every occupied row")
        if len(self.columns) < needed_columns:
            raise ValueError("columns needs at least one definition for every occupied column")
        self.padding = padding
        self.row_spacing = row_spacing if row_spacing is not None else spacing
        self.column_spacing = column_spacing if column_spacing is not None else spacing

    @staticmethod
    def _definition(value: int | float | str) -> int | float | str:
        return _num(value) if isinstance(value, (int, float)) else str(value)

    def render(self) -> Rendered:
        parts: list[str] = []
        bindings: list[Binding] = []
        if self.rows:
            defs = "\n".join(f'<RowDefinition Height="{_attr(height)}"/>' for height in self.rows)
            parts.append("<Grid.RowDefinitions>\n" + _indent(defs) + "\n</Grid.RowDefinitions>")
        if self.columns:
            defs = "\n".join(
                f'<ColumnDefinition Width="{_attr(width)}"/>' for width in self.columns
            )
            parts.append(
                "<Grid.ColumnDefinitions>\n" + _indent(defs) + "\n</Grid.ColumnDefinitions>"
            )
        for item in self.items:
            rendered = item.child.render()
            bindings.extend(rendered.bindings)
            position: dict[str, Any] = {}
            if item.row:
                position["Grid.Row"] = item.row
            if item.column:
                position["Grid.Column"] = item.column
            if item.row_span != 1:
                position["Grid.RowSpan"] = item.row_span
            if item.column_span != 1:
                position["Grid.ColumnSpan"] = item.column_span
            parts.append(
                f"<Grid{_format_attributes(position)}>\n{_indent(rendered.xaml)}\n</Grid>"
            )

        attrs = self._common_attrs()
        if self.padding is not None:
            attrs["Padding"] = self.padding
        if self.row_spacing is not None:
            attrs["RowSpacing"] = self.row_spacing
        if self.column_spacing is not None:
            attrs["ColumnSpacing"] = self.column_spacing
        return _wrap("Grid", attrs, "\n".join(parts), bindings)


class Card(Widget):
    """A rounded Fluent card with optional title and subtitle."""

    def __init__(
        self,
        *children: Any,
        title: Any = None,
        subtitle: Any = None,
        padding: int | float | str = 20,
        spacing: int | float = 12,
        corner_radius: int | float = RADIUS.medium,
        **layout: Any,
    ) -> None:
        super().__init__(**layout)
        self._children = children
        self.title = title
        self.subtitle = subtitle
        self.padding = padding
        self.spacing = spacing
        self.corner_radius = corner_radius

    def render(self) -> Rendered:
        parts: list[str] = []
        bindings: list[Binding] = []
        heading = _heading(self.title, self.subtitle)
        if heading is not None:
            parts.append(heading.xaml)
            bindings.extend(heading.bindings)
        body, body_bindings = _render_children(self._children)
        if body:
            parts.append(body)
            bindings.extend(body_bindings)
        inner: str | None = None
        if parts:
            stack_attrs = {"Spacing": self.spacing}
            inner = (
                f"<StackPanel{_format_attributes(stack_attrs)}>\n"
                f"{_indent(chr(10).join(parts))}\n</StackPanel>"
            )
        attrs = self._common_attrs()
        attrs.setdefault("Background", _theme_brush(BRUSHES.card))
        attrs.setdefault("BorderBrush", _theme_brush(BRUSHES.card_stroke))
        attrs.setdefault("BorderThickness", 1)
        attrs.setdefault("CornerRadius", self.corner_radius)
        attrs["Padding"] = self.padding
        return _wrap("Border", attrs, inner, bindings)


class Section(Widget):
    """A titled group of content without an enclosing card surface."""

    def __init__(
        self,
        *children: Any,
        title: Any = None,
        subtitle: Any = None,
        spacing: int | float = 12,
        **layout: Any,
    ) -> None:
        super().__init__(**layout)
        self._children = children
        self.title = title
        self.subtitle = subtitle
        self.spacing = spacing

    def render(self) -> Rendered:
        parts: list[str] = []
        bindings: list[Binding] = []
        heading = _heading(self.title, self.subtitle)
        if heading is not None:
            parts.append(heading.xaml)
            bindings.extend(heading.bindings)
        body, body_bindings = _render_children(self._children)
        if body:
            parts.append(body)
            bindings.extend(body_bindings)
        attrs = self._common_attrs()
        attrs["Orientation"] = "Vertical"
        attrs["Spacing"] = self.spacing
        return _wrap("StackPanel", attrs, "\n".join(parts), bindings)


class PageHeader(Widget):
    """A page title block with an eyebrow, description and optional actions."""

    def __init__(
        self,
        title: Any,
        description: Any = None,
        *,
        eyebrow: Any = None,
        actions: Sequence[Widget] | None = None,
        **layout: Any,
    ) -> None:
        super().__init__(**layout)
        self.title = title
        self.description = description
        self.eyebrow = eyebrow
        self.actions = tuple(actions or ())

    def render(self) -> Rendered:
        left_parts: list[str] = []
        bindings: list[Binding] = []
        if self.eyebrow is not None:
            eyebrow = Text(
                self.eyebrow,
                Typography.CAPTION,
                TextTone.ACCENT,
                CharacterSpacing=100,
            ).render()
            left_parts.append(eyebrow.xaml)
        title = Text(self.title, Typography.TITLE_LARGE).render()
        left_parts.append(title.xaml)
        if self.description is not None:
            description = Text(self.description, Typography.BODY, TextTone.SECONDARY).render()
            left_parts.append(description.xaml)
        left = (
            '<StackPanel Grid.Column="0" Spacing="6">\n'
            + _indent("\n".join(left_parts))
            + "\n</StackPanel>"
        )

        action_xaml, action_bindings = _render_children(self.actions)
        bindings.extend(action_bindings)
        right = ""
        if action_xaml:
            right = (
                '\n<StackPanel Grid.Column="1" Orientation="Horizontal" Spacing="8" '
                'VerticalAlignment="Bottom">\n'
                + _indent(action_xaml)
                + "\n</StackPanel>"
            )
        inner = (
            '<Grid.ColumnDefinitions>\n'
            '  <ColumnDefinition Width="*"/>\n'
            '  <ColumnDefinition Width="Auto"/>\n'
            "</Grid.ColumnDefinitions>\n"
            + left
            + right
        )
        attrs = self._common_attrs()
        attrs.setdefault("ColumnSpacing", 16)
        return _wrap("Grid", attrs, inner, bindings)


class Surface(Widget):
    """A low-level rounded Border for custom surfaces, swatches and containers."""

    def __init__(
        self,
        child: Widget | None = None,
        *,
        background: str | None = None,
        border_brush: str | None = None,
        border_thickness: int | float | str | None = None,
        corner_radius: int | float | None = None,
        padding: int | float | str | None = None,
        **layout: Any,
    ) -> None:
        super().__init__(**layout)
        if child is not None and not isinstance(child, Widget):
            raise TypeError("Surface.child must be a Widget or None")
        self.child = child
        self.background = background
        self.border_brush = border_brush
        self.border_thickness = border_thickness
        self.corner_radius = corner_radius
        self.padding = padding

    def render(self) -> Rendered:
        attrs = self._common_attrs()
        if self.background is not None:
            attrs.setdefault("Background", _brush_expr(self.background))
        if self.border_brush is not None:
            attrs.setdefault("BorderBrush", _brush_expr(self.border_brush))
        if self.border_thickness is not None:
            attrs.setdefault("BorderThickness", self.border_thickness)
        if self.corner_radius is not None:
            attrs.setdefault("CornerRadius", self.corner_radius)
        if self.padding is not None:
            attrs.setdefault("Padding", self.padding)
        if self.child is None:
            return _wrap("Border", attrs)
        rendered = self.child.render()
        return _wrap("Border", attrs, rendered.xaml, rendered.bindings)


class Raw(Widget):
    """An escape hatch for hand-written XAML fragments."""

    def __init__(self, xaml: str, *, bindings: Sequence[Binding] = ()) -> None:
        super().__init__()
        self._xaml = xaml
        self._bindings = list(bindings)

    def render(self) -> Rendered:
        return Rendered(self._xaml, list(self._bindings))


class ScrollPage(Widget):
    """A vertically scrolling page with consistent padding and spacing."""

    def __init__(
        self,
        *children: Any,
        padding: int | float | str = 32,
        spacing: int | float = 24,
        max_width: int | float | None = None,
        **layout: Any,
    ) -> None:
        super().__init__(**layout)
        self._children = children
        self.padding = padding
        self.spacing = spacing
        self.max_width = max_width

    def render(self) -> Rendered:
        inner, bindings = _render_children(self._children)
        if self.max_width is None:
            panel_attrs: dict[str, Any] = {
                "Orientation": "Vertical",
                "Spacing": self.spacing,
                "Padding": self.padding,
                "HorizontalAlignment": "Stretch",
            }
            page = _wrap("StackPanel", panel_attrs, inner, bindings)
        else:
            # A Grid gives the StackPanel a finite width first. Putting a
            # MaxWidth + Stretch StackPanel directly in a ScrollViewer can
            # right-align its measured width in current WinUI 3 versions.
            panel_attrs = {
                "Orientation": "Vertical",
                "Spacing": self.spacing,
                "MaxWidth": self.max_width,
                "HorizontalAlignment": "Stretch",
            }
            panel = _wrap("StackPanel", panel_attrs, inner, bindings)
            page = _wrap("Grid", {"Padding": self.padding, "HorizontalAlignment": "Stretch"}, panel.xaml, panel.bindings)
        attrs = self._common_attrs()
        attrs.setdefault("VerticalScrollBarVisibility", "Auto")
        attrs.setdefault("HorizontalScrollBarVisibility", "Disabled")
        attrs.setdefault("Background", "Transparent")
        return _wrap("ScrollViewer", attrs, page.xaml, page.bindings)


class ButtonVariant(StrEnum):
    STANDARD = "standard"
    ACCENT = "accent"
    SUBTLE = "subtle"


class Button(Widget):
    """A Fluent push button in standard, accent or subtle form."""

    def __init__(
        self,
        text: Any = "",
        *,
        variant: ButtonVariant | str = ButtonVariant.STANDARD,
        icon: IconName | str | None = None,
        on_click: Handler | None = None,
        tooltip: str | None = None,
        is_enabled: bool = True,
        name: str | None = None,
        **layout: Any,
    ) -> None:
        self.name = name or _auto_name("button")
        super().__init__(name=self.name, **layout)
        self.text = str(text)
        self.variant = ButtonVariant(variant)
        self.icon = icon
        self.tooltip = tooltip
        self.is_enabled = is_enabled
        self._bindings = (
            [Binding(self.name, EventKind.CLICK, on_click)] if on_click is not None else []
        )

    def render(self) -> Rendered:
        attrs = self._common_attrs()
        accent = self.variant is ButtonVariant.ACCENT
        if accent:
            attrs.setdefault("Style", "{StaticResource AccentButtonStyle}")
        elif self.variant is ButtonVariant.SUBTLE:
            attrs.setdefault("Background", "Transparent")
            attrs.setdefault("BorderThickness", 0)
        if not self.is_enabled:
            attrs["IsEnabled"] = False
        if self.tooltip:
            attrs["ToolTipService.ToolTip"] = self.tooltip
        if self.text:
            attrs["AutomationProperties.Name"] = self.text
        elif self.tooltip:
            attrs["AutomationProperties.Name"] = self.tooltip
        if self.icon is None:
            attrs["Content"] = self.text
            return Rendered(f"<Button{_format_attributes(attrs)}/>", list(self._bindings))

        glyph = resolve_icon(self.icon)
        content_parts: list[str] = []
        foreground = TextTone.ON_ACCENT if accent else TextTone.PRIMARY
        if glyph:
            content_parts.append(_font_icon_xaml(glyph, tone=foreground))
        if self.text:
            content_parts.append(
                f"<TextBlock{_format_attributes({'Text': self.text, 'Foreground': _theme_brush(foreground.value), 'VerticalAlignment': 'Center'})}/>"
            )
        inner = (
            f'<StackPanel Orientation="Horizontal" Spacing="8">\n{_indent(chr(10).join(content_parts))}\n</StackPanel>'
            if content_parts
            else ""
        )
        return _wrap("Button", attrs, inner, self._bindings)


class IconButton(Widget):
    """A compact icon-only button with an accessible tooltip."""

    def __init__(
        self,
        icon: IconName | str,
        *,
        on_click: Handler | None = None,
        tooltip: str | None = None,
        is_enabled: bool = True,
        icon_size: int | float = 16,
        name: str | None = None,
        **layout: Any,
    ) -> None:
        self.name = name or _auto_name("icon_button")
        super().__init__(name=self.name, **layout)
        self._glyph = resolve_icon(icon)
        self.tooltip = tooltip
        self.icon_size = icon_size
        self.is_enabled = is_enabled
        self._bindings = (
            [Binding(self.name, EventKind.CLICK, on_click)] if on_click is not None else []
        )

    def render(self) -> Rendered:
        attrs = self._common_attrs()
        attrs.setdefault("Width", 36)
        attrs.setdefault("Height", 36)
        attrs.setdefault("Padding", 8)
        attrs.setdefault("Background", "Transparent")
        attrs.setdefault("BorderThickness", 0)
        attrs.setdefault("CornerRadius", RADIUS.small)
        attrs.setdefault("HorizontalContentAlignment", "Center")
        attrs.setdefault("VerticalContentAlignment", "Center")
        if self.tooltip:
            attrs["ToolTipService.ToolTip"] = self.tooltip
            attrs["AutomationProperties.Name"] = self.tooltip
        if not self.is_enabled:
            attrs["IsEnabled"] = False
        inner = _font_icon_xaml(self._glyph, size=self.icon_size)
        return _wrap("Button", attrs, inner, self._bindings)


class ToggleSwitch(Widget):
    """A Fluent on/off switch."""

    def __init__(
        self,
        header: Any = None,
        *,
        is_on: bool = False,
        on_toggle: Handler | None = None,
        on_content: Any = None,
        off_content: Any = None,
        is_enabled: bool = True,
        name: str | None = None,
        **layout: Any,
    ) -> None:
        self.name = name or _auto_name("toggle_switch")
        super().__init__(name=self.name, **layout)
        self.header = header
        self.is_on = is_on
        self.on_content = on_content
        self.off_content = off_content
        self.is_enabled = is_enabled
        self._bindings = (
            [Binding(self.name, EventKind.TOGGLE, on_toggle)] if on_toggle is not None else []
        )

    def render(self) -> Rendered:
        attrs = self._common_attrs()
        attrs["IsOn"] = self.is_on
        if self.header is not None:
            attrs["Header"] = self.header
        if self.on_content is not None:
            attrs["OnContent"] = self.on_content
        if self.off_content is not None:
            attrs["OffContent"] = self.off_content
        if not self.is_enabled:
            attrs["IsEnabled"] = False
        return Rendered(f"<ToggleSwitch{_format_attributes(attrs)}/>", list(self._bindings))


class Slider(Widget):
    """A Fluent slider. ``on_change`` receives the new float value."""

    def __init__(
        self,
        *,
        minimum: float = 0,
        maximum: float = 100,
        value: float = 0,
        step_frequency: float = 1,
        header: Any = None,
        on_change: Handler | None = None,
        is_enabled: bool = True,
        name: str | None = None,
        **layout: Any,
    ) -> None:
        if maximum <= minimum:
            raise ValueError("maximum must be greater than minimum")
        if not (minimum <= value <= maximum):
            raise ValueError("value must be between minimum and maximum")
        if step_frequency <= 0:
            raise ValueError("step_frequency must be positive")
        self.name = name or _auto_name("slider")
        super().__init__(name=self.name, **layout)
        self.minimum = minimum
        self.maximum = maximum
        self.value = value
        self.step_frequency = step_frequency
        self.header = header
        self.is_enabled = is_enabled
        self._bindings = (
            [Binding(self.name, EventKind.VALUE, on_change)] if on_change is not None else []
        )

    def render(self) -> Rendered:
        attrs = self._common_attrs()
        attrs.update(
            {
                "Minimum": self.minimum,
                "Maximum": self.maximum,
                "Value": self.value,
                "StepFrequency": self.step_frequency,
                "IsThumbToolTipEnabled": True,
            }
        )
        if self.header is not None:
            attrs["Header"] = self.header
        if not self.is_enabled:
            attrs["IsEnabled"] = False
        return Rendered(f"<Slider{_format_attributes(attrs)}/>", list(self._bindings))


class TextBox(Widget):
    """A Fluent text input. ``on_change`` receives the current string."""

    def __init__(
        self,
        *,
        text: str = "",
        placeholder_text: str = "",
        header: Any = None,
        on_change: Handler | None = None,
        is_read_only: bool = False,
        multiline: bool = False,
        name: str | None = None,
        **layout: Any,
    ) -> None:
        self.name = name or _auto_name("text_box")
        super().__init__(name=self.name, **layout)
        self.text = text
        self.placeholder_text = placeholder_text
        self.header = header
        self.is_read_only = is_read_only
        self.multiline = multiline
        self._bindings = (
            [Binding(self.name, EventKind.TEXT, on_change)] if on_change is not None else []
        )

    def render(self) -> Rendered:
        attrs = self._common_attrs()
        attrs.update(
            {
                "Text": self.text,
                "PlaceholderText": self.placeholder_text,
                "IsReadOnly": self.is_read_only,
            }
        )
        if self.header is not None:
            attrs["Header"] = self.header
        if self.multiline:
            attrs["AcceptsReturn"] = True
            attrs["TextWrapping"] = "Wrap"
        return Rendered(f"<TextBox{_format_attributes(attrs)}/>", list(self._bindings))


class ProgressBar(Widget):
    """A determinate or indeterminate linear progress indicator."""

    def __init__(
        self,
        *,
        value: float = 0,
        maximum: float = 100,
        is_indeterminate: bool = False,
        name: str | None = None,
        **layout: Any,
    ) -> None:
        if maximum <= 0:
            raise ValueError("maximum must be positive")
        if not (0 <= value <= maximum):
            raise ValueError("value must be between 0 and maximum")
        self.name = name or _auto_name("progress_bar")
        super().__init__(name=self.name, **layout)
        self.value = value
        self.maximum = maximum
        self.is_indeterminate = is_indeterminate

    def render(self) -> Rendered:
        attrs = self._common_attrs()
        attrs.update(
            {"Minimum": 0, "Maximum": self.maximum, "Value": self.value}
        )
        if self.is_indeterminate:
            attrs["IsIndeterminate"] = True
        return Rendered(f"<ProgressBar{_format_attributes(attrs)}/>")


class ProgressRing(Widget):
    """A compact circular progress indicator."""

    def __init__(
        self,
        *,
        is_active: bool = True,
        width: int | float = 32,
        height: int | float = 32,
        name: str | None = None,
        **layout: Any,
    ) -> None:
        self.name = name or _auto_name("progress_ring")
        super().__init__(name=self.name, width=width, height=height, **layout)
        self.is_active = is_active

    def render(self) -> Rendered:
        attrs = self._common_attrs()
        attrs["IsActive"] = self.is_active
        return Rendered(f"<ProgressRing{_format_attributes(attrs)}/>")


class InfoBarSeverity(StrEnum):
    INFORMATIONAL = "Informational"
    SUCCESS = "Success"
    WARNING = "Warning"
    ERROR = "Error"

    @classmethod
    def _missing_(cls, value: object) -> InfoBarSeverity | None:
        if isinstance(value, str):
            normalized = value.strip().replace("-", "_").replace(" ", "_").lower()
            for member in cls:
                names = {
                    member.name.lower(),
                    member.value.lower(),
                    member.value.lower().replace(" ", "_"),
                }
                if normalized in names:
                    return member
        return None


class InfoBar(Widget):
    """An inline Fluent InfoBar message."""

    def __init__(
        self,
        title: Any,
        message: Any = "",
        *,
        severity: InfoBarSeverity | str = InfoBarSeverity.INFORMATIONAL,
        is_open: bool = True,
        is_closable: bool = False,
        on_close: Handler | None = None,
        name: str | None = None,
        **layout: Any,
    ) -> None:
        self.name = name or _auto_name("info_bar")
        super().__init__(name=self.name, **layout)
        self.title = str(title)
        self.message = str(message)
        self.severity = InfoBarSeverity(severity)
        self.is_open = is_open
        self.is_closable = is_closable
        self._bindings = (
            [Binding(self.name, EventKind.CLOSED, on_close)] if on_close is not None else []
        )

    def render(self) -> Rendered:
        attrs = self._common_attrs()
        attrs.update(
            {
                "Title": self.title,
                "Message": self.message,
                "Severity": self.severity,
                "IsOpen": self.is_open,
                "IsClosable": self.is_closable,
            }
        )
        return Rendered(f"<InfoBar{_format_attributes(attrs)}/>", list(self._bindings))


class BadgeTone(StrEnum):
    NEUTRAL = "neutral"
    ACCENT = "accent"
    SUCCESS = "success"
    WARNING = "warning"
    CRITICAL = "critical"


_BADGE_BRUSHES: dict[BadgeTone, tuple[str, str]] = {
    BadgeTone.NEUTRAL: (BRUSHES.control_secondary, BRUSHES.text_primary),
    BadgeTone.ACCENT: (BRUSHES.accent, BRUSHES.on_accent),
    BadgeTone.SUCCESS: (BRUSHES.success_background, BRUSHES.success),
    BadgeTone.WARNING: (BRUSHES.caution_background, BRUSHES.caution),
    BadgeTone.CRITICAL: (BRUSHES.critical_background, BRUSHES.critical),
}


class Badge(Widget):
    """A small status pill using Fluent semantic colours."""

    def __init__(
        self,
        text: Any,
        tone: BadgeTone | str = BadgeTone.NEUTRAL,
        *,
        name: str | None = None,
        **layout: Any,
    ) -> None:
        super().__init__(name=name, **layout)
        self.text = str(text)
        self.tone = BadgeTone(tone)

    def render(self) -> Rendered:
        background, foreground = _BADGE_BRUSHES[self.tone]
        attrs = self._common_attrs()
        attrs.setdefault("Background", _theme_brush(background))
        attrs.setdefault("CornerRadius", RADIUS.pill)
        attrs.setdefault("Padding", "8,2")
        attrs.setdefault("HorizontalAlignment", "Left")
        attrs.setdefault("VerticalAlignment", "Center")
        label_attrs = {
            "Text": self.text,
            "FontSize": 12,
            "FontWeight": "SemiBold",
            "Foreground": _theme_brush(foreground),
        }
        inner = f"<TextBlock{_format_attributes(label_attrs)}/>"
        return _wrap("Border", attrs, inner)


class Divider(Widget):
    """A hairline horizontal divider."""

    def __init__(self, **layout: Any) -> None:
        super().__init__(**layout)

    def render(self) -> Rendered:
        attrs = self._common_attrs()
        attrs.setdefault("Height", 1)
        attrs.setdefault("Background", _theme_brush(BRUSHES.divider))
        return Rendered(f"<Border{_format_attributes(attrs)}/>")


class Spacer(Widget):
    """An invisible fixed-size gap for special layouts."""

    def __init__(self, height: int | float = 8, *, width: int | float = 0, **layout: Any) -> None:
        super().__init__(width=width, height=height, **layout)

    def render(self) -> Rendered:
        attrs = self._common_attrs()
        attrs.setdefault("Background", "Transparent")
        return Rendered(f"<Border{_format_attributes(attrs)}/>")


class PaneDisplayMode(StrEnum):
    AUTO = "Auto"
    LEFT = "Left"
    LEFT_COMPACT = "LeftCompact"
    LEFT_MINIMAL = "LeftMinimal"
    TOP = "Top"

    @classmethod
    def _missing_(cls, value: object) -> PaneDisplayMode | None:
        if isinstance(value, str):
            normalized = value.strip().replace("-", "_").replace(" ", "_").lower()
            for member in cls:
                names = {
                    member.name.lower(),
                    member.value.lower(),
                    member.value.lower().replace(" ", "_"),
                }
                if normalized in names:
                    return member
        return None


@dataclass(frozen=True, slots=True)
class NavigationItem:
    """One destination in a :class:`NavigationView`."""

    tag: str
    label: str
    icon: IconName | str | None = None


class NavigationView(Widget):
    """The native WinUI NavigationView with declarative menu items."""

    def __init__(
        self,
        items: Sequence[NavigationItem],
        *,
        selected_tag: str | None = None,
        on_navigate: Handler | None = None,
        content: Widget | None = None,
        pane_footer: Widget | None = None,
        pane_title: str | None = None,
        header: Any = None,
        open_pane_length: float = 240,
        pane_display_mode: PaneDisplayMode | str = PaneDisplayMode.AUTO,
        is_settings_visible: bool = False,
        is_pane_open: bool | None = True,
        name: str | None = None,
        **layout: Any,
    ) -> None:
        self.name = name or _auto_name("navigation_view")
        super().__init__(name=self.name, **layout)
        self.items = tuple(items)
        for item in self.items:
            if not isinstance(item, NavigationItem):
                raise TypeError("NavigationView items must be NavigationItem instances")
        if selected_tag is not None and selected_tag not in {item.tag for item in self.items}:
            raise ValueError(f"selected_tag {selected_tag!r} is not one of the navigation items")
        self.selected_tag = selected_tag
        self.on_navigate = on_navigate
        self.content = content
        self.pane_footer = pane_footer
        self.pane_title = pane_title
        self.header = header
        self.open_pane_length = open_pane_length
        self.pane_display_mode = PaneDisplayMode(pane_display_mode)
        self.is_settings_visible = is_settings_visible
        self.is_pane_open = is_pane_open

    def render(self) -> Rendered:
        bindings: list[Binding] = []
        inner_parts: list[str] = []
        if self.items:
            item_lines: list[str] = []
            for item in self.items:
                item_attrs: dict[str, Any] = {"Content": item.label, "Tag": item.tag}
                if item.tag == self.selected_tag:
                    item_attrs["IsSelected"] = True
                if item.icon is not None:
                    glyph = resolve_icon(item.icon)
                    item_lines.append(
                        f"<NavigationViewItem{_format_attributes(item_attrs)}>\n"
                        "  <NavigationViewItem.Icon>\n"
                        f"    {_font_icon_xaml(glyph)}\n"
                        "  </NavigationViewItem.Icon>\n"
                        "</NavigationViewItem>"
                    )
                else:
                    item_lines.append(f"<NavigationViewItem{_format_attributes(item_attrs)}/>")
            inner_parts.append(
                "<NavigationView.MenuItems>\n"
                + _indent("\n".join(item_lines))
                + "\n</NavigationView.MenuItems>"
            )
        if self.pane_footer is not None:
            footer = self.pane_footer.render()
            bindings.extend(footer.bindings)
            inner_parts.append(
                "<NavigationView.PaneFooter>\n"
                + _indent(footer.xaml)
                + "\n</NavigationView.PaneFooter>"
            )
        if self.content is not None:
            if not isinstance(self.content, Widget):
                raise TypeError("NavigationView.content must be a Widget or None")
            body = self.content.render()
            bindings.extend(body.bindings)
            inner_parts.append(body.xaml)

        attrs = self._common_attrs()
        attrs.update(
            {
                "PaneDisplayMode": self.pane_display_mode,
                "OpenPaneLength": self.open_pane_length,
                "IsSettingsVisible": self.is_settings_visible,
                "IsBackButtonVisible": "Collapsed",
                "IsTitleBarAutoPaddingEnabled": False,
            }
        )
        if self.is_pane_open is not None:
            attrs["IsPaneOpen"] = self.is_pane_open
        if self.pane_title is not None:
            attrs["PaneTitle"] = self.pane_title
        if self.header is not None:
            attrs["Header"] = self.header
        if self.on_navigate is not None:
            bindings.append(Binding(self.name, EventKind.NAVIGATE, self.on_navigate))
        return _wrap("NavigationView", attrs, "\n".join(inner_parts), bindings)


__all__ = [
    "Badge",
    "BadgeTone",
    "Binding",
    "Button",
    "ButtonVariant",
    "Card",
    "Divider",
    "EventKind",
    "Grid",
    "GridItem",
    "HStack",
    "Icon",
    "IconButton",
    "InfoBar",
    "InfoBarSeverity",
    "NavigationItem",
    "NavigationView",
    "PageHeader",
    "PaneDisplayMode",
    "ProgressBar",
    "ProgressRing",
    "Raw",
    "Rendered",
    "ScrollPage",
    "Section",
    "Slider",
    "Spacer",
    "Surface",
    "TextBox",
    "Text",
    "ToggleSwitch",
    "VStack",
    "Widget",
]
