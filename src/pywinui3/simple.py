"""Tkinter-style simplified API for PyWinUI3.

The regular PyWinUI3 API describes a window as a tree of immutable widgets.
This module adds a small, stateful layer on top for users who prefer the
familiar Tkinter rhythm::

    from pywinui3.simple import Window, Label, Entry, Button

    win = Window("Hello", width=620, height=480)
    Label(win, "Hello, WinUI 3!", style="title").pack(pady=(0, 12))
    name = Entry(win, placeholder="输入名字").pack(fill="x")
    Button(win, "打招呼", accent=True,
           command=lambda: result.config(text=f"你好，{name.get()}！")).pack(pady=12)
    result = Label(win, "你好，世界！", style="subtitle").pack(fill="x")
    win.mainloop()

Widgets are created with a parent first, optionally placed with ``pack()`` or
``grid()``, and can be changed later with ``config()``, ``set()``, ``get()`` and
``insert()``.  The layer is intentionally a practical subset of Tkinter rather
than a drop-in replacement.
"""

from __future__ import annotations

import itertools
import math
import re
from collections.abc import Callable
from contextlib import suppress
from datetime import timedelta
from typing import Any

from winrt.microsoft.ui.xaml.controls import Button as _NativeButton
from winrt.microsoft.ui.xaml.controls import ProgressBar as _NativeProgressBar
from winrt.microsoft.ui.xaml.controls import Slider as _NativeSlider
from winrt.microsoft.ui.xaml.controls import TextBox as _NativeTextBox
from winrt.microsoft.ui.xaml.controls import ToggleSwitch as _NativeToggleSwitch
from winrt.system import box_string

from .app import FluentApp
from .components import Button as _CoreButton
from .components import (
    ButtonVariant,
    Card,
    Divider,
    Grid,
    GridItem,
    HStack,
    ScrollPage,
    Surface,
    VStack,
    Widget,
    _tone_key,
)
from .components import ProgressBar as _CoreProgressBar
from .components import Slider as _CoreSlider
from .components import Text as _CoreText
from .components import TextBox as _CoreTextBox
from .components import ToggleSwitch as _CoreToggleSwitch
from .theme import Backdrop, Theme
from .tokens import TypeStyle, Typography
from .window import FluentWindow

__all__ = [
    "Button",
    "CheckBox",
    "Checkbutton",
    "Entry",
    "Frame",
    "Label",
    "LayoutError",
    "ProgressBar",
    "Progressbar",
    "Scale",
    "Separator",
    "TextArea",
    "Tk",
    "Window",
]


class LayoutError(RuntimeError):
    """Raised when one container mixes incompatible Tkinter-style geometry managers."""


