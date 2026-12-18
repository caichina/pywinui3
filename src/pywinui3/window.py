"""The native WinUI 3 window adapter: chrome, theming, backdrops and callbacks."""

from __future__ import annotations

import html
import logging
from collections.abc import Callable, Sequence
from contextlib import suppress
from typing import Any

from winrt.microsoft.ui.composition.systembackdrops import MicaKind
from winrt.microsoft.ui.windowing import (
    DisplayArea,
    DisplayAreaFallback,
    OverlappedPresenter,
    TitleBarTheme,
)
from winrt.microsoft.ui.xaml import ElementTheme, FrameworkElement, Visibility, Window
from winrt.microsoft.ui.xaml.controls import Button as NativeButton
from winrt.microsoft.ui.xaml.controls import InfoBar as NativeInfoBar
from winrt.microsoft.ui.xaml.controls import NavigationView as NativeNavigationView
from winrt.microsoft.ui.xaml.controls import NavigationViewItem as NativeNavigationViewItem
from winrt.microsoft.ui.xaml.controls import Slider as NativeSlider
from winrt.microsoft.ui.xaml.controls import TextBlock as NativeTextBlock
from winrt.microsoft.ui.xaml.controls import TextBox as NativeTextBox
from winrt.microsoft.ui.xaml.controls import ToggleSwitch as NativeToggleSwitch
from winrt.microsoft.ui.xaml.markup import XamlReader
from winrt.microsoft.ui.xaml.media import DesktopAcrylicBackdrop, MicaBackdrop
from winrt.system import Object as WinRTObject
from winrt.system import unbox_string

from ._win32 import (
    get_dpi_for_window,
    hwnd_from_app_window,
    scale_for_dpi,
    set_dwm_dark_mode,
)
from .components import Binding, EventKind, Rendered, Widget
from .theme import Backdrop, Theme

logger = logging.getLogger("pywinui3")

_NAMESPACES = (
    'xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" '
    'xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"'
)

_ELEMENT_THEME: dict[Theme, ElementTheme] = {
    Theme.SYSTEM: ElementTheme.DEFAULT,
    Theme.LIGHT: ElementTheme.LIGHT,
    Theme.DARK: ElementTheme.DARK,
}


def _escape(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _indent(text: str, spaces: int = 2) -> str:
    prefix = " " * spaces
    return "\n".join(prefix + line if line else line for line in text.splitlines())


def _render_content(content: Widget | str) -> Rendered:
    if isinstance(content, Widget):
        return content.render()
    if isinstance(content, str):
        return Rendered(content)
    raise TypeError(f"Content must be a Widget or a XAML string, got {type(content).__name__}")


class FluentWindow:
    """A Fluent-styled wrapper around a native :class:`winrt.microsoft.ui.xaml.Window`.

    Instances are created by :class:`pywinui3.app.FluentApp`; use the window
    passed to ``build`` and ``on_ready``. The wrapper owns a custom, theme-aware
    title bar, Mica/Acrylic backdrop support, theme switching and Python event
    dispatch for declarative widgets.
    """

    def __init__(
        self,
        native_window: Window,
        *,
        title: str = "PyWinUI3",
        width: int = 1120,
        height: int = 720,
        min_width: int | None = 720,
        min_height: int | None = 520,
        theme: Theme | str = Theme.SYSTEM,
        backdrop: Backdrop | str = Backdrop.MICA,
        custom_title_bar: bool = True,
        brand_mark: str = "P",
        center: bool = True,
        on_error: Callable[[BaseException], None] | None = None,
        on_closed: Callable[[], None] | None = None,
    ) -> None:
        self._native = native_window
        self._title = str(title)
        self._width = int(width)
        self._height = int(height)
        self._min_width = min_width
        self._min_height = min_height
        self._theme = Theme(theme)
        self._requested_backdrop = Backdrop(backdrop)
        self._applied_backdrop = Backdrop.NONE
        self._custom_title_bar = bool(custom_title_bar)
        self._brand_mark = str(brand_mark)[:2] if brand_mark else "P"
        self._center = bool(center)
        self._on_error = on_error
        self._on_closed = on_closed
        self._root: FrameworkElement | None = None
        self._title_text: NativeTextBlock | None = None
        self._surface: FrameworkElement | None = None
        self._subscriptions: list[Callable[[], None]] = []
        self._fragment_scopes: list[FrameworkElement] = []
        self._closed = False

        self._native.title = self._title
        try:
            self._native.extends_content_into_title_bar = self._custom_title_bar
        except Exception:
            logger.warning("Custom title bar is unavailable; falling back to native chrome.", exc_info=True)
            self._custom_title_bar = False
            self._native.extends_content_into_title_bar = False
        self._native.add_closed(self._handle_native_closed)
        self.set_content(RawEmpty())
        self._apply_backdrop(self._requested_backdrop)
        self._apply_theme()
        self._configure_app_window()

    # ------------------------------------------------------------------ public API
    @property
    def native(self) -> Window:
        """The underlying PyWinRT ``Window`` for advanced scenarios."""

        return self._native

    @property
    def app_window(self) -> Any:
        """The underlying ``Microsoft.UI.Windowing.AppWindow``."""

        return self._native.app_window

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        self._title = str(value)
        self._native.title = self._title
        if self._title_text is not None:
            self._title_text.text = self._title

    @property
    def theme(self) -> Theme:
        """The requested theme (``SYSTEM``, ``LIGHT`` or ``DARK``)."""

        return self._theme

    @property
    def actual_theme(self) -> Theme:
        """The effective light/dark theme currently applied to the root element."""

        if self._root is None:
            return Theme.SYSTEM
        return Theme.DARK if self._root.actual_theme == ElementTheme.DARK else Theme.LIGHT

    @property
    def backdrop(self) -> Backdrop:
        """The backdrop that is actually active (``NONE`` after a fallback)."""

        return self._applied_backdrop

    @property
    def on_error(self) -> Callable[[BaseException], None] | None:
        return self._on_error

    @on_error.setter
    def on_error(self, handler: Callable[[BaseException], None] | None) -> None:
        self._on_error = handler

    def set_theme(self, theme: Theme | str) -> FluentWindow:
        """Switch the root between light, dark and system appearance."""

        self._theme = Theme(theme)
        self._apply_theme()
        return self

    def set_backdrop(self, backdrop: Backdrop | str) -> FluentWindow:
        """Switch between Mica, Mica Alt, Acrylic and a solid surface."""

        self._requested_backdrop = Backdrop(backdrop)
        self._apply_backdrop(self._requested_backdrop)
        return self

    def set_content(self, content: Widget | str) -> FluentWindow:
        """Replace the page inside the themed window chrome."""

        rendered = _render_content(content)
        self._clear_subscriptions()
        self._fragment_scopes.clear()
        self._load_root(rendered)
        return self

    def build(self, content: Widget | str) -> Any:
        """Build a detached, event-wired UIElement from a widget or XAML fragment.

        This is useful for swapping the content of a container such as a native
        ``NavigationView`` without rebuilding the window chrome.
        """

        rendered = _render_content(content)
        document = f"<Grid {_NAMESPACES}>\n{_indent(rendered.xaml)}\n</Grid>"
        loaded = XamlReader.load(document)
        root = loaded.as_(FrameworkElement)
        self._wire(root, rendered.bindings)
        # Content loaded separately (for example a page assigned to a
        # NavigationView) has its own XAML namescope. Remember it so
        # ``window.find`` continues to resolve names in the visible page.
        self._fragment_scopes.append(root)

        def on_unloaded(_sender: Any, _args: Any, scope: FrameworkElement = root) -> None:
            with suppress(ValueError):
                self._fragment_scopes.remove(scope)

        root.add_unloaded(on_unloaded)
        return loaded

    def find(self, name: str) -> Any:
        """Find a named control in the current page and return its WinRT object."""

        if self._root is None:
            raise RuntimeError("The window has no root content yet.")
        element = None
        for scope in reversed(self._fragment_scopes):
            element = scope.find_name(name)
            if element is not None:
                break
        if element is None:
            element = self._root.find_name(name)
        if element is None:
            raise KeyError(f"No control named {name!r} exists in the current content.")
        return element

    def set_text(self, name: str, text: str) -> None:
        """Convenience helper for updating a named native TextBlock."""

        self.find(name).as_(NativeTextBlock).text = str(text)

    def activate(self) -> FluentWindow:
        self._native.activate()
        # Re-apply after the HWND is shown; some Windows builds only evaluate
        # the caption-button theme once the non-client frame is realized.
        self._sync_caption_buttons()
        return self

    def close(self) -> None:
        self._native.close()

    # ------------------------------------------------------------------ construction
    def _compose_document(self, body_xaml: str) -> str:
        if self._custom_title_bar:
            row_definitions = '    <RowDefinition Height="48"/>\n    <RowDefinition Height="*"/>'
            surface_row_span = 2
            content_row = 1
            brand = (
                f'      <Border Width="24" Height="24" CornerRadius="6" '
                'Background="{ThemeResource AccentFillColorDefaultBrush}" VerticalAlignment="Center">\n'
                f'        <TextBlock Text="{_escape(self._brand_mark)}" FontSize="13" '
                'FontWeight="SemiBold" Foreground="{ThemeResource TextOnAccentFillColorPrimaryBrush}" '
                'HorizontalAlignment="Center" VerticalAlignment="Center"/>\n'
                "      </Border>\n"
            )
            titlebar = (
                '  <Grid x:Name="PyWinUI3TitleBar" Grid.Row="0" Background="Transparent">\n'
                "    <Grid.ColumnDefinitions>\n"
                '      <ColumnDefinition Width="*"/>\n'
                '      <ColumnDefinition Width="138"/>\n'
                "    </Grid.ColumnDefinitions>\n"
                '    <Grid Grid.Column="0" Padding="14,0,0,0" Background="Transparent">\n'
                "      <Grid.ColumnDefinitions>\n"
                '        <ColumnDefinition Width="Auto"/>\n'
                '        <ColumnDefinition Width="*"/>\n'
                "      </Grid.ColumnDefinitions>\n"
                f"{brand}"
                '      <TextBlock x:Name="PyWinUI3TitleText" Grid.Column="1" Margin="10,0,0,0" '
                f'Text="{_escape(self._title)}" FontSize="13" FontWeight="SemiBold" '
                'Foreground="{ThemeResource TextFillColorPrimaryBrush}" VerticalAlignment="Center" '
                'TextTrimming="CharacterEllipsis"/>\n'
                "    </Grid>\n"
                "  </Grid>\n"
            )
        else:
            row_definitions = '    <RowDefinition Height="*"/>'
            surface_row_span = 1
            content_row = 0
            titlebar = ""

        if body_xaml:
            host = (
                f'  <Grid x:Name="PyWinUI3Content" Grid.Row="{content_row}">\n'
                f"{_indent(body_xaml, 4)}\n"
                "  </Grid>\n"
            )
        else:
            host = f'  <Grid x:Name="PyWinUI3Content" Grid.Row="{content_row}"/>\n'

        return (
            f"<Grid {_NAMESPACES} x:Name=\"PyWinUI3Root\" Background=\"Transparent\">\n"
            "  <Grid.RowDefinitions>\n"
            f"{row_definitions}\n"
            "  </Grid.RowDefinitions>\n"
            f'  <Border x:Name="PyWinUI3Surface" Grid.RowSpan="{surface_row_span}" '
            'Background="{ThemeResource SolidBackgroundFillColorBaseBrush}" IsHitTestVisible="False"/>\n'
            f"{titlebar}"
            f"{host}"
            "</Grid>"
        )

    def _load_root(self, rendered: Rendered) -> None:
        document = self._compose_document(rendered.xaml)
        loaded = XamlReader.load(document)
        self._native.content = loaded
        root = loaded.as_(FrameworkElement)
        self._root = root
        self._title_text = None
        self._surface = None
        titlebar = root.find_name("PyWinUI3TitleBar")
        if self._custom_title_bar and titlebar is not None:
            self._native.set_title_bar(titlebar)
            title_text = root.find_name("PyWinUI3TitleText")
            if title_text is not None:
                self._title_text = title_text.as_(NativeTextBlock)
                self._title_text.text = self._title
        surface = root.find_name("PyWinUI3Surface")
        if surface is not None:
            self._surface = surface.as_(FrameworkElement)
        root.requested_theme = _ELEMENT_THEME[self._theme]
        root.add_actual_theme_changed(
            lambda _sender, _args: self._sync_caption_buttons()
        )
        self._update_surface()
        self._wire(root, rendered.bindings)
        self._sync_caption_buttons()

    def _configure_app_window(self) -> None:
        try:
            app_window = self._native.app_window
            hwnd = hwnd_from_app_window(app_window)
            dpi = get_dpi_for_window(hwnd)
            # AppWindow uses physical pixels. Dimensions in the public API are
            # logical DIPs, so convert them for the monitor's actual DPI.
            app_window.resize(
                (
                    scale_for_dpi(self._width, dpi),
                    scale_for_dpi(self._height, dpi),
                )
            )
            presenter = app_window.presenter
            try:
                overlapped = presenter.as_(OverlappedPresenter)
            except Exception:
                overlapped = None
            if overlapped is not None:
                if self._min_width is not None:
                    overlapped.preferred_minimum_width = scale_for_dpi(self._min_width, dpi)
                if self._min_height is not None:
                    overlapped.preferred_minimum_height = scale_for_dpi(self._min_height, dpi)
            if self._center:
                actual = app_window.size
                work = DisplayArea.get_from_window_id(
                    app_window.id, DisplayAreaFallback.PRIMARY
                ).work_area
                x = int(work.x + max(0, (work.width - actual.width) // 2))
                y = int(work.y + max(0, (work.height - actual.height) // 2))
                app_window.move((x, y))
        except Exception:
            logger.warning("Could not fully configure the AppWindow size/position.", exc_info=True)

    # ------------------------------------------------------------------ theme/backdrop
    def _apply_theme(self) -> None:
        if self._root is None:
            return
        self._root.requested_theme = _ELEMENT_THEME[self._theme]
        self._sync_caption_buttons()

    def _sync_caption_buttons(self) -> None:
        """Match system caption buttons to the app's effective theme.

        ``AppWindowTitleBar.PreferredTheme`` is what makes WinUI's overlaid
        minimize/maximize/close glyphs switch between dark and light artwork.
        The DWM immersive flag additionally keeps a native title bar (when
        ``custom_title_bar=False``) in the same light/dark mode.
        """

        if self._root is None:
            return
        try:
            app_window = self._native.app_window
            hwnd = hwnd_from_app_window(app_window)
        except Exception:
            logger.debug("Could not obtain the window handle for caption theming.", exc_info=True)
            return
        actual = self._root.actual_theme
        if actual == ElementTheme.DARK:
            dark = True
        elif actual == ElementTheme.LIGHT:
            dark = False
        else:
            dark = self._theme is Theme.DARK
        with suppress(Exception):
            app_window.title_bar.preferred_theme = (
                TitleBarTheme.DARK if dark else TitleBarTheme.LIGHT
            )
        set_dwm_dark_mode(hwnd, dark)

    def _update_surface(self) -> None:
        if self._surface is None:
            return
        self._surface.visibility = (
            Visibility.VISIBLE if self._applied_backdrop is Backdrop.NONE else Visibility.COLLAPSED
        )

    def _apply_backdrop(self, requested: Backdrop) -> None:
        applied = Backdrop.NONE
        try:
            if requested is Backdrop.MICA:
                self._native.system_backdrop = MicaBackdrop()
                applied = requested
            elif requested is Backdrop.MICA_ALT:
                backdrop = MicaBackdrop()
                backdrop.kind = MicaKind.BASE_ALT
                self._native.system_backdrop = backdrop
                applied = requested
            elif requested is Backdrop.ACRYLIC:
                self._native.system_backdrop = DesktopAcrylicBackdrop()
                applied = requested
            else:
                self._native.system_backdrop = None
        except Exception:
            logger.warning(
                "Backdrop %s is unavailable; using the solid Fluent surface instead.",
                requested.value,
                exc_info=True,
            )
            applied = Backdrop.NONE
            with suppress(Exception):
                self._native.system_backdrop = None
        self._applied_backdrop = applied
        self._update_surface()

    # ------------------------------------------------------------------ event wiring
    def _wire(self, root: FrameworkElement, bindings: Sequence[Binding]) -> None:
        for binding in bindings:
            control = root.find_name(binding.name)
            if control is None:
                raise LookupError(f"Control {binding.name!r} was not found in the loaded XAML.")
            event = binding.event
            if event is EventKind.CLICK:
                target = control.as_(NativeButton)

                def on_click(_sender: Any, _args: Any, callback: Callable[..., Any] = binding.handler) -> None:
                    self._dispatch(callback)

                token = target.add_click(on_click)
                self._subscriptions.append(
                    lambda target=target, token=token: target.remove_click(token)
                )
            elif event is EventKind.TOGGLE:
                target = control.as_(NativeToggleSwitch)

                def on_toggled(_sender: Any, _args: Any, callback: Callable[..., Any] = binding.handler, widget: Any = target) -> None:
                    self._dispatch(callback, bool(widget.is_on))

                token = target.add_toggled(on_toggled)
                self._subscriptions.append(
                    lambda target=target, token=token: target.remove_toggled(token)
                )
            elif event is EventKind.VALUE:
                target = control.as_(NativeSlider)

                def on_value(_sender: Any, _args: Any, callback: Callable[..., Any] = binding.handler, widget: Any = target) -> None:
                    self._dispatch(callback, float(widget.value))

                token = target.add_value_changed(on_value)
                self._subscriptions.append(
                    lambda target=target, token=token: target.remove_value_changed(token)
                )
            elif event is EventKind.TEXT:
                target = control.as_(NativeTextBox)

                def on_text(_sender: Any, _args: Any, callback: Callable[..., Any] = binding.handler, widget: Any = target) -> None:
                    self._dispatch(callback, str(widget.text))

                token = target.add_text_changed(on_text)
                self._subscriptions.append(
                    lambda target=target, token=token: target.remove_text_changed(token)
                )
            elif event is EventKind.NAVIGATE:
                target = control.as_(NativeNavigationView)

                def on_selection_changed(
                    _sender: Any, args: Any, callback: Callable[..., Any] = binding.handler
                ) -> None:
                    tag: Any = None
                    try:
                        container = args.selected_item_container
                        if container is not None:
                            tag = container.as_(NativeNavigationViewItem).tag
                    except Exception:
                        tag = None
                    if tag is None:
                        try:
                            selected = args.selected_item
                            tag = getattr(selected, "tag", selected)
                        except Exception:
                            tag = None
                    if isinstance(tag, WinRTObject):
                        # The WinRT Tag property is projected as IInspectable.
                        # NavigationItem tags are strings, boxed as IReference<string>.
                        with suppress(Exception):
                            tag = unbox_string(tag)
                    if hasattr(tag, "value"):
                        tag = tag.value
                    logger.debug("Navigation selection changed: tag=%r", tag)
                    self._dispatch(callback, str(tag) if tag is not None else "")

                token = target.add_selection_changed(on_selection_changed)
                self._subscriptions.append(
                    lambda target=target, token=token: target.remove_selection_changed(token)
                )
            elif event is EventKind.CLOSED:
                target = control.as_(NativeInfoBar)

                def on_closed(_sender: Any, _args: Any, callback: Callable[..., Any] = binding.handler) -> None:
                    self._dispatch(callback)

                token = target.add_closed(on_closed)
                self._subscriptions.append(
                    lambda target=target, token=token: target.remove_closed(token)
                )
            else:  # pragma: no cover - guards against future enum additions
                raise ValueError(f"Unsupported binding event: {event!r}")

    def _dispatch(self, callback: Callable[..., Any], *args: Any) -> None:
        try:
            callback(*args)
        except Exception as error:
            if self._on_error is not None:
                try:
                    self._on_error(error)
                    return
                except Exception:
                    logger.exception("The window on_error handler itself failed.")
            logger.exception("Unhandled exception in PyWinUI3 event callback.")

    def _clear_subscriptions(self) -> None:
        for unsubscribe in reversed(self._subscriptions):
            try:
                unsubscribe()
            except Exception:
                logger.debug("Could not unsubscribe an old event handler.", exc_info=True)
        self._subscriptions.clear()

    def _handle_native_closed(self, _sender: Any, _args: Any) -> None:
        if self._closed:
            return
        self._closed = True
        self._clear_subscriptions()
        self._fragment_scopes.clear()
        if self._on_closed is not None:
            try:
                self._on_closed()
            except Exception:
                self.notify_error(RuntimeError("Window closed callback failed"))

    def notify_error(self, error: BaseException) -> None:
        """Report an error through the configured hook, or log it if none exists."""

        if self._on_error is not None:
            try:
                self._on_error(error)
                return
            except Exception:
                logger.exception("The window on_error handler itself failed.")
        logger.error("PyWinUI3 error: %s", error, exc_info=error)


class RawEmpty(Widget):
    """Internal empty content placeholder."""

    def render(self) -> Rendered:
        return Rendered("")


__all__ = ["FluentWindow"]