_simple_name_counter = itertools.count(1)


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _fmt_number(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return f"{float(value):.6g}"


def _normalize_input_text(value: Any) -> str:
    # WinUI TextBox reports embedded line breaks as '\r'. Keep Python's state
    # in the conventional '\n' form so get() is consistent before and after
    # the user edits a multi-line box.
    return str(value).replace("\r\n", "\n").replace("\r", "\n")


def _validate_pad(value: Any, name: str) -> tuple[float, float]:
    if _is_number(value):
        first = second = float(value)
    elif (
        isinstance(value, (tuple, list))
        and len(value) == 2
        and all(_is_number(item) for item in value)
    ):
        first, second = float(value[0]), float(value[1])
    else:
        raise ValueError(f"{name} must be a number or a pair of numbers")
    if first < 0 or second < 0:
        raise ValueError(f"{name} cannot be negative")
    return first, second


def _margin(padx: tuple[float, float], pady: tuple[float, float]) -> str | None:
    left, right = padx
    top, bottom = pady
    if not any((left, top, right, bottom)):
        return None
    return f"{_fmt_number(left)},{_fmt_number(top)},{_fmt_number(right)},{_fmt_number(bottom)}"


def _clear_common(widget: Widget, key: str) -> None:
    widget._common[key] = None
    widget._xaml_attrs.pop(key, None)


def _apply_common(
    widget: Widget,
    *,
    horizontal: str | None = None,
    vertical: str | None = None,
    margin: str | None = None,
    clear_width: bool = False,
    clear_height: bool = False,
) -> None:
    if horizontal is not None:
        widget._common["HorizontalAlignment"] = horizontal
    if vertical is not None:
        widget._common["VerticalAlignment"] = vertical
    if margin is not None:
        widget._common["Margin"] = margin
    if clear_width:
        _clear_common(widget, "Width")
    if clear_height:
        _clear_common(widget, "Height")


def _normalize_pack(side: str, fill: str | None, padx: Any, pady: Any) -> dict[str, Any]:
    normalized_side = str(side).strip().lower()
    if normalized_side not in ("top", "left"):
        raise ValueError("pack side only supports 'top' and 'left'; use grid() for other layouts")
    normalized_fill = "" if fill is None else str(fill).strip().lower()
    if normalized_fill in ("none", "both"):
        normalized_fill = "" if normalized_fill == "none" else "both"
    if normalized_fill not in ("", "x", "y", "both"):
        raise ValueError("fill must be 'none', 'x', 'y' or 'both'")
    if normalized_fill == "both":
        # Internally 'both' is the same as having both letters.
        normalized_fill = "xy"
    return {
        "side": normalized_side,
        "fill": normalized_fill,
        "padx": _validate_pad(padx, "padx"),
        "pady": _validate_pad(pady, "pady"),
    }


def _normalize_grid(
    row: Any,
    column: Any,
    rowspan: Any,
    columnspan: Any,
    sticky: Any,
    padx: Any,
    pady: Any,
) -> dict[str, Any]:
    for name, value in (("row", row), ("column", column)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"{name} must be a non-negative integer")
    for name, value in (("rowspan", rowspan), ("columnspan", columnspan)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    normalized_sticky = str(sticky or "").strip().lower().replace(" ", "")
    if any(letter not in "nesw" for letter in normalized_sticky):
        raise ValueError("sticky only supports the letters n, s, e and w")
    return {
        "row": row,
        "column": column,
        "rowspan": rowspan,
        "columnspan": columnspan,
        "sticky": normalized_sticky,
        "padx": _validate_pad(padx, "padx"),
        "pady": _validate_pad(pady, "pady"),
    }


def _apply_pack_layout(
    widget: Widget,
    options: dict[str, Any],
    *,
    horizontal: bool,
    prefer_fill_x: bool,
) -> None:
    fill = options["fill"]
    margin = _margin(options["padx"], options["pady"])
    if horizontal:
        _apply_common(
            widget,
            horizontal="Stretch" if "x" in fill else None,
            vertical="Stretch" if "y" in fill else "Center",
            margin=margin,
            clear_width="x" in fill,
            clear_height="y" in fill,
        )
        return
    if not fill and prefer_fill_x:
        fill = "x"
    _apply_common(
        widget,
        horizontal="Stretch" if "x" in fill else "Left",
        vertical="Stretch" if "y" in fill else None,
        margin=margin,
        clear_width="x" in fill,
        clear_height="y" in fill,
    )


def _apply_grid_layout(widget: Widget, options: dict[str, Any], *, prefer_fill_x: bool) -> None:
    sticky = options["sticky"]
    if not sticky and prefer_fill_x:
        sticky = "we"
    horizontal_letters = [letter for letter in sticky if letter in "ew"]
    vertical_letters = [letter for letter in sticky if letter in "ns"]
    if "e" in horizontal_letters and "w" in horizontal_letters:
        horizontal = "Stretch"
    elif "w" in horizontal_letters:
        horizontal = "Left"
    elif "e" in horizontal_letters:
        horizontal = "Right"
    else:
        horizontal = "Center"
    if "n" in vertical_letters and "s" in vertical_letters:
        vertical = "Stretch"
    elif "n" in vertical_letters:
        vertical = "Top"
    elif "s" in vertical_letters:
        vertical = "Bottom"
    else:
        vertical = "Center"
    _apply_common(
        widget,
        horizontal=horizontal,
        vertical=vertical,
        margin=_margin(options["padx"], options["pady"]),
        clear_width=horizontal == "Stretch",
        clear_height=vertical == "Stretch",
    )


def _bind_subtree(owner: Any, fluent_window: FluentWindow) -> None:
    for child in list(owner._container.children):
        if child._placement is None:
            child._fluent_window = None
            continue
        child._fluent_window = fluent_window
        if isinstance(child, Frame):
            _bind_subtree(child, fluent_window)


class _ContainerState:
    """Shared pack/grid bookkeeping for Window and Frame."""

    def __init__(self, owner: Any, spacing: int | float) -> None:
        if not _is_number(spacing) or spacing < 0:
            raise ValueError("spacing must be a non-negative number")
        self.owner = owner
        self.spacing = spacing
        self.children: list[_SimpleWidget] = []
        self.mode: str | None = None
        self.column_weights: dict[int, int] = {}
        self.row_weights: dict[int, int] = {}
        self._order = itertools.count(1)

    def register(self, child: _SimpleWidget) -> None:
        self.children.append(child)

    def remove(self, child: _SimpleWidget) -> None:
        if child in self.children:
            self.children.remove(child)
        if not any(item._placement is not None for item in self.children):
            self.mode = None

    def place(self, child: _SimpleWidget, mode: str, options: dict[str, Any]) -> None:
        if self.mode is not None and self.mode != mode:
            raise LayoutError(
                "This container already uses pack(); use only pack() or only grid() "
                "for its direct children."
            )
        if child._placement is not None and child._placement[0] != mode:
            raise LayoutError("A widget cannot be managed by both pack() and grid().")
        self.mode = mode
        child._placement = (mode, dict(options))
        child._order = next(self._order)

    def clear(self) -> None:
        for child in self.children:
            child._placement = None
            child._fluent_window = None
        self.children.clear()
        self.mode = None

    def set_weight(self, kind: str, index: Any, weight: Any) -> None:
        if not isinstance(weight, int) or isinstance(weight, bool) or weight < 0:
            raise ValueError("weight must be a non-negative integer")
        indices: list[Any] = list(index) if isinstance(index, (tuple, list, set)) else [index]
        normalized: list[int] = []
        for value in indices:
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError("row/column index must be a non-negative integer")
            normalized.append(value)
        weights = self.column_weights if kind == "column" else self.row_weights
        for value in normalized:
            if weight:
                weights[value] = weight
            else:
                weights.pop(value, None)

    def render(self) -> Widget | None:
        placed = [child for child in self.children if child._placement is not None]
        if not placed:
            return None
        if self.mode == "grid":
            return self._render_grid(placed)
        return self._render_pack(sorted(placed, key=lambda child: child._order))

    def _render_pack(self, placed: list[_SimpleWidget]) -> Widget:
        blocks: list[tuple[str, Any]] = []
        row: list[_SimpleWidget] = []
        for child in placed:
            options = child._placement[1]
            if options["side"] == "left":
                row.append(child)
            else:
                if row:
                    blocks.append(("row", row))
                    row = []
                blocks.append(("top", child))
        if row:
            blocks.append(("row", row))

        widgets: list[Widget] = []
        for kind, payload in blocks:
            if kind == "row":
                row_widgets: list[Widget] = []
                for child in payload:
                    built = child._build()
                    _apply_pack_layout(
                        built,
                        child._placement[1],
                        horizontal=True,
                        prefer_fill_x=child._prefer_fill_x,
                    )
                    row_widgets.append(built)
                widgets.append(HStack(*row_widgets, spacing=self.spacing))
            else:
                child = payload
                built = child._build()
                _apply_pack_layout(
                    built,
                    child._placement[1],
                    horizontal=False,
                    prefer_fill_x=child._prefer_fill_x,
                )
                widgets.append(built)
        return VStack(*widgets, spacing=self.spacing)

    @staticmethod
    def _grid_definition(weight: int) -> str:
        if weight == 0:
            return "Auto"
        return "*" if weight == 1 else f"{weight}*"

    def _render_grid(self, placed: list[_SimpleWidget]) -> Widget:
        items: list[GridItem] = []
        row_count = 0
        column_count = 0
        for child in sorted(placed, key=lambda item: item._order):
            options = child._placement[1]
            built = child._build()
            _apply_grid_layout(built, options, prefer_fill_x=child._prefer_fill_x)
            items.append(
                GridItem(
                    built,
                    row=options["row"],
                    column=options["column"],
                    row_span=options["rowspan"],
                    column_span=options["columnspan"],
                )
            )
            row_count = max(row_count, options["row"] + options["rowspan"])
            column_count = max(column_count, options["column"] + options["columnspan"])
        rows = [self._grid_definition(self.row_weights.get(i, 0)) for i in range(row_count)]
        columns = [
            self._grid_definition(self.column_weights.get(i, 0)) for i in range(column_count)
        ]
        return Grid(
            *items,
            rows=rows,
            columns=columns,
            row_spacing=self.spacing,
            column_spacing=self.spacing,
        )


class _SimpleWidget:
    """Common state and geometry methods for the Tkinter-style widgets."""

    _prefer_fill_x = False

    def __init__(self, parent: Any, *, name: str | None = None) -> None:
        if not isinstance(parent, (Window, Frame)):
            raise TypeError("parent must be a Window or Frame")
        self.parent = parent
        self._root: Window = parent._root
        self._name = str(name) if name is not None else f"pywin_simple_{next(_simple_name_counter)}"
        self.name = self._name
        self._placement: tuple[str, dict[str, Any]] | None = None
        self._order = 0
        self._fluent_window: FluentWindow | None = None
        parent._container.register(self)

    # ---------------------------------------------------------------- geometry
    def pack(
        self,
        *,
        side: str = "top",
        fill: str | None = "none",
        padx: Any = 0,
        pady: Any = 0,
    ) -> _SimpleWidget:
        """Place this widget using a small Tkinter-like pack subset.

        Use ``side="top"`` (the default) to stack vertically, or
        ``side="left"`` for a horizontal row with following left-packed
        siblings. ``fill`` can be ``"none"``, ``"x"``, ``"y"`` or ``"both"``.
        """

        options = _normalize_pack(side, fill, padx, pady)
        self.parent._container.place(self, "pack", options)
        self._root._request_refresh()
        return self

    def grid(
        self,
        *,
        row: int = 0,
        column: int = 0,
        rowspan: int = 1,
        columnspan: int = 1,
        sticky: str = "",
        padx: Any = 0,
        pady: Any = 0,
    ) -> _SimpleWidget:
        """Place this widget in a grid cell (Tkinter-style ``sticky`` letters)."""

        options = _normalize_grid(row, column, rowspan, columnspan, sticky, padx, pady)
        self.parent._container.place(self, "grid", options)
        self._root._request_refresh()
        return self

    def destroy(self) -> None:
        """Remove this widget from its parent and refresh a running window."""

        self.parent._container.remove(self)
        self._placement = None
        self._fluent_window = None
        self._root._request_refresh()

    # ---------------------------------------------------------------- updates
    def config(self, **options: Any) -> None:
        """Update supported options, like Tkinter's ``widget.config(...)``."""

        if not options:
            return
        needs_refresh = self._set_options(options)
        window = self._fluent_window
        if window is None:
            return
        if needs_refresh:
            self._root._request_refresh()
        else:
            self._apply_live(options)

    configure = config

    def cget(self, option: str) -> Any:
        """Return the current value of one supported option."""

        return self._get_option(option)

    def _request_refresh(self) -> None:
        self._root._request_refresh()

    def _build(self) -> Widget:  # pragma: no cover - abstract method
        raise NotImplementedError

    def _set_options(self, options: dict[str, Any]) -> bool:  # pragma: no cover - abstract
        raise NotImplementedError

    def _apply_live(self, options: dict[str, Any]) -> None:  # pragma: no cover - default
        return

    def _get_option(self, option: str) -> Any:  # pragma: no cover - abstract
        raise NotImplementedError

    def _unknown_option(self, option: str, allowed: tuple[str, ...]) -> ValueError:
        return ValueError(
            f"Unknown option {option!r} for {type(self).__name__}; "
            f"supported options: {', '.join(allowed)}"
        )

    def _native_control(self, control_type: Any) -> Any:
        if self._fluent_window is None:
            raise RuntimeError("The window is not running.")
        return self._fluent_window.find(self._name).as_(control_type)


class Window:
    """A Tkinter-like top-level window that hosts native WinUI 3 controls.

    ``Window`` is the ``Tk()`` equivalent. Create child widgets with this
    window (or a :class:`Frame`) as their first argument, place them with
    ``pack()`` / ``grid()``, then call :meth:`mainloop`.
    """

    def __init__(
        self,
        title: str = "PyWinUI3",
        width: int = 760,
        height: int = 560,
        *,
        theme: Theme | str = Theme.SYSTEM,
        backdrop: Backdrop | str = Backdrop.MICA,
        padding: int | float | str = 28,
        spacing: int | float = 12,
        brand_mark: str = "P",
        custom_title_bar: bool = True,
        center: bool = True,
        on_error: Callable[[BaseException], None] | None = None,
        on_closed: Callable[[], None] | None = None,
    ) -> None:
        if not isinstance(width, int) or isinstance(width, bool) or width < 200:
            raise ValueError("width must be an integer of at least 200")
        if not isinstance(height, int) or isinstance(height, bool) or height < 150:
            raise ValueError("height must be an integer of at least 150")
        self._title = str(title)
        self._width = width
        self._height = height
        self._theme = Theme(theme)
        self._backdrop = Backdrop(backdrop)
        self._padding = padding
        self._spacing = spacing
        self._brand_mark = brand_mark
        self._custom_title_bar = bool(custom_title_bar)
        self._center = bool(center)
        self._on_error = on_error
        self._on_closed = on_closed
        self._root = self
        self._container = _ContainerState(self, spacing)
        self._fluent_window: FluentWindow | None = None
        self._app: _SimpleApp | None = None
        self._started = False
        self._destroyed = False
        self._after_queue: list[tuple[int, int, Callable[[], Any]]] = []
        self._after_tokens = itertools.count(1)
        self._timers: dict[int, Any] = {}

    @property
    def children(self) -> tuple[_SimpleWidget, ...]:
        """Direct child widgets in creation order."""

        return tuple(self._container.children)

    @property
    def fluent_window(self) -> FluentWindow | None:
        """The underlying :class:`FluentWindow` once the window is running."""

        return self._fluent_window

    # ---------------------------------------------------------------- Tk-like window methods
    def title(self, text: str | None = None) -> str | None:
        """Get or set the window title, like ``root.title(...)``."""

        if text is None:
            return self._title
        self._title = str(text)
        if self._fluent_window is not None:
            self._fluent_window.title = self._title
        return None

    def geometry(self, value: str | None = None) -> str | None:
        """Get or set the window size in logical pixels, e.g. ``"800x600"``."""

        if value is None:
            return f"{self._width}x{self._height}"
        match = re.fullmatch(r"\s*(\d+)\s*[xX]\s*(\d+)\s*", str(value))
        if match is None:
            raise ValueError("geometry only supports 'WIDTHxHEIGHT', for example '800x600'")
        width, height = int(match.group(1)), int(match.group(2))
        if width < 200 or height < 150:
            raise ValueError("geometry width must be at least 200 and height at least 150")
        self._width, self._height = width, height
        if self._fluent_window is not None:
            self._fluent_window._width = width
            self._fluent_window._height = height
            self._fluent_window._configure_app_window()
        return None

    def set_theme(self, theme: Theme | str) -> Window:
        """Switch light/dark/system appearance for the whole window."""

        self._theme = Theme(theme)
        if self._fluent_window is not None:
            self._fluent_window.set_theme(self._theme)
        return self

    def set_backdrop(self, backdrop: Backdrop | str) -> Window:
        """Switch the window backdrop (Mica, Acrylic, solid, ...)."""

        self._backdrop = Backdrop(backdrop)
        if self._fluent_window is not None:
            self._fluent_window.set_backdrop(self._backdrop)
        return self

    def columnconfigure(self, index: Any, weight: int = 0) -> None:
        """Give one or more grid columns stretch weight, like Tkinter."""

        self._container.set_weight("column", index, weight)
        self._request_refresh()

    def rowconfigure(self, index: Any, weight: int = 0) -> None:
        """Give one or more grid rows stretch weight, like Tkinter."""

        self._container.set_weight("row", index, weight)
        self._request_refresh()

    def after(self, milliseconds: int, callback: Callable[[], Any]) -> int:
        """Schedule a one-shot callback on the UI thread after a delay."""

        if not _is_number(milliseconds) or milliseconds < 0:
            raise ValueError("milliseconds must be a non-negative number")
        token = next(self._after_tokens)
        if self._fluent_window is None:
            self._after_queue.append((token, int(milliseconds), callback))
        else:
            self._schedule_after(token, int(milliseconds), callback)
        return token

    def after_cancel(self, token: int) -> None:
        """Cancel a callback previously scheduled with :meth:`after`."""

        timer = self._timers.pop(token, None)
        if timer is not None:
            with suppress(Exception):
                timer.stop()
        self._after_queue = [item for item in self._after_queue if item[0] != token]

    def mainloop(self) -> int:
        """Open the window and block until it closes."""

        if self._started:
            raise RuntimeError("Window.mainloop() can only be called once per instance.")
        if self._destroyed:
            return 0
        self._started = True
        self._app = _SimpleApp(self)
        try:
            return self._app.run()
        finally:
            self._timers.clear()

    run = mainloop

    def destroy(self) -> None:
        """Close a running window (or cancel a window that has not opened yet)."""

        self._destroyed = True
        if self._fluent_window is not None:
            self._fluent_window.close()

    # ---------------------------------------------------------------- internals
    def _build_root(self) -> Widget:
        layout = self._container.render()
        if layout is None:
            layout = VStack(spacing=0)
        return ScrollPage(layout, padding=self._padding, spacing=0)

    def _request_refresh(self) -> None:
        window = self._fluent_window
        if window is None:
            return
        window.set_content(self._build_root())
        _bind_subtree(self, window)

    def _on_window_ready(self, window: FluentWindow) -> None:
        self._fluent_window = window
        _bind_subtree(self, window)
        queued, self._after_queue = self._after_queue, []
        for token, milliseconds, callback in queued:
            self._schedule_after(token, milliseconds, callback)

    def _schedule_after(self, token: int, milliseconds: int, callback: Callable[[], Any]) -> None:
        window = self._fluent_window
        if window is None:
            return
        timer = window.native.dispatcher_queue.create_timer()
        timer.interval = timedelta(milliseconds=milliseconds)
        timer.is_repeating = False
        self._timers[token] = timer

        def tick(_sender: Any, _args: Any) -> None:
            self._timers.pop(token, None)
            with suppress(Exception):
                timer.stop()
            window._dispatch(callback)

        timer.add_tick(tick)
        timer.start()

    def _handle_closed(self) -> None:
        if self._on_closed is not None:
            self._on_closed()


class _SimpleApp(FluentApp):
    def __init__(self, owner: Window) -> None:
        self._owner = owner
        super().__init__(
            title=owner._title,
            width=owner._width,
            height=owner._height,
            theme=owner._theme,
            backdrop=owner._backdrop,
            custom_title_bar=owner._custom_title_bar,
            brand_mark=owner._brand_mark,
            center=owner._center,
            on_error=owner._on_error,
            on_closed=owner._handle_closed,
            on_ready=self._ready,
        )

    def build(self, window: FluentWindow) -> Widget:
        return self._owner._build_root()

    def _ready(self, window: FluentWindow) -> None:
        self._owner._on_window_ready(window)


class Frame(_SimpleWidget):
    """A Tkinter-like container; may hold its own packed or gridded children."""

    _prefer_fill_x = True

    def __init__(
        self,
        parent: Any,
        *,
        title: str | None = None,
        border: bool = True,
        padding: int | float | str = 16,
        spacing: int | float = 10,
        name: str | None = None,
    ) -> None:
        super().__init__(parent, name=name)
        self._container = _ContainerState(self, spacing)
        self._title = None if title is None else str(title)
        self._border = bool(border)
        self._padding = padding
        self._spacing = spacing

    @property
    def children(self) -> tuple[_SimpleWidget, ...]:
        """Direct children in creation order."""

        return tuple(self._container.children)

    def clear(self) -> None:
        """Remove all direct children and refresh a running window once."""

        self._container.clear()
        self._request_refresh()

    def columnconfigure(self, index: Any, weight: int = 0) -> None:
        self._container.set_weight("column", index, weight)
        self._request_refresh()

    def rowconfigure(self, index: Any, weight: int = 0) -> None:
        self._container.set_weight("row", index, weight)
        self._request_refresh()

    def _build(self) -> Widget:
        inner = self._container.render()
        if inner is None:
            inner = VStack(spacing=0)
        if self._border:
            return Card(inner, title=self._title, padding=self._padding, spacing=self._spacing)
        if self._title is not None:
            header = _CoreText(self._title, Typography.SUBTITLE)
            inner = VStack(header, inner, spacing=6)
        return Surface(inner, padding=self._padding)

    def _set_options(self, options: dict[str, Any]) -> bool:
        allowed = ("title", "border", "padding", "spacing")
        for key in options:
            if key not in allowed:
                raise self._unknown_option(key, allowed)
        if "spacing" in options:
            spacing = options["spacing"]
            if not _is_number(spacing) or spacing < 0:
                raise ValueError("spacing must be a non-negative number")
        for key in ("title", "border", "padding", "spacing"):
            if key not in options:
                continue
            value = options[key]
            if key == "title":
                self._title = None if value is None else str(value)
            elif key == "border":
                self._border = bool(value)
            else:
                setattr(self, f"_{key}", value)
        self._container.spacing = self._spacing
        return True

    def _get_option(self, option: str) -> Any:
        allowed = ("title", "border", "padding", "spacing")
        if option not in allowed:
            raise self._unknown_option(option, allowed)
        return getattr(self, f"_{option}")


_LABEL_STYLES: dict[str, TypeStyle] = {
    "display": Typography.DISPLAY,
    "title_large": Typography.TITLE_LARGE,
    "title": Typography.TITLE,
    "subtitle": Typography.SUBTITLE,
    "body_strong": Typography.BODY_STRONG,
    "body": Typography.BODY,
    "caption": Typography.CAPTION,
}


def _normalize_label_style(value: Any) -> str:
    key = str(value).strip().lower().replace("-", "_").replace(" ", "_")
    if key not in _LABEL_STYLES:
        raise ValueError(
            "style must be one of: display, title_large, title, subtitle, "
            "body_strong, body, caption"
        )
    return key


def _normalize_state(value: Any, *, readonly: bool = False) -> str:
    text = str(value).strip().lower()
    allowed = ("normal", "disabled", "readonly") if readonly else ("normal", "disabled")
    if text not in allowed:
        raise ValueError(f"state must be one of: {', '.join(allowed)}")
    return text


class Label(_SimpleWidget):
    """A text label; supports ``config(text=...)`` for live updates."""

    def __init__(
        self,
        parent: Any,
        text: Any = "",
        *,
        style: str = "body",
        size: int | float | None = None,
        bold: bool | None = None,
        color: Any = "primary",
        wrap: bool = True,
        name: str | None = None,
    ) -> None:
        super().__init__(parent, name=name)
        if size is not None and (not _is_number(size) or size <= 0):
            raise ValueError("size must be a positive number")
        if bold is not None and not isinstance(bold, bool):
            raise ValueError("bold must be True, False or None")
        _tone_key(color)
        self._text = str(text)
        self._style = _normalize_label_style(style)
        self._size = None if size is None else float(size)
        self._bold = bold
        self._color = color
        self._wrap = bool(wrap)

    def _type_style(self) -> TypeStyle:
        base = _LABEL_STYLES[self._style]
        if self._size is None and self._bold is None:
            return base
        size = base.size if self._size is None else self._size
        weight = base.weight if self._bold is None else ("SemiBold" if self._bold else "Normal")
        ratio = base.line_height / base.size
        return TypeStyle("Custom", size, round(size * ratio, 2), weight)

    def _build(self) -> Widget:
        return _CoreText(
            self._text,
            self._type_style(),
            self._color,
            wrap=self._wrap,
            name=self._name,
        )

    def _set_options(self, options: dict[str, Any]) -> bool:
        allowed = ("text", "style", "size", "bold", "color", "wrap")
        for key in options:
            if key not in allowed:
                raise self._unknown_option(key, allowed)
        new_style = self._style
        new_size = self._size
        new_bold = self._bold
        new_color = self._color
        new_wrap = self._wrap
        if "style" in options:
            new_style = _normalize_label_style(options["style"])
        if "size" in options:
            value = options["size"]
            if value is not None and (not _is_number(value) or value <= 0):
                raise ValueError("size must be a positive number or None")
            new_size = None if value is None else float(value)
        if "bold" in options:
            value = options["bold"]
            if value is not None and not isinstance(value, bool):
                raise ValueError("bold must be True, False or None")
            new_bold = value
        if "color" in options:
            _tone_key(options["color"])
            new_color = options["color"]
        if "wrap" in options:
            new_wrap = bool(options["wrap"])
        refresh = any(key in options for key in ("style", "size", "bold", "color", "wrap"))
        if "text" in options:
            self._text = str(options["text"])
        self._style, self._size, self._bold = new_style, new_size, new_bold
        self._color, self._wrap = new_color, new_wrap
        return refresh

    def _apply_live(self, options: dict[str, Any]) -> None:
        if "text" in options and self._fluent_window is not None:
            self._fluent_window.set_text(self._name, self._text)

    def _get_option(self, option: str) -> Any:
        allowed = ("text", "style", "size", "bold", "color", "wrap")
        if option not in allowed:
            raise self._unknown_option(option, allowed)
        return getattr(self, f"_{option}")


class Button(_SimpleWidget):
    """A push button, with Tkinter-style ``command`` and ``invoke()``."""

    def __init__(
        self,
        parent: Any,
        text: Any = "",
        command: Callable[[], Any] | None = None,
        *,
        accent: bool = False,
        flat: bool = False,
        state: str = "normal",
        name: str | None = None,
    ) -> None:
        super().__init__(parent, name=name)
        if command is not None and not callable(command):
            raise TypeError("command must be callable or None")
        self._text = str(text)
        self._command = command
        self._accent = bool(accent)
        self._flat = bool(flat)
        self._state = _normalize_state(state)

    def _build(self) -> Widget:
        variant = (
            ButtonVariant.ACCENT
            if self._accent
            else ButtonVariant.SUBTLE
            if self._flat
            else ButtonVariant.STANDARD
        )
        return _CoreButton(
            self._text,
            variant=variant,
            on_click=self._handle_click,
            is_enabled=self._state == "normal",
            name=self._name,
        )

    def _handle_click(self) -> Any:
        if self._command is not None:
            return self._command()
        return None

    def invoke(self) -> Any:
        """Run the command immediately, like Tkinter's ``Button.invoke()``."""

        return self._handle_click()

    def _set_options(self, options: dict[str, Any]) -> bool:
        allowed = ("text", "command", "state", "accent", "flat")
        for key in options:
            if key not in allowed:
                raise self._unknown_option(key, allowed)
        new_state = self._state
        new_command = self._command
        if "state" in options:
            new_state = _normalize_state(options["state"])
        if "command" in options:
            value = options["command"]
            if value is not None and not callable(value):
                raise TypeError("command must be callable or None")
            new_command = value
        refresh = any(key in options for key in ("accent", "flat"))
        if "text" in options:
            self._text = str(options["text"])
        self._command = new_command
        self._state = new_state
        if "accent" in options:
            self._accent = bool(options["accent"])
        if "flat" in options:
            self._flat = bool(options["flat"])
        return refresh

    def _apply_live(self, options: dict[str, Any]) -> None:
        if self._fluent_window is None:
            return
        control = self._native_control(_NativeButton)
        if "text" in options:
            control.content = box_string(self._text)
        if "state" in options:
            control.is_enabled = self._state == "normal"

    def _get_option(self, option: str) -> Any:
        allowed = ("text", "command", "state", "accent", "flat")
        if option not in allowed:
            raise self._unknown_option(option, allowed)
        return getattr(self, f"_{option}")


class Entry(_SimpleWidget):
    """A single-line text input (``get``, ``set``, ``insert``, ``delete``)."""

    def __init__(
        self,
        parent: Any,
        text: Any = "",
        *,
        placeholder: Any = "",
        width: int | float | None = 300,
        on_change: Callable[[str], Any] | None = None,
        state: str = "normal",
        name: str | None = None,
    ) -> None:
        super().__init__(parent, name=name)
        if width is not None and (not _is_number(width) or width <= 0):
            raise ValueError("width must be a positive number or None")
        if on_change is not None and not callable(on_change):
            raise TypeError("on_change must be callable or None")
        self._value = _normalize_input_text(text)
        self._placeholder = str(placeholder)
        self._width = width
        self._on_change = on_change
        self._state = _normalize_state(state, readonly=True)
        self._multiline = False
        self._rows = 1

    def _build(self) -> Widget:
        extra: dict[str, Any] = {}
        if self._multiline:
            extra["multiline"] = True
            extra["min_height"] = self._rows * 22 + 12
        if self._state == "disabled":
            extra["IsEnabled"] = False
        return _CoreTextBox(
            text=self._value,
            placeholder_text=self._placeholder,
            on_change=self._handle_change,
            is_read_only=self._state == "readonly",
            width=self._width,
            name=self._name,
            **extra,
        )

    def _handle_change(self, value: str) -> None:
        value = _normalize_input_text(value)
        if value == self._value:
            return
        self._value = value
        if self._on_change is not None:
            self._on_change(value)

    def get(self) -> str:
        """Return the current text."""

        return self._value

    def set(self, value: Any) -> None:
        """Replace the current text without invoking ``on_change``."""

        self._value = _normalize_input_text(value)
        if self._fluent_window is not None:
            self._native_control(_NativeTextBox).text = self._value

    def clear(self) -> None:
        """Clear the input."""

        self.set("")

    @staticmethod
    def _index(value: Any, text: str) -> int:
        if isinstance(value, str) and value.strip().lower() == "end":
            return len(text)
        if isinstance(value, int) and not isinstance(value, bool):
            return max(0, min(len(text), value))
        raise ValueError("index must be an integer or 'end'")

    def insert(self, index: int | str, text: Any) -> None:
        """Insert text at a character index or at ``"end"``."""

        position = self._index(index, self._value)
        self.set(self._value[:position] + str(text) + self._value[position:])

    def delete(self, first: int | str = 0, last: int | str | None = None) -> None:
        """Delete one character, or a range when ``last`` is provided."""

        start = self._index(first, self._value)
        end = start + 1 if last is None else self._index(last, self._value)
        if end > start:
            self.set(self._value[:start] + self._value[end:])

    def _set_options(self, options: dict[str, Any]) -> bool:
        allowed = ("text", "placeholder", "state", "width", "on_change")
        for key in options:
            if key not in allowed:
                raise self._unknown_option(key, allowed)
        new_state = self._state
        new_width = self._width
        new_on_change = self._on_change
        if "state" in options:
            new_state = _normalize_state(options["state"], readonly=True)
        if "width" in options:
            value = options["width"]
            if value is not None and (not _is_number(value) or value <= 0):
                raise ValueError("width must be a positive number or None")
            new_width = value
        if "on_change" in options:
            value = options["on_change"]
            if value is not None and not callable(value):
                raise TypeError("on_change must be callable or None")
            new_on_change = value
        refresh = "width" in options
        if "text" in options:
            self._value = _normalize_input_text(options["text"])
        if "placeholder" in options:
            self._placeholder = str(options["placeholder"])
        self._state, self._width, self._on_change = new_state, new_width, new_on_change
        return refresh

    def _apply_live(self, options: dict[str, Any]) -> None:
        if self._fluent_window is None:
            return
        control = self._native_control(_NativeTextBox)
        if "text" in options:
            control.text = self._value
        if "placeholder" in options:
            control.placeholder_text = self._placeholder
        if "state" in options:
            control.is_read_only = self._state == "readonly"
            control.is_enabled = self._state != "disabled"

    def _get_option(self, option: str) -> Any:
        allowed = ("text", "placeholder", "state", "width", "on_change")
        if option not in allowed:
            raise self._unknown_option(option, allowed)
        return self._value if option == "text" else getattr(self, f"_{option}")


class TextArea(Entry):
    """A multi-line text box with the same get/set helpers as :class:`Entry`."""

    def __init__(
        self,
        parent: Any,
        text: Any = "",
        *,
        placeholder: Any = "",
        width: int | float | None = 300,
        height: int = 5,
        on_change: Callable[[str], Any] | None = None,
        state: str = "normal",
        name: str | None = None,
    ) -> None:
        if not isinstance(height, int) or isinstance(height, bool) or height < 1:
            raise ValueError("height must be a positive integer (number of rows)")
        super().__init__(
            parent,
            text,
            placeholder=placeholder,
            width=width,
            on_change=on_change,
            state=state,
            name=name,
        )
        self._multiline = True
        self._rows = height

    def _set_options(self, options: dict[str, Any]) -> bool:
        allowed = ("text", "placeholder", "state", "width", "on_change", "height")
        for key in options:
            if key not in allowed:
                raise self._unknown_option(key, allowed)
        height_changed = "height" in options
        if height_changed:
            value = options["height"]
            if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                raise ValueError("height must be a positive integer (number of rows)")
        base_options = {key: value for key, value in options.items() if key != "height"}
        refresh = super()._set_options(base_options)
        if height_changed:
            self._rows = options["height"]
        return refresh or height_changed

    def _get_option(self, option: str) -> Any:
        if option == "height":
            return self._rows
        return super()._get_option(option)


class Checkbutton(_SimpleWidget):
    """A check box backed by a native ToggleSwitch."""

    def __init__(
        self,
        parent: Any,
        text: Any = "",
        *,
        checked: bool = False,
        command: Callable[[], Any] | None = None,
        on_change: Callable[[bool], Any] | None = None,
        state: str = "normal",
        name: str | None = None,
    ) -> None:
        super().__init__(parent, name=name)
        if command is not None and not callable(command):
            raise TypeError("command must be callable or None")
        if on_change is not None and not callable(on_change):
            raise TypeError("on_change must be callable or None")
        self._text = str(text)
        self._value = bool(checked)
        self._command = command
        self._on_change = on_change
        self._state = _normalize_state(state)

    def _build(self) -> Widget:
        return _CoreToggleSwitch(
            self._text,
            is_on=self._value,
            on_toggle=self._handle_toggle,
            is_enabled=self._state == "normal",
            name=self._name,
        )

    def _handle_toggle(self, value: bool) -> None:
        value = bool(value)
        if value == self._value:
            return
        self._value = value
        if self._on_change is not None:
            self._on_change(value)
        if self._command is not None:
            self._command()

    def get(self) -> bool:
        return self._value

    def set(self, value: Any) -> None:
        self._value = bool(value)
        if self._fluent_window is not None:
            self._native_control(_NativeToggleSwitch).is_on = self._value

    def toggle(self) -> None:
        self.set(not self._value)

    def invoke(self) -> None:
        """Toggle the check box and run its callbacks, like Tkinter."""

        self.set(not self._value)
        if self._on_change is not None:
            self._on_change(self._value)
        if self._command is not None:
            self._command()

    def _set_options(self, options: dict[str, Any]) -> bool:
        allowed = ("text", "checked", "command", "on_change", "state")
        for key in options:
            if key not in allowed:
                raise self._unknown_option(key, allowed)
        new_state = self._state
        new_command = self._command
        new_on_change = self._on_change
        if "state" in options:
            new_state = _normalize_state(options["state"])
        if "command" in options:
            value = options["command"]
            if value is not None and not callable(value):
                raise TypeError("command must be callable or None")
            new_command = value
        if "on_change" in options:
            value = options["on_change"]
            if value is not None and not callable(value):
                raise TypeError("on_change must be callable or None")
            new_on_change = value
        if "text" in options:
            self._text = str(options["text"])
        if "checked" in options:
            self._value = bool(options["checked"])
        self._state, self._command, self._on_change = new_state, new_command, new_on_change
        return False

    def _apply_live(self, options: dict[str, Any]) -> None:
        if self._fluent_window is None:
            return
        control = self._native_control(_NativeToggleSwitch)
        if "text" in options:
            control.header = box_string(self._text)
        if "state" in options:
            control.is_enabled = self._state == "normal"
        if "checked" in options:
            control.is_on = self._value

    def _get_option(self, option: str) -> Any:
        allowed = ("text", "checked", "command", "on_change", "state")
        if option not in allowed:
            raise self._unknown_option(option, allowed)
        if option == "checked":
            return self._value
        return getattr(self, f"_{option}")


CheckBox = Checkbutton


def _snap_scale_value(value: float, minimum: float, maximum: float, step: float) -> float:
    snapped = minimum + round((value - minimum) / step) * step
    snapped = max(minimum, min(maximum, snapped))
    return float(round(snapped, 10))


class Scale(_SimpleWidget):
    """A horizontal native Slider with a Tkinter-style value API."""

    def __init__(
        self,
        parent: Any,
        *,
        from_: float = 0,
        to: float = 100,
        value: float | None = None,
        step: float = 1,
        label: str | None = None,
        command: Callable[[float], Any] | None = None,
        on_change: Callable[[float], Any] | None = None,
        state: str = "normal",
        width: int | float = 300,
        name: str | None = None,
    ) -> None:
        super().__init__(parent, name=name)
        for label_text, candidate in (("from_", from_), ("to", to), ("step", step)):
            if not _is_number(candidate):
                raise ValueError(f"{label_text} must be a number")
        if to <= from_:
            raise ValueError("to must be greater than from_")
        if step <= 0:
            raise ValueError("step must be positive")
        initial = from_ if value is None else float(value)
        if not (from_ <= initial <= to):
            raise ValueError("value must be between from_ and to")
        if command is not None and not callable(command):
            raise TypeError("command must be callable or None")
        if on_change is not None and not callable(on_change):
            raise TypeError("on_change must be callable or None")
        if not _is_number(width) or width <= 0:
            raise ValueError("width must be a positive number")
        self._from = float(from_)
        self._to = float(to)
        self._step = float(step)
        self._value = _snap_scale_value(initial, self._from, self._to, self._step)
        self._label = None if label is None else str(label)
        self._command = command
        self._on_change = on_change
        self._state = _normalize_state(state)
        self._width = width

    def _build(self) -> Widget:
        return _CoreSlider(
            minimum=self._from,
            maximum=self._to,
            value=self._value,
            step_frequency=self._step,
            header=self._label,
            on_change=self._handle_change,
            is_enabled=self._state == "normal",
            name=self._name,
            width=self._width,
        )

    def _handle_change(self, value: float) -> None:
        value = float(value)
        if math.isclose(value, self._value, abs_tol=1e-9):
            return
        self._value = value
        if self._on_change is not None:
            self._on_change(value)
        if self._command is not None:
            self._command(value)

    def get(self) -> float:
        return self._value

    def set(self, value: float) -> None:
        value = float(value)
        if not (self._from <= value <= self._to):
            raise ValueError("value must be between from_ and to")
        self._value = _snap_scale_value(value, self._from, self._to, self._step)
        if self._fluent_window is not None:
            self._native_control(_NativeSlider).value = self._value

    def _set_options(self, options: dict[str, Any]) -> bool:
        allowed = ("from_", "to", "value", "step", "label", "command", "on_change", "state")
        for key in options:
            if key not in allowed:
                raise self._unknown_option(key, allowed)
        new_from = float(options.get("from_", self._from))
        new_to = float(options.get("to", self._to))
        new_step = float(options.get("step", self._step))
        if not (new_from < new_to):
            raise ValueError("to must be greater than from_")
        if new_step <= 0:
            raise ValueError("step must be positive")
        candidate = float(options.get("value", self._value))
        if not (new_from <= candidate <= new_to):
            raise ValueError("value must be between from_ and to")
        new_state = self._state
        if "state" in options:
            new_state = _normalize_state(options["state"])
        new_command = self._command
        if "command" in options:
            value = options["command"]
            if value is not None and not callable(value):
                raise TypeError("command must be callable or None")
            new_command = value
        new_on_change = self._on_change
        if "on_change" in options:
            value = options["on_change"]
            if value is not None and not callable(value):
                raise TypeError("on_change must be callable or None")
            new_on_change = value
        self._from, self._to, self._step = new_from, new_to, new_step
        self._value = _snap_scale_value(candidate, new_from, new_to, new_step)
        self._label = (
            (None if "label" not in options or options["label"] is None else str(options["label"]))
            if "label" in options
            else self._label
        )
        self._state, self._command, self._on_change = new_state, new_command, new_on_change
        return False

    def _apply_live(self, options: dict[str, Any]) -> None:
        if self._fluent_window is None:
            return
        control = self._native_control(_NativeSlider)
        control.minimum = self._from
        control.maximum = self._to
        control.value = self._value
        control.step_frequency = self._step
        control.header = box_string("" if self._label is None else self._label)
        control.is_enabled = self._state == "normal"

    def _get_option(self, option: str) -> Any:
        allowed = ("from_", "to", "value", "step", "label", "command", "on_change", "state")
        if option not in allowed:
            raise self._unknown_option(option, allowed)
        if option == "value":
            return self._value
        if option == "from_":
            return self._from
        if option == "to":
            return self._to
        if option == "step":
            return self._step
        return getattr(self, f"_{option}")


class Progressbar(_SimpleWidget):
    """A determinate progress bar, similar to ``ttk.Progressbar``."""

    def __init__(
        self,
        parent: Any,
        *,
        value: float = 0,
        maximum: float = 100,
        width: int | float = 300,
        name: str | None = None,
    ) -> None:
        super().__init__(parent, name=name)
        if not _is_number(maximum) or maximum <= 0:
            raise ValueError("maximum must be positive")
        if not _is_number(value) or not (0 <= value <= maximum):
            raise ValueError("value must be between 0 and maximum")
        if not _is_number(width) or width <= 0:
            raise ValueError("width must be a positive number")
        self._value = float(value)
        self._maximum = float(maximum)
        self._width = width

    def _build(self) -> Widget:
        return _CoreProgressBar(
            value=self._value,
            maximum=self._maximum,
            name=self._name,
            width=self._width,
        )

    def get(self) -> float:
        return self._value

    def set(self, value: float) -> None:
        value = float(value)
        if not (0 <= value <= self._maximum):
            raise ValueError("value must be between 0 and maximum")
        self._value = value
        if self._fluent_window is not None:
            self._native_control(_NativeProgressBar).value = value

    def _set_options(self, options: dict[str, Any]) -> bool:
        allowed = ("value", "maximum")
        for key in options:
            if key not in allowed:
                raise self._unknown_option(key, allowed)
        new_maximum = float(options.get("maximum", self._maximum))
        if new_maximum <= 0:
            raise ValueError("maximum must be positive")
        new_value = float(options.get("value", self._value))
        if not (0 <= new_value <= new_maximum):
            raise ValueError("value must be between 0 and maximum")
        self._maximum, self._value = new_maximum, new_value
        return False

    def _apply_live(self, options: dict[str, Any]) -> None:
        if self._fluent_window is None:
            return
        control = self._native_control(_NativeProgressBar)
        control.maximum = self._maximum
        control.value = self._value

    def _get_option(self, option: str) -> Any:
        allowed = ("value", "maximum")
        if option not in allowed:
            raise self._unknown_option(option, allowed)
        return getattr(self, f"_{option}")


ProgressBar = Progressbar


class Separator(_SimpleWidget):
    """A thin horizontal divider."""

    _prefer_fill_x = True

    def __init__(self, parent: Any, *, name: str | None = None) -> None:
        super().__init__(parent, name=name)

    def _build(self) -> Widget:
        return Divider(name=self._name)

    def _set_options(self, options: dict[str, Any]) -> bool:
        if options:
            key = next(iter(options))
            raise self._unknown_option(key, ())
        return False

    def _get_option(self, option: str) -> Any:
        raise self._unknown_option(option, ())


# Alias for people coming from Tkinter's ``tk.Tk()``.
Tk = Window
